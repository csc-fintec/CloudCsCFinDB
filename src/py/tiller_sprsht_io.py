"""
=========================================================
      Read data from my tiller google sheet.
=========================================================
"""

import os.path
import numpy as np
import zlib
import io 
import sys
import string
import shutil
import hashlib
import optparse

from datetime import datetime
from dotenv import load_dotenv

#Google API imports
import global_googles as gg
import asyncio
from googleapiclient.errors import HttpError

#SQLAlchemy imports
import sqlalchemy as SQA
from sqlalchemy import insert as sqa_insert
from sqlalchemy import create_engine, text,inspect
from sqlalchemy.engine import URL
import urllib.parse

import sqa_db_funcs as sdf 

#Tiller spreadsheet data reader constants
TILLER_SPRSH_ID_BANKS    = "1qQKOMJGwyh2Eh9PTCp5UGFWvWpBasuB5xSkndKIKgRU"
TILLER_SPRSH_ID_CCARDS   = "1GlNEhYv0Mvxd3MaVNn70DbA99pYJTkSWMOPNskZmKFc"
TILLER_SPRSH_ID_CITIBANK = "1aXzmExH2i6w6aapWDUwyWVk_mlWcY7KOO9HdsEG9lE0"
TILLER_SPRSH_DICT = {
  "CITIBANK": TILLER_SPRSH_ID_CITIBANK,
  "CCARDS":   TILLER_SPRSH_ID_CCARDS,
  "BANKS":    TILLER_SPRSH_ID_BANKS
}

#Tiller Transactions Sheet specs
TILLER_TRSC_NAME     = "Transactions"
TILLER_TRSC_RNG_DATA = (TILLER_TRSC_NAME + "!B2:P3000")
TILLER_TRSC_RNG_HDR  = (TILLER_TRSC_NAME + "!B1:P1")
TILLER_TRSC_HDR_IDXS =  {
	 "Date": 0,
	 "Description": 1,
	 "Category": 2,
	 "Amount": 3, 
	 "Account": 4,
	 "Account #": 5,
	 "Institution": 6,
	 "Month": 7,
	 "Week": 8,
	 "Transaction ID": 9,
	 "Account ID": 10,
	 "Check Number": 11,
	 "Full Description": 12,
	 "Date Added": 13,
	 "Category Hint": 14
}

#Database constants
DB_EMPTYADDR_HASH  =  zlib.crc32(
                   ("NO location_name"  +
                    "NO address"        +
                    "NO city"           +
                    "NO state"          +
                    "NO zipcode"        +
                    "NO country"        +
                    "NO phoneno").encode("utf-8"))

DB_EMPTYADDR_LIST = [{
      "id"            : DB_EMPTYADDR_HASH,
      "location_name" : "NO location_name",
      "address"       : "NO address",
      "city"          : "NO city",
      "state"         : "XX",
      "zipcode"       : "XXXXX",
      "country"       : "XXX",
      "phoneno"       : ""
  }]

#How many records for one add requst to the database
DB_ADD_TEMPO=50

# =========================================================

"""
 ------------------------------------------------------------------------
  Build the information in db from the transactions spreadsheet
 ------------------------------------------------------------------------
"""
def build_db_from_sprsht(spreadsheet_ky : str = "CITIBANK",
                         spreadsheet_id : str = TILLER_SPRSH_ID_CITIBANK):
  """ build the database tables from the transactions spreadsheet.

    Args:
       spreadsheet_ky: The dictionary key of the spreadsheet to query
       spreadsheet_id: The SHEETS ID of the spreadsheet to query

    Returns:
        Nothing

    Raises:
        Nothing
  """

  print("Building the database from the transactions spreadsheet...")

  if(gg.GOOG_SPREADSHEETS is None):
    print("Error: GOOG_SPREADSHEETS is None. Not Initialized..")
    return

  #Create a database engine using SQLAlchemy
  print(f"  Creating database engine {sdf.PG_SQA_URL}...")
  sqa_engine = create_engine(sdf.PG_SQA_URL)
  print(f"  Created database engine.\n")

  vendors_table = SQA.Table("vendors",          SQA.MetaData(),autoload_with=sqa_engine)
  venaddr_table = SQA.Table("vendor_addresses", SQA.MetaData(),autoload_with=sqa_engine)

  fininst_table = SQA.Table("financial_instruments", SQA.MetaData(),autoload_with=sqa_engine)
  finaddr_table = SQA.Table("financial_addresses",   SQA.MetaData(),autoload_with=sqa_engine)

  vendors_columns = vendors_table.columns.keys()
  #venaddr_columns = venaddr_table.columns.keys()
  #fininst_columns = fininst_table.columns.keys()
  #finaddr_columns = finaddr_table.columns.keys()

  #-------------------------------------------------------------------------------
  #Sub function to add an empty address place holder to the addresses table...
  #-------------------------------------------------------------------------------
  def add_emptyaddr_to(db_table):
    print(f"\n!!!!----------------------------------------------------------------")
    print(f"!!! Inserting empty address into into the database\n")
    empaddr_insert = SQA.insert(db_table)
    with sqa_engine.begin() as sqa_conn:
         sqa_conn.execute(empaddr_insert, DB_EMPTYADDR_LIST) 
    print(f"!!! -------------------------------------------------------------------\n")
  #-------------------------------------------------------------------------------
  #print(f"Vendors columns: {vendors_columns}")
  #print(f"Vendo sqa_stmt = SQA.select(db_table.c.id)

  vendors_id_stmt = SQA.select(vendors_table.c.id)
  venaddr_id_stmt = SQA.select(venaddr_table.c.id)
  fininst_id_stmt = SQA.select(fininst_table.c.id)
  finaddr_id_stmt = SQA.select(finaddr_table.c.id)

  #Get all the ids from the database...
  with sqa_engine.connect() as sqa_conn:
    sqa_vendors_result = sqa_conn.scalars(vendors_id_stmt).all()
    sqa_venaddr_result = sqa_conn.scalars(venaddr_id_stmt).all()
    sqa_fininst_result = sqa_conn.scalars(fininst_id_stmt).all()
    sqa_finaddr_result = sqa_conn.scalars(finaddr_id_stmt).all()

    #sqa_vendors_result = sqa_conn.execute(SQA.select(vendors_table)).fetchall()
    #sqa_venaddr_result = sqa_conn.execute(SQA.select(venaddr_table)).fetchall()
    #sqa_fininst_result = sqa_conn.execute(SQA.select(fininst_table)).fetchall()
    #sqa_finaddr_result = sqa_conn.execute(SQA.select(finaddr_table)).fetchall()
     
  #Build the set of already existing items read from database...
  existing_vendors = set()
  existing_venaddr = set()
  existing_fininst = set()
  existing_finaddr = set()

  #Load up an existing set with existing ids from the database
  if(len(sqa_vendors_result) > 0):
    existing_vendors.update(sqa_vendors_result)
    #existing_vendors.update([sqa_row[0] for sqa_row in sqa_vendors_result])
    print(f"---Begin with existing Vendors: {len(existing_vendors)}")

  if(len(sqa_venaddr_result) > 0):
    existing_venaddr.update(sqa_venaddr_result)
    #existing_venaddr.update([sqa_row[0] for sqa_row in sqa_venaddr_result])
    print(f"---Begin with existing Venaddr: {len(existing_venaddr)}")
  else:
    add_emptyaddr_to(venaddr_table)

  if(len(sqa_fininst_result) > 0):
    existing_fininst.update(sqa_fininst_result)
    #existing_fininst.update([sqa_row[0] for sqa_row in sqa_fininst_result])
    print(f"---Begin with existing Fininst: {len(existing_fininst)}")

  if(len(sqa_finaddr_result) > 0):
    existing_finaddr.update(sqa_finaddr_result)
    #existing_finaddr.update([sqa_row[0] for sqa_row in sqa_finaddr_result])
    print(f"---Begin with existing Finaddr: {len(existing_finaddr)}")
  else:
    add_emptyaddr_to(finaddr_table)


  #-------------------------------------------------------------------------------
  #Sub function to add to tables in database
  #-------------------------------------------------------------------------------
  def add_to_db(db_table,table_rows):
    print(f"\n!!!!----------------------------------------------------------------")
    print(f"!!! Inserting {len(table_rows)} new data into the database,table\n")
    table_insert = SQA.insert(db_table)
    with sqa_engine.begin() as sqa_conn:
        sqa_conn.execute(table_insert, table_rows) 
    print(f"!!! Inserted {len(table_rows)} new data into the database.")
    print(f"!!! -------------------------------------------------------------------\n")
    table_rows.clear()

  #-------------------------------------------------------------------------------
  #Sub function to add vendor tables in database
  #-------------------------------------------------------------------------------
  def add_vend_db():
    print(f"\n!!!!----------------------------------------------------------------")
    print(f"!!! Inserting {len(vendors_addrows_list)} new vendors into the database")
    print(f"!!! Inserting {len(venaddr_addrows_list)} new vendor addresses into the database\n")
    #print(f"---\n{vendors_many_list}\n---\n")
    #print(f"---\n{venaddr_many_list}\n---\n")
    vendors_insert = SQA.insert(vendors_table)
    venaddr_insert = SQA.insert(venaddr_table)
    have_venaddr  = True if len(venaddr_addrows_list) > 0 else False
    with sqa_engine.begin() as sqa_conn:
        if have_venaddr: 
          sqa_conn.execute(venaddr_insert, venaddr_addrows_list) 
        sqa_conn.execute(vendors_insert, vendors_addrows_list)
    print(f"!!! Inserted {len(vendors_addrows_list)} new vendors into the database.")
    print(f"!!! Inserted {len(venaddr_addrows_list)} new vendor addresses into the database\n")
    #print(f"!!! -------------------------------------------------------------------\n")
    vendors_addrows_list.clear()
    venaddr_addrows_list.clear()
  #-------------------------------------------------------------------------------

  #-------------------------------------------------------------------------------
  #Sub function to add financial tables to database
  #-------------------------------------------------------------------------------
  def add_fina_db():
    print(f"\n!!!!----------------------------------------------------------------")
    print(f"!!! Inserting {len(fininst_addrows_list)} new financial business  into the database.")
    print(f"!!! Inserting {len(finaddr_addrows_list)} new financial addresses into the database.")
    have_finaddr  = True if len(finaddr_addrows_list) > 0 else False
    fininst_insert = SQA.insert(fininst_table)
    finaddr_insert = SQA.insert(finaddr_table)
    with sqa_engine.begin() as sqa_conn:
        if have_finaddr: 
          sqa_conn.execute(finaddr_insert, finaddr_addrows_list)
        sqa_conn.execute(fininst_insert, fininst_addrows_list) 
    print(f"!!! Inserted {len(fininst_addrows_list)} new financial business  into the database.")
    print(f"!!! Inserted {len(finaddr_addrows_list)} new financial addresses into the database.")
    print(f"!!!!----------------------------------------------------------------\n")
    fininst_addrows_list.clear()
    finaddr_addrows_list.clear()
  #----------------------------------------------------------------------------------

  try:
     #-------------------------------------------------------------------------------
     #      Load the data from the spreadsheet here.
     #-------------------------------------------------------------------------------
     spsht_data_range = (
        gg.GOOG_SPREADSHEETS.values()
          .get(spreadsheetId=spreadsheet_id, range=TILLER_TRSC_RNG_DATA)
          .execute()
     )

     spsht_data_rows = spsht_data_range.get("values", [])
     num_rows,num_cols = np.array(spsht_data_rows).shape
     print(f"rows:{num_rows} X cols:{num_cols}. Relevant content the tiller spreadsheet.\n")

     shrt_desc_idx = TILLER_TRSC_HDR_IDXS["Description"]
     full_desc_idx = TILLER_TRSC_HDR_IDXS["Full Description"]
     acntnm_idx    = TILLER_TRSC_HDR_IDXS["Account"]
     acntno_idx    = TILLER_TRSC_HDR_IDXS["Account #"]  #Not actual account number. An abriavation e.g. X1245
     instut_idx    = TILLER_TRSC_HDR_IDXS["Institution"]

     vendors_addrows_list = []
     venaddr_addrows_list = []
     finaddr_addrows_list = []
     fininst_addrows_list = []

     vdx = 0 
     fdx = 0  

     #------------------------------------------------------------------
     # Go through all the rows of the spreadsheet, check if the vendors 
     # already exist, and add them to a running tally if not,
     # stop every DB_ADD_TEMPO times to add them...
     #------------------------------------------------------------------
     for rdx,spsht_row in enumerate(spsht_data_rows):
      
      shrt_desc = spsht_row[shrt_desc_idx]
      full_desc = spsht_row[full_desc_idx]
      instut    = spsht_row[instut_idx]
      acntno    = spsht_row[acntno_idx]
      acntnm    = spsht_row[acntnm_idx]

      vend_hash = zlib.crc32((shrt_desc + full_desc).encode("utf-8"))
      fina_hash = zlib.crc32((acntno + instut + acntnm).encode("utf-8"))

      #------------------------------------------------------------------
      #  Adding to vendors
      #------------------------------------------------------------------
      if(vend_hash not in existing_vendors):
        existing_vendors.add(vend_hash)
        vdx = vdx + 1
        vaddr_hash = DB_EMPTYADDR_HASH
        print(f"+++ {rdx} from spreadsheet is {vdx} new vendor.")
        print(f"    {len(shrt_desc)} : {shrt_desc}")
        print(f"    {len(full_desc)} : {full_desc}")

        goog_businfo = gg.goog_get_business_address(shrt_desc)
        has_businfo  = True if len(goog_businfo) > 0 else False
        #print(f"Got business info of {len(goog_businfo)}")
        if has_businfo:
          taddr_hash = zlib.crc32(
                      (goog_businfo.get("street")  +
                       goog_businfo.get("city")    +
                       goog_businfo.get("state")   +
                       str(goog_businfo.get("zipcode")) +
                       goog_businfo.get("country")).encode("utf-8"))

          if(taddr_hash not in existing_venaddr):
            existing_venaddr.add(taddr_hash)
            vaddr_hash = taddr_hash
            venaddr_addrows_list.append({k: v for k,v in zip(
                           [
                            "id",
                            "business_name",
                            "address",
                            "city",
                            "state",
                            "zipcode",
                            "country",
                            "phoneno"
                          ],
                          [
                            vaddr_hash,
                            goog_businfo.get("busname"),
                            goog_businfo.get("street"),
                            goog_businfo.get("city"),
                            goog_businfo.get("state"),
                            goog_businfo.get("zipcode"),
                            goog_businfo.get("country"),
                            ""
                           ])})
            #venaddr_addrows_list.append({k: v for k,v in zip(vendaddr_cols,vendaddr_vals)})
          #
          else: vaddr_hash = taddr_hash

        else:
          print(f"NO ADDRESS FOR {shrt_desc}")

        vendors_addrows_list.append({k: v for k,v in zip(
                                [
                                  "id",
                                  "type",
                                  "business_name",
                                  "shrt_desc",
                                  "full_desc",
                                  "website",
                                  "addr_id"
                                ],
                                [
                                  vend_hash,
                                  "GENERAL",
                                  goog_businfo.get("busname") if has_businfo else "",
                                  shrt_desc,
                                  full_desc,
                                  "",
                                  vaddr_hash
                                ])})
        #vendors_addrows_list.append({k: v for k,v in zip(vendor_cols,vendor_vals)})

        bAddToDb = True if(0 == (len(vendors_addrows_list) % DB_ADD_TEMPO)) else False
        if (True == bAddToDb): add_vend_db()

      else:
          print(f"=== {rdx} from spreadsheet already exists.")
          print(f"    {len(shrt_desc)} : {shrt_desc}")
          print(f"    {len(full_desc)} : {full_desc}")
      
      #------------------------------------------------------------------
      #    Adding the financials information...
      #------------------------------------------------------------------
      if(fina_hash not in existing_fininst):
        existing_fininst.add(fina_hash)
        fdx = fdx + 1
        faddr_hash = DB_EMPTYADDR_HASH
        print(f"+++ {fdx} new financial to add.")
        print(f"    {len(instut)} : {instut}")
        print(f"    {len(acntno)} : {acntno}")
        print(f"    {len(acntnm)} : {acntnm}")
        goog_businfo = gg.goog_get_business_address(instut)
        has_businfo  = True if len(goog_businfo) > 0 else False
        print(f"{instut} got business info of {len(goog_businfo)}")

        if has_businfo:
          taddr_hash = zlib.crc32(
                      (goog_businfo.get("street")  +
                       goog_businfo.get("city")    +
                       goog_businfo.get("state")   +
                       str(goog_businfo.get("zipcode")) +
                       goog_businfo.get("country")
                      ).encode("utf-8"))

          #IN existing financial address  
          if (taddr_hash in existing_finaddr): 
            faddr_hash = taddr_hash #Remember to set faddr to the existing hash...
          #NOT in existing financial address  
          else:
            existing_finaddr.add(taddr_hash)
            faddr_hash = taddr_hash
            finaddr_addrows_list.append({k: v for k,v in zip(
                                          [
                                            "id",
                                            "location_name",
                                            "address",
                                            "city",
                                            "state",
                                            "zipcode",
                                            "country",
                                            "phoneno"
                                          ],
                                          [
                                            faddr_hash,
                                            goog_businfo.get("busname"),
                                            goog_businfo.get("street"),
                                            goog_businfo.get("city"),
                                            goog_businfo.get("state"),
                                            goog_businfo.get("zipcode"),
                                            goog_businfo.get("country"),
                                            ""
                                          ])})
            #finaddr_addrows_list.append({k: v for k,v in zip(finaddr_cols,finaddr_vals)})


        date_str = datetime.now().strftime("%m-%d-%Y")
        type_str = "BANK" if ("BANKS" == spreadsheet_ky) else "CCARD"

        fininst_addrows_list.append({k: v for k,v in zip(
                                          [
                                            "id",             #fininst_addrow[col] = fina_hash
                                            "type",           #fininst_addrow[col] = type_str
                                            "institution",    #fininst_addrow[col] = instut
                                            "accnumb_abrv",   #fininst_addrow[col] = acntno 
                                            "account_desc",   #fininst_addrow[col] = acntnm 
                                            "routing_numb",   #fininst_addrow[col] = acntnm 
                                            "account_numb",   #fininst_addrow[col] = acntnm 
                                            "balance",        #fininst_addrow[col] = 0.00
                                            "interest_rate",  #fininst_addrow[col] = 0.00
                                            "expiration_date",#fininst_addrow[col] = date_str 
                                            "addr_id"         #fininst_addrow[col] = faddr_hash
                                          ],
                                          [
                                            fina_hash,
                                            type_str,
                                            instut,
                                            acntno,
                                            acntnm,
                                            "",
                                            "",
                                            0.00,
                                            0.00,
                                            date_str,
                                            faddr_hash
                                          ])})
        #fininst_addrows_list.append({k: v for k,v in zip(finst_cols,finst_vals)})

     #---End of for loop 
     #================================================================

     #If there are last remaining left over to add...
     if(len(vendors_addrows_list ) > 0): add_vend_db()
     if(len(fininst_addrows_list ) > 0): add_fina_db()
     #else:
     # print(f"\nNo new vendors. Nothing to insert into the database.\n")

  except HttpError as err:
    print(err)

  print(f"---finished with existing Vendors: {len(existing_vendors)}")
  print(f"---finished with existing Finance: {len(existing_fininst)}")
  print(f"-- Done building from the {spreadsheet_ky} spreadsheet.")
  print(f"--")
#=======================================================================