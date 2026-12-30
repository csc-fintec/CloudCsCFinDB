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

import sqa_db_funcs   as sdf 
import sqa_db_globals as sdg 

import tiller_sprsht_io as tsi


"""
  -------------------------------------------------------------------------
   Create command line options 
  -------------------------------------------------------------------------
"""
def create_cmdline_parser():
    """Create command line parser 

    Args:
        None

    Returns:
        An instance of optparse OptionParser

    Raises:
        Nothing
    """
    usage = "usage: %prog spreadsheet[BANKS|CCARD|CITIBANK] [options]"
    p = optparse.OptionParser(usage=usage)

    p.add_option("-r","--run_sql",
                 dest="sql_fname",
                 action="store",
                 help="Execute the sql script file on the database."
                )
    p.add_option("-a","--all_spreadsheets",
                 dest="all_sprshts",
                 action="store_true",
                 default=False,
                 help="Read from all the Tiller spreadsheets"
                )
    p.add_option("-q","--query_table",
                 dest="qry_tname",
                 action="store",
                 help="Query a database table contents."
                )
    p.add_option("-t","--test_table",
                 dest="tst_table",
                 action="store",
                 help="Test a database table contents."
                )
    p.add_option("-x","--fix_table",
                 dest="fix_table",
                 action="store",
                 help="Fix a database table. E.g. the addresses in the vendor table in the database."
                )
    p.add_option("-b","--build_vendors",
                 dest="bld_vendors",
                 action="store_true",
                 default=False,
                 help="Build the vendors table from the given spreadsheet."
                )
    p.add_option("-d","--db_name",
                 dest="db_name",
                 action="store",
                 help="Use the given database name"
                )
    p.add_option("--transfer_to",
                 dest="to_db_name",
                 action="store",
                 help="transfer to this database name"
                )
    return p
#===========================================================================

"""
  -------------------------------------------------------------------------
   Main function  
  -------------------------------------------------------------------------
"""
if __name__ == "__main__":

    opts,args = create_cmdline_parser().parse_args()

    if (0     == len(args))        and \
       (None  == opts.sql_fname)   and \
       (None  == opts.db_name)   and \
       (None  == opts.to_db_name)   and \
       (None  == opts.qry_tname)   and \
       (None  == opts.tst_table)   and \
       (None  == opts.fix_table)   and \
       (False == opts.all_sprshts) and \
       (False == opts.bld_vendors):
       print("Error must specify action. Type -h for usage")
       sys.exit(1)

    spsht_name = ""
    
    r_q_t_x_ta  = True if ((None != opts.sql_fname) or
                          (None  != opts.qry_tname) or
                          (None  != opts.tst_table) or 
                          (None  != opts.to_db_name) or 
                          (None  != opts.fix_table)) else False
    if(not r_q_t_x_ta):
      if (len(args) < 1) and not opts.all_sprshts:
       print("Error: Must specify spreadsheet name or use -all_spreadsheets option. Type -h for usage")
       sys.exit(1)
      elif (len(args) > 0) and opts.all_sprshts:
       print("Error: Either specify spreadsheet name or use -all_spreadsheets option. Type -h for usage")
       sys.exit(1)
      elif (len(args) > 0):
       spsht_name = args[0].upper()
       if(spsht_name not in tsi.TILLER_SPRSH_DICT):
         print(f"Error invalid spreadsheet name {spsht_name}. Type -h for usage")
         sys.exit(1)
       else:
         print(f"Spreadsheet name : {spsht_name}")

    if((0     != len(args))         or  \
       (True  == opts.all_sprshts)) and r_q_t_x_ta:
        print(f" num args {len(args)} : args {args}")
        print(f" ops.all_sprshts {opts.all_sprshts}")
        print(f"Error: Do not specify spreadsheet name or -a option with -r or -q or -t option. Type -h for usage")
        sys.exit(1)

    #Initialize the Google information
    gg.goog_init()

    #Initialize the SqlAlchemy information
    if(opts.db_name):
      sdg.sqa_init(opts.db_name)
    else:
      sdg.sqa_init()

    #Query Table
    if(opts.qry_tname):
      sdf.query_table_contents(opts.qry_tname)

    #Test table
    elif(opts.tst_table):
      sdf.test_table_contents(opts.tst_table)

    #Run a sql file name
    elif(opts.sql_fname):
      sdf.execute_sql_script(opts.sql_fname)

    #Transfer between databases 
    elif(opts.to_db_name):
      if not opts.db_name:
        print(f"ERROR: Must specify use -d to specify source database to use with -transfer_to option.")
        sys.exit(1)
      sdg.sqa_init(opts.to_db_name)
      print(f"!!!")
      print(f"!!! ====================================================================")
      print(f"!!! Transfer information in database:")
      print(f"!!!    {opts.db_name} -> {opts.to_db_name}")
      print(f"!!! ====================================================================")
      sdf.copy_db_to_db()

    #Fix table
    elif(opts.fix_table):
      if("vendors" == opts.fix_table.lower()):
        sdf.fix_vendors(opts.fix_table)
      elif("financials" == opts.fix_table.lower()):
        sdf.fix_financials()
      else:
        print(f"ERROR: {opts.fix_table} is an unknown table name to fix. Use Vendors or Financials")

    #Build vendor tables
    elif(opts.bld_vendors):
        if(0 != len(spsht_name)):
          tsi.build_db_from_sprsht(spsht_name,tsi.TILLER_SPRSH_DICT[spsht_name])
        elif (opts.all_sprshts):
          for spx,(spsht_nm,spsht_id) in enumerate(tsi.TILLER_SPRSH_DICT.items()):
            print(f"!!!")
            print(f"!!! ======================================================")
            print(f"!!! Building from spreadsheet name : {spsht_nm}")
            print(f"!!! ======================================================")
            print(f"!!!")
            tsi.build_db_from_sprsht(spsht_nm,spsht_id)

    else:
        print("Unsupported option")