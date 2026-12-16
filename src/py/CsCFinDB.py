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
       (None  == opts.qry_tname)   and \
       (None  == opts.tst_table)   and \
       (None  == opts.fix_table)   and \
       (False == opts.all_sprshts) and \
       (False == opts.bld_vendors):
       print("Error must specify action. Type -h for usage")
       sys.exit(1)

    spsht_name = ""
    
    r_q_t_x  = True if ((None  != opts.sql_fname) or
                        (None  != opts.qry_tname) or
                        (None  != opts.tst_table) or 
                        (None  != opts.fix_table)) else False
    if(not r_q_t_x):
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
       (True  == opts.all_sprshts)) and r_q_t_x:
        print(f"Error: Do not specify spreadsheet name or -a option with -r or -q or -t option. Type -h for usage")
        sys.exit(1)

    #Initialize the Google information
    gg.goog_init()

    #Initialize the SqlAlchemy information
    sdg.sqa_init()

    #Query Table
    if(opts.qry_tname):
      sdf.query_table_contents(opts.qry_tname)

    #Test table
    elif(opts.tst_table):
      sdf.test_table_contents(opts.tst_table)

    #Fix table
    elif(opts.fix_table):
      sdf.fix_vendor_addresses(opts.fix_table)

    #Run a sql file name
    elif(opts.sql_fname):
      sdf.execute_sql_script(opts.sql_fname)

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