"""
============================================================
      Functions to access the DB using SQLAlchemy...
============================================================
"""
import zlib
import sys
import os.path
import pyparsing as pp
from datetime import datetime
from dotenv import load_dotenv

from typing import List
from typing import Optional

import urllib.parse

#Google API imports

from   googleapiclient.errors import HttpError

#SqlAlchemy imports
import sqlalchemy as SQA
from sqlalchemy import text,\
                       String,\
                       update,\
                       inspect,\
                       ForeignKey,create_engine

from sqlalchemy import or_  as sqa_or
from sqlalchemy import and_ as sqa_and

from sqlalchemy.orm import DeclarativeBase,\
                           mapped_column,\
                           relationship,\
                           Session,\
                           Mapped

from sqlalchemy.engine import URL
from sqlalchemy.dialects.postgresql import insert as pg_insert


#Local imports
import desc_parsing_funcs as desc_parse      
import global_googles as gg
import sqa_db_globals as sdg

"""
------------------------------------------------------------------------
   Read and execute an sql script file on the database.
------------------------------------------------------------------------
"""
def execute_sql_script(sql_fname : str):
  """Execute a file sql commands on the database 

    Args:
       sql_fname: The name of the sql file script to run

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """
  print(f"Executing sql script {sql_fname} on the database.")
  if None == sdg.PG_SQA_URL:
    print(f"ERROR: The SqlAclchemy URL is not initialized.")
    return False

  #Create a database engine using SQLAlchemy
  print(f"Creating database engine {sdg.PG_SQA_URL}...")
  sqa_engine = create_engine(sdg.PG_SQA_URL)
  print(f"Created database engine")

  #open the SQL script file and read its contents  
  try:
    with open(sql_fname, "r", encoding="utf-8") as sql_file:
      sql_script    = sql_file.read()
      sql_statements = sql_script.split(";")
      if(0  == len(sql_statements)):
        print(f"ERROR: file {sql_fname} does not contain any sql statements")
        return False
  except FileNotFoundError:
    print(f"ERROR: file {sql_fname} does not exist")
    return False

  #Execute the sql statements on the database
  with sqa_engine.connect() as sqa_conn:
    print(f"Executing sql statments on engine.\n")
    for sql_stmt in sql_statements:
      sql_stmt = sql_stmt.strip()
      if(len(sql_stmt) > 0): 
        print(f"Executing sql statement: {sql_stmt}\n")
        # Execute the SQL statement on the database
        sqa_conn.execute(text(sql_stmt))
        sqa_conn.commit()  # Commit the changes if it's a modifying statement
        print(f"Statement executed successfully.\n")

  print(f"\nExecuted sql script.")
  return True
#===========================================================================

"""
 ------------------------------------------------------------------------
  Build the vendor information lists
 ------------------------------------------------------------------------
"""
def add_to_vendor_lists(
             sps_shrt_desc: str,
             sps_full_desc: str,
             new_vendors: list[dict[str,any]],exs_vendors: set[int],
             new_venaddr: list[dict[str,any]],exs_venaddr: set[int]):

  """ Add to the vendors information 

    Args:
        sps_shrt_desc: The short description from the spreadsheet
        sps_full_desc: The full descrption from the spreadsheet
        new_vendors  : A list of the new vendors to add to
        exs_vendors  : A list of the existing vendors ids
        new_venaddr  : A list of the new vendors addresses to add to
        exs_venaddr  : A list of the existing vendor ids to add to

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """

  vend_hash = zlib.crc32((sps_shrt_desc + sps_full_desc).encode("utf-8"))
  if(vend_hash not in exs_vendors):
    exs_vendors.add(vend_hash)
    vdx = vdx + 1
    vaddr_hash = sdg.DB_EMPTYADDR_HASH
    print(f"+++ NEW VENDOR.")
    print(f"    {len(sps_shrt_desc)} : {sps_shrt_desc}")
    print(f"    {len(sps_full_desc)} : {sps_full_desc}")

    goog_businfo = gg.goog_get_business_address(sps_shrt_desc)
    has_businfo  = True if len(goog_businfo) > 0 else False
    #print(f"Got business info of {len(goog_businfo)}")
    if not has_businfo:
      print(f"NO ADDRESS FOR {sps_shrt_desc}")
    else:
      taddr_hash = zlib.crc32(
                      (goog_businfo.get("street")  +
                       goog_businfo.get("city")    +
                       goog_businfo.get("state")   +
                       str(goog_businfo.get("zipcode")) +
                       goog_businfo.get("country")).encode("utf-8"))

      if(taddr_hash in exs_venaddr):
        vaddr_hash = taddr_hash
      else: 
        exs_venaddr.add(taddr_hash)
        vaddr_hash = taddr_hash
        new_venaddr.append({k: v for k,v in zip(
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

    #Addded the vendors
    new_vendors.append({k: v for k,v in zip(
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
                          sps_shrt_desc,
                          sps_full_desc,
                          "",
                          vaddr_hash
                          ])})

    #bAddToDb = True if(0 == (len(new_vendors) % DB_ADD_TEMPO)) else False
    #if (True == bAddToDb): add_vend_db()
    #else:
    #      print(f"=== {rdx} from spreadsheet already exists.")
    #      print(f"    {len(sps_shrt_desc)} : {shrt_desc}")
    #      print(f"    {len(sps_full_desc)} : {full_desc}")

"""
 ------------------------------------------------------------------------
  Build the financial information lists
 ------------------------------------------------------------------------
"""
def add_to_finance_lists(
             sps_instut: str, 
             sps_acntno: str, 
             sps_acntnm: str, 
             fina_type:  str, # CCARD | BANK | DIGITAL ....
             new_finance: list[dict[str,any]],exs_finance: set[int],
             new_finaddr: list[dict[str,any]],exs_finaddr: set[int]):

  """ Add to the financial information 

    Args:
        sps_acntno: The account no from the spreadsheet
        sps_instut: The institution from the spreadsheet
        sps_acntnm: The account name from the spreadsheet
        fina_type:  CCARD | BANK | DIGITAL ....
        new_finance : A list of the new finacials to add to
        exs_finance : A list of the existing finacials ids
        new_finaddr : A list of the new finacials addresses to add to
        exs_finaddr : A list of the existing finacials ids to add to

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """

  print(f"Building fiancial info for :\nsps_acntno : {sps_acntno}\nsps_instut : {sps_instut}\nsps_acntnm : {sps_acntnm}")
  print(f"of financial type : {fina_type}...")
  print(f"---Before financial instruments: {len(new_finance)}")
  print(f"---Before financial addresses:   {len(new_finaddr)}")
  fina_hash = zlib.crc32((sps_acntno + sps_instut + sps_acntnm).encode("utf-8"))
  #fina_hash = zlib.crc32((diginame + diginame + diginame).encode("utf-8"))

  #------------------------------------------------------------------
  #    Adding the financials information...
  #------------------------------------------------------------------
  if(fina_hash in exs_finance):
    print(f"|** Existing Financial\n") 
    return
  else:
    print(f"|++ Add new  Financial\n") 
    exs_finance.add(fina_hash)
    faddr_hash = sdg.DB_EMPTYADDR_HASH
    fina_goog_businfo = gg.goog_get_business_address(sps_instut)
    has_businfo  = True if len(fina_goog_businfo) > 0 else False
    print(f"Financial Address: {fina_goog_businfo}")
    if has_businfo:
      taddr_hash = zlib.crc32(
                      (fina_goog_businfo.get("street")  +
                       fina_goog_businfo.get("city")    +
                       fina_goog_businfo.get("state")   +
                       str(fina_goog_businfo.get("zipcode")) +
                       fina_goog_businfo.get("country")
                      ).encode("utf-8"))

       #IN existing financial address  
      if (taddr_hash in exs_finaddr): 
          faddr_hash = taddr_hash #Remember to set faddr to the existing addr hash...

      #NOT in existing financial address  
      else:
        exs_finaddr.add(taddr_hash)
        faddr_hash = taddr_hash
        new_finaddr.append({k: v for k,v in zip(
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
                                            fina_goog_businfo.get("busname"),
                                            fina_goog_businfo.get("street"),
                                            fina_goog_businfo.get("city"),
                                            fina_goog_businfo.get("state"),
                                            fina_goog_businfo.get("zipcode"),
                                            fina_goog_businfo.get("country"),
                                            ""
                                          ])})

    #Placeholder date..
    date_str = datetime.now().strftime("%m-%d-%Y")

    new_finance.append({k: v for k,v in zip(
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
                                            fina_type,
                                            sps_instut,
                                            sps_acntno,
                                            sps_acntnm,
                                            "",
                                            "",
                                            0.00,
                                            0.00,
                                            date_str,
                                            faddr_hash
                                          ])})

  print(f"---After financial instruments: {len(new_finance)}")
  print(f"---After financial addresses:   {len(new_finaddr)}")

"""
 ------------------------------------------------------------------------
  Fix a vendor table addresses within the database
 ------------------------------------------------------------------------
"""
def fix_vendors(table_name = "vendors"):
  """ Query a table from the database contents

    Args:
       table_name: The name of the table to fix

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """
  print(f"Begin fixing the {table_name} table...")

  if None == sdg.PG_SQA_URL:
    print(f"ERROR: The SqlAclchemy URL is not initialized.")
    return False

  print(f"  Creating database engine {sdg.PG_SQA_URL}...")
  sqa_engine = create_engine(sdg.PG_SQA_URL)
  print(f"  Created database engine.\n")

  #Check for existence of the given tablename in database.
  sqa_inspect = inspect(sqa_engine)
  db_tables   = sqa_inspect.get_table_names()
  if(table_name not in db_tables):
    print(f"ERROR: Given table name \"{table_name}\" does not exist in database tables {db_tables}")
    return False


  vendors_table = SQA.Table("vendors",              SQA.MetaData(),autoload_with=sqa_engine)
  venaddr_table = SQA.Table("vendor_addresses",     SQA.MetaData(),autoload_with=sqa_engine)
  fininst_table = SQA.Table("financial_instruments",SQA.MetaData(),autoload_with=sqa_engine)
  finaddr_table = SQA.Table("financial_addresses",  SQA.MetaData(),autoload_with=sqa_engine)

  vendors_hdrs = vendors_table.columns.keys()
  print(f"Table Headers:\n{vendors_hdrs}")
  vendors_idxs = {hdr:idx for idx,hdr in enumerate(vendors_hdrs)}

  vndid_idx = vendors_idxs["id"]
  sdesc_idx = vendors_idxs["shrt_desc"]

  #Get all the ids from the database...
  vendors_id_stmt = SQA.select(vendors_table.c.id)
  venaddr_id_stmt = SQA.select(venaddr_table.c.id)
  fininst_id_stmt = SQA.select(fininst_table.c.id)
  finaddr_id_stmt = SQA.select(finaddr_table.c.id)

  with sqa_engine.connect() as sqa_conn:
    sqa_vendors_list = sqa_conn.scalars(vendors_id_stmt).all()
    sqa_venaddr_list = sqa_conn.scalars(venaddr_id_stmt).all()
    sqa_fininst_list = sqa_conn.scalars(fininst_id_stmt).all()
    sqa_finaddr_list = sqa_conn.scalars(finaddr_id_stmt).all()

  if(0 == len(sqa_vendors_list)):
    print(f"ERROR: No vendors currently in the database to fix.")
    return False

  existing_venaddr = set()
  existing_finaddr = set()
  existing_fininst = set()

  if(len(sqa_venaddr_list) > 0):
    existing_venaddr.update(sqa_venaddr_list)
    print(f"---Begin with existing vendor addresses: {len(existing_venaddr)}")

  if(len(sqa_fininst_list) > 0):
    existing_fininst.update(sqa_fininst_list)
    print(f"---Begin with existing financial instruments: {len(existing_fininst)}")

  if(len(sqa_finaddr_list) > 0):
    existing_finaddr.update(sqa_finaddr_list)
    print(f"---Begin with existing financial addresses: {len(existing_finaddr)}")

  fixed_vendors = []

  added_venaddr = []
  added_fininst = []
  added_finaddr = []

  #Get the problematic address vendors from the database
  with sqa_engine.connect() as sqa_conn:

    print(f"Querying problem vendors from the {table_name} table...")

    sqa_stmt = SQA.select(vendors_table).where(vendors_table.c.business_name == "")

    #sqa_stmt = SQA.select(vendors_table).where(
    #              sqa_and(vendors_table.c.shrt_desc.icontains("Id:"),
    #                      vendors_table.c.shrt_desc.icontains("Des:"),
    #                      vendors_table.c.shrt_desc.icontains("Indn:"),
    #                      vendors_table.c.shrt_desc.icontains("CO ID:")))

    sqa_result = sqa_conn.execute(sqa_stmt).fetchall()
    num_rows = len(sqa_result)
    print(f"Queried {num_rows} problem vendors from the {table_name} table.")

    for empty_row in sqa_result:
      sdesc = empty_row[sdesc_idx]
      try:
       print(f"\nParsing problem address: {sdesc}")
       parse_func = desc_parse.use_parse_func(sdesc)
       print(f"Using parse function {parse_func.__name__}")

       #Dont have a solution...
       if not "parse_desc_purchase_w_state" == parse_func.__name__ : 
         print("")
         continue

       parsed_desc,parsed_dict = parse_func(sdesc)
       print(f"parsed_desc : {parsed_desc}")
       print(f"parsed_dict : {parsed_dict}\n")

       parsed_ftxt = parsed_dict.get("ftxt","") if "parse_desc_w_des_id" == parse_func.__name__  else ""

       query_with = parsed_desc
       if "city_irl" in parsed_dict:
          query_with += f",{parsed_dict.get("city_irl","")},{parsed_dict.get("state","")}"
          print(f"query_with : {query_with}\n")

       goog_businfo = gg.goog_get_business_address(query_with)
       has_businfo  = True if len(goog_businfo) > 0 else False
       #print(f"Got business info of {len(goog_businfo)}")
       print(f"{goog_businfo}\n")
       #if(1):continue
       
       if not has_businfo:
         pass
       else:
        vaddr_hash = zlib.crc32(
                      (goog_businfo.get("street","")  +
                       goog_businfo.get("city","")    +
                       goog_businfo.get("state","")   +
                       str(goog_businfo.get("zipcode","")) +
                       goog_businfo.get("country")).encode("utf-8"))

        if(vaddr_hash not in existing_venaddr):
          existing_venaddr.add(vaddr_hash)
          added_venaddr.append({k: v for k,v in zip(
                  ["id",
                   "business_name",
                   "address",
                   "city",
                   "state",
                   "zipcode",
                   "country",
                   "phoneno"
                  ],
                  [vaddr_hash,
                   goog_businfo.get("busname",""),
                   goog_businfo.get("street",""),
                   goog_businfo.get("city",""),
                   goog_businfo.get("state",""),
                   goog_businfo.get("zipcode",""),
                   goog_businfo.get("country",""),
                   ""
                  ])})

        fixed_vendors.append({k: v for k,v in zip(
                  ["id",
                   "business_name",
                    "addr_id"
                  ], 
                  [empty_row[vndid_idx],
                   goog_businfo.get("busname",""),
                   vaddr_hash
                  ])})

       #Check if the financial is digital
       diginm = \
        parsed_desc if (desc_parse.is_digital(parsed_desc)) else \
        parsed_ftxt if (desc_parse.is_digital(parsed_ftxt)) else ""

       #print(f"!!! DIGINAME : {diginm}")
     
       if(desc_parse.is_digital(diginm)):
          print(f"!!! DIGITAL : {sdesc}")
          print(f"!!! DIGNAME : {diginm}")
          add_to_finance_lists(
             diginm, 
             diginm, 
             diginm, 
             "DIGITAL",
             added_fininst, existing_fininst,
             added_finaddr, existing_finaddr
          )
          
          
      except Exception as err:
        print(f"Failed parse : {sdesc}")
        print(f"{err}")
        pass
      # End of processing of row
      #------------------------------------------------------------------      
        
  print(f"Num fixed_vendors   : {len(fixed_vendors)}")
  print(f"Num fixed_venaddr   : {len(added_venaddr)}")
  print(f"Num added_finacials : {len(added_fininst)}")
  print(f"Num added_finaddres : {len(added_finaddr)}")

  print(f"Adding {len(added_finaddr)} to financial_addresses table...")
  if(0 < len(added_finaddr)):
    insert_finaddr = SQA.insert(finaddr_table)
    with sqa_engine.connect() as sqa_conn:
        sqa_conn.execute(insert_finaddr,added_finaddr) 
        sqa_conn.commit()
        print(f"Added {len(added_finaddr)} to financial_addresses table.")

  print(f"Adding {len(added_fininst)} to financial_instruments table...")
  if(0 < len(added_fininst)):
    insert_fininst = SQA.insert(fininst_table)
    with sqa_engine.connect() as sqa_conn:
        sqa_conn.execute(insert_fininst,added_fininst) 
        sqa_conn.commit()
        print(f"Added {len(added_fininst)} to financial_instruments table.")

  print(f"Adding {len(added_venaddr)} to vendor_addresses table...")
  if(0 < len(added_venaddr)):
    insert_venaddr = SQA.insert(venaddr_table)
    with sqa_engine.connect() as sqa_conn:
        sqa_conn.execute(insert_venaddr,added_venaddr) 
        sqa_conn.commit()
        print(f"Added {len(added_venaddr)} to vendor_addresses table.")

  sorted_fxd = sorted(fixed_vendors,key=lambda d: d["id"])

  print(f"Fixing {len(sorted_fxd)} in vendors table.")
  if(0 < len(fixed_vendors)):
    with Session(sqa_engine) as sqa_session:
       insert_stmt = pg_insert(vendors_table).values(sorted_fxd)
       upsert_stmt = insert_stmt.on_conflict_do_update(
          index_elements=["id"],
          set_={"business_name":insert_stmt.excluded.business_name,"addr_id":insert_stmt.excluded.addr_id},
       )
       sqa_session.execute(upsert_stmt)
       sqa_session.commit()
       print(f"Fixed {len(fixed_vendors)} in vendors table.")
       """
        sqa_session.execute(update_vendors,sorted_fxd) 
        #sqa_session.commit()
        print(f"Fixed {len(fixed_vendors)} in vendors table.")
       """
  return True

"""
 ------------------------------------------------------------------------
  Fix a financial tables within the database
 ------------------------------------------------------------------------
"""
def fix_financials():
  """ Query a table from the database contents

    Args:
       table_name: The name of the table to fix

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """
  print(f"Begin fixing the finacials table...")

  if None == sdg.PG_SQA_URL:
    print(f"ERROR: The SqlAclchemy URL is not initialized.")
    return False

  print(f"  Creating database engine {sdg.PG_SQA_URL}...")
  sqa_engine = create_engine(sdg.PG_SQA_URL)
  print(f"  Created database engine.\n")

  #Check for existence of the given tablename in database.
  sqa_inspect = inspect(sqa_engine)
  db_tables   = sqa_inspect.get_table_names()

  #if(table_name not in db_tables):
  #  print(f"ERROR: Given table name \"{table_name}\" does not exist in database tables {db_tables}")
  #  return False

  fininst_table = SQA.Table("financial_instruments",SQA.MetaData(),autoload_with=sqa_engine)
  finaddr_table = SQA.Table("financial_addresses",  SQA.MetaData(),autoload_with=sqa_engine)

  fininst_hdrs = fininst_table.columns.keys()
  print(f"Fininst headers:\n{fininst_hdrs}\n")
  fininst_idxs = {hdr:idx for idx,hdr in enumerate(fininst_hdrs)}

  finaddr_hdrs = finaddr_table.columns.keys()
  print(f"Finaddr headers:\n{finaddr_hdrs}\n")
  finaddr_idxs = {hdr:idx for idx,hdr in enumerate(finaddr_hdrs)}

  """
    "id",
    "location_name",
    "address",
    "city",
    "state",
    "zipcode",
    "country",
    "phoneno"
  """

  #1) Find addr_ids that don't match the address info (probably modified manually) 
  #   and make a list of them
  faddr_curr_chgd = []
  no_addr_id      = 0
  with sqa_engine.connect() as sqa_conn:
    sqa_stmt = SQA.select(finaddr_table)
    print(f"Querying the {finaddr_table.name} table...")
    sqa_rows = sqa_conn.execute(sqa_stmt).fetchall()
    #num_rows = len(sqa_rows)
    print(f"Queried {len(sqa_rows)} rows from the {finaddr_table.name} table.")
    for sqa_row in sqa_rows:
      taddr_curr = sqa_row[finaddr_idxs["id"]]
      if("no location_name" == sqa_row[finaddr_idxs["location_name"]].lower()):
        no_addr_id = taddr_curr
        continue
      taddr_hash = zlib.crc32(
                      (sqa_row[finaddr_idxs["address"]] +
                       sqa_row[finaddr_idxs["city"]]    +
                       sqa_row[finaddr_idxs["state"]]   +
                       sqa_row[finaddr_idxs["zipcode"]] +
                       sqa_row[finaddr_idxs["country"]]).encode("utf-8"))
      sign = "==" if (taddr_curr == taddr_hash) else "!="
      print(f"taddr_curr({taddr_curr}) {sign} taddr_hash({taddr_hash}) : {sqa_row[finaddr_idxs["location_name"]]}")
      if not (taddr_curr == taddr_hash):
        faddr_curr_chgd.append((taddr_curr,taddr_hash))

  #2) Now find references to these addr_ids in the financials table and temporarily switch them
  #   to the NO adress
  if (0 == no_addr_id):
      print("ERROR: did not find empty address in finacial_addresses table")
      return
  if (0 == len(faddr_curr_chgd)):
      print("INFO: did not find any bad addresses to correct")
      return
    
  print(f"INFO: Found {len(faddr_curr_chgd)} rows in the {finaddr_table.name} table to correct.")
  tmpfx_fininst   = []
  fixed_fininst   = []
  finst_curr_chgd = []
  for curr_id,chgd_id in faddr_curr_chgd:
    with sqa_engine.connect() as sqa_conn:
        fininst_stmt = SQA.select(fininst_table).where(fininst_table.c.addr_id == curr_id)
        print(f"Querying the {fininst_table.name} table...")
        fininst_rows = sqa_conn.execute(fininst_stmt).fetchall()
        print(f"Found correctable fininst_rows : {len(fininst_rows)}")
        for fininst_row in fininst_rows: 
          finst_curr_chgd.append((fininst_row[fininst_idxs["id"]],chgd_id))
          #Temporarily switch it to the empty row
          tmpfx_fininst.append({k: v for k,v in zip(
                  ["id",
                    "addr_id"
                  ], 
                  [fininst_row[fininst_idxs["id"]],
                   no_addr_id
                  ])})
          fixed_fininst.append({k: v for k,v in zip(
                  ["id",
                    "addr_id"
                  ], 
                  [fininst_row[fininst_idxs["id"]],
                   chgd_id
                  ])})

  #3)First update the fininst table to the no addresses.
  print(f"Have {len(tmpfx_fininst)} rows in table {fininst_table.name} to temporarily change.")
  if(0 < len(tmpfx_fininst)):
    with Session(sqa_engine) as sqa_session:
     insert_stmt = pg_insert(fininst_table).values(tmpfx_fininst)
     upsert_stmt = insert_stmt.on_conflict_do_update(
                index_elements=["id"],
                set_={"addr_id":insert_stmt.excluded.addr_id},
      )
     sqa_session.execute(upsert_stmt)
     sqa_session.commit()

  #4)Now update the finaddr table with the new primary key.
  for curr_id,chgd_id in faddr_curr_chgd:
    with Session(sqa_engine) as sqa_session:
      finaddr_stmt = (update(finaddr_table)
                       .where(finaddr_table.c.id == curr_id)
                       .values(id = chgd_id)
                     ) 
      sqa_session.execute(finaddr_stmt)
      sqa_session.commit()

  #5)Now update the fininst table with the new addr_id key.
  print(f"Have {len(fixed_fininst)} rows in table {fininst_table.name} to change.")
  if(0 < len(fixed_fininst)):
   with Session(sqa_engine) as sqa_session:
     insert_stmt = pg_insert(fininst_table).values(fixed_fininst)
     upsert_stmt = insert_stmt.on_conflict_do_update(
                index_elements=["id"],
                set_={"addr_id":insert_stmt.excluded.addr_id},
      )
     sqa_session.execute(upsert_stmt)
     sqa_session.commit()
#======================================================================
print("Done")
"""
 ------------------------------------------------------------------------
  Fix a financial tables within the database
 ------------------------------------------------------------------------
"""
def copy_db_to_db(src_to_trg_tables: str = "vendors:Vendors"):
  """ Copy the contents of one database to another

    Args:
       src_to_trg_tables: Colon seperated table names to copy between

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """
  print(f"Copy\nSource database {sdg.PG_SQA_URL}\n to \nTarget database {sdg.PG_SQA_URL1}...")

  if None == sdg.PG_SQA_URL:
    print(f"ERROR: The Source SqlAclchemy URL is not initialized.")
    return False

  if None == sdg.PG_SQA_URL1:
    print(f"ERROR: The Target SqlAclchemy URL is not initialized.")
    return False

  print(f"  Creating source database engine {sdg.PG_SQA_URL}...")
  sqa_src_engine = create_engine(sdg.PG_SQA_URL)
  print(f"  Created source database engine.\n")

  print(f"  Creating target database engine {sdg.PG_SQA_URL1}...")
  sqa_trg_engine = create_engine(sdg.PG_SQA_URL1)
  print(f"  Created target database engine.\n")

  #Check for existence of the given tablename in database.
  sqa_src_inspect = inspect(sqa_src_engine)
  src_db_tables   = sqa_src_inspect.get_table_names()
  print(f" Source database tables {src_db_tables}.\n")


  sqa_trg_inspect = inspect(sqa_trg_engine)
  trg_db_tables   = sqa_trg_inspect.get_table_names()
  print(f" Target database tables {trg_db_tables}.\n")

  tbl_wd  = pp.Word(pp.alphas + "_")
  tbls    = tbl_wd("src_tbl") + \
            pp.Literal(":").suppress()     + \
            tbl_wd("trg_tbl")

  tbls_parsed = tbls.parse_string(src_to_trg_tables).as_dict()
  print(f"Copy tables {tbls_parsed}.\n")

  if(not tbls_parsed["src_tbl"] in src_db_tables):
    print(f"ERROR: Table {tbls_parsed["src_tbl"]} not in source database")
    sys.exit(1)

  if(not tbls_parsed["trg_tbl"] in trg_db_tables):
    print(f"ERROR: Table {tbls_parsed["trg_tbl"]} not in target database")
    sys.exit(1)

  #trg_table = SQA.Table(tbls_parsed["src_tbl"],SQA.MetaData(),autoload_with=sqa_src_engine)
  #finaddr_table = SQA.Table("financial_addresses",  SQA.MetaData(),autoload_with=sqa_engine)
  
  
  src_table = SQA.Table(tbls_parsed["src_tbl"],SQA.MetaData(),autoload_with=sqa_src_engine)
  trg_table = SQA.Table(tbls_parsed["trg_tbl"],SQA.MetaData(),autoload_with=sqa_trg_engine)
  trg_hdrs = trg_table.columns.keys()

  trg_data = []
  with sqa_src_engine.connect() as sqa_conn:
    src_rows = sqa_conn.execute(SQA.select(src_table)).fetchall()
    print(f"Queried {len(src_rows)} rows from the {src_table.name} table.")
    for src_row in src_rows:
      trg_data.append({k: v for k,v in zip(trg_hdrs,src_row)})

  #print(f"Target rows to add\n{trg_data}")
  print(f"!!! Inserting {len(trg_data)} new data into the target database\n")

  table_insert = SQA.insert(trg_table)
  with sqa_trg_engine.begin() as sqa_conn:
       sqa_conn.execute(table_insert, trg_data) 

  print(f"!!! Inserted {len(trg_data)} new data into the database.")
  print(f"!!! -------------------------------------------------------------------\n")


"""

 ------------------------------------------------------------------------
  Query a table's contents from the database
 ------------------------------------------------------------------------
"""
def query_table_contents(table_name = "vendors"):
  """ Query a table from the database contents

    Args:
       table_name: The name of the table to query

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """
  print(f"Begin querying the {table_name} table...")
#======================================================================


"""
 ------------------------------------------------------------------------
  Test a database table's contents.
 ------------------------------------------------------------------------
"""
def test_table_contents(table_name = "vendors"):
  """ Query a table from the database contents

    Args:
       table_name: The name of the table to query

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """
  print(f"Begin test {table_name} table...")

  if None == sdg.PG_SQA_URL:
    print(f"ERROR: The SqlAclchemy URL is not initialized.")
    return False

  print(f"  Creating database engine {sdg.PG_SQA_URL}...")
  sqa_engine = create_engine(sdg.PG_SQA_URL)
  print(f"  Created database engine.\n")

  #Check for existence of the given tablename in database.
  sqa_inspect = inspect(sqa_engine)
  db_tables   = sqa_inspect.get_table_names()

  if(table_name not in db_tables):
    print(f"ERROR: Given table name \"{table_name}\" does not exist in database tables {db_tables}")
    return False
  
  db_table = SQA.Table(table_name, SQA.MetaData(),autoload_with=sqa_engine)

  db_table_hdrs = db_table.columns.keys()
  print(f"Table Headers:\n{db_table_hdrs}")
  db_table_hdr_idxs = {hdr:idx for idx,hdr in enumerate(db_table_hdrs)}


  print(f"Table Key Indexs\n{db_table_hdr_idxs}")
  sdesc_idx = db_table_hdr_idxs["shrt_desc"]
 

  #sqa_stmt = SQA.select(db_table).where(
  #                      db_table.c.business_name == "",
  #                      db_table.c.full_desc.startswith("CHECKCARD"))

  with sqa_engine.connect() as sqa_conn:
    sqa_stmt = SQA.select(db_table).where(db_table.c.business_name == "")
    #sqa_stmt = SQA.select(db_table).where(
    #              sqa_and(db_table.c.shrt_desc.icontains("Id:"),
    #                      db_table.c.shrt_desc.icontains("Des:"),
    #                      db_table.c.shrt_desc.icontains("Indn:"),
    #                      db_table.c.shrt_desc.icontains("CO ID:"))
    #                 )
    print(f"Querying the {table_name} table...")
    sqa_rows = sqa_conn.execute(sqa_stmt).fetchall()
    num_rows = len(sqa_rows)
    print(f"Queried {len(sqa_rows)} rows from the {table_name} table.")
   
    matched_count = 0
    for sqx,sqa_row in enumerate(sqa_rows):
      sdesc = sqa_row[sdesc_idx]
      #print(f"Row: {sqa_row}")
      #print(f"{sqx:03d} \t {sdesc}")
      #print(f"\"{sdesc}\",")
      #continue

      try:
       #print(f"Parsing - {sdesc}")
       parse_func = desc_parse.use_parse_func(sdesc)
       #print(f"Uses parse function {parse_func.__name__}\n")

       if "parse_desc_w_state" == parse_func.__name__ : 
        print(f"\"{sdesc}\",")

       continue
        #pass

       if(1):continue
       parsed_desc,parsed_dict = parse_func(sdesc)
       print(f"parsed_desc : {parsed_desc}")
       print(f"parsed_dict : {parsed_dict}\n")
      except Exception as err:
        print(f"Failed parse : {sdesc}")
        pass

    print(f"\nNum rows : {num_rows} - {matched_count} = {num_rows - matched_count}")
      #print(f"\nGetting business address of : {sdesc}\n")
      #if("Southwes," in sdesc):
      #  print(f"Bef {sdesc} !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
      #  sdesc = sdesc.replace("Southwes,","Southwest,")
      #  print(f"Aft {sdesc} !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
      #print(f"-----------------------------------------")




  return True