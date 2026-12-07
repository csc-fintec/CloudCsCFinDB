"""
============================================================
      Functions to access the DB using SQLAlchemy...
============================================================
"""

import sys
import os.path

from dotenv import load_dotenv

from typing import List
from typing import Optional

import urllib.parse

#Google API imports
import global_googles as gg
from googleapiclient.errors import HttpError

import desc_parsing_funcs as desc_parse      

import sqlalchemy as SQA

from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship
from sqlalchemy import create_engine, text,inspect
from sqlalchemy.engine import URL
import urllib.parse

#PostgreSQL database connection constants
PG_DRIVER = "postgresql+psycopg"
PG_USER   = "legba"
PG_HOST   = "localhost"
PG_PORT   = "5432"
PG_DBNAME = "cscfindbx"

#SqlAlchemy connection url. Initialized in sqa_init
PG_SQA_URL = None


""""
 ------------------------------------------------------------------------------
  Initialize the SQLAlchemy URL and database.
------------------------------------------------------------------------------
"""
def sqa_init():

  global PG_SQA_URL

  print("Initializing SqlAlchemy URL connection...")
  if os.path.exists("./.env"):
    load_dotenv()
    pgdb_passwd = os.getenv("ENV_PGDB_PASSWORD")

    if not pgdb_passwd:
      raise ValueError("The PostGreSQL password found in env. Check .env file")
    else:
      PG_SQA_URL = URL.create(
                  drivername=PG_DRIVER,
                  username=PG_USER,
                  password=pgdb_passwd,
                  host=PG_HOST,
                  port=PG_PORT,
                  database="cscfindbx"
      )
      print("Initialized SqlAlchemy URL connection.")
  else:    
      raise ValueError("Missing .env for SqlAlchemy connection credentials")

#===========================================================================

"""
------------------------------------------------------------------------
   Read and execute an sql script file on the database.
------------------------------------------------------------------------
"""
def execute_sql_script(sql_fname):
  """Execute a file sql commands on the database 

    Args:
       sql_fname: The name of the sql file script to run

    Returns:
        True if success False if failure

    Raises:
        Nothing
  """
  print(f"Executing sql script {sql_fname} on the database.")
  if None == PG_SQA_URL:
    print(f"ERROR: The SqlAclchemy URL is not initialized.")
    return False

  #Create a database engine using SQLAlchemy
  print(f"Creating database engine {PG_SQA_URL}...")
  sqa_engine = create_engine(PG_SQA_URL)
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

  if None == PG_SQA_URL:
    print(f"ERROR: The SqlAclchemy URL is not initialized.")
    return False

  print(f"  Creating database engine {PG_SQA_URL}...")
  sqa_engine = create_engine(PG_SQA_URL)
  print(f"  Created database engine.\n")

  #Check for existence of the given tablename in database.
  sqa_inspect = inspect(sqa_engine)
  db_tables   = sqa_inspect.get_table_names()

  if(table_name not in db_tables):
    print(f"ERROR: Given table name \"{table_name}\" does not exist in database tables {db_tables}")
    return False
  
  db_table = SQA.Table(table_name, SQA.MetaData(),autoload_with=sqa_engine)
  db_table_hdrs = db_table.columns.keys()

  with sqa_engine.connect() as sqa_conn:
    #Query the vendors table
    print(f"Querying the {table_name} table...")
    sqa_result = sqa_conn.execute(SQA.select(db_table)).fetchall()
    print(f"Queried {len(sqa_result)} rows from the {table_name} table.")
    print(f"{table_name} columns:\n{db_table_hdrs}")
    print(f"------------------------------------------------------------")
    for sqa_row in sqa_result:
      print(sqa_row)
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

  if None == PG_SQA_URL:
    print(f"ERROR: The SqlAclchemy URL is not initialized.")
    return False

  print(f"  Creating database engine {PG_SQA_URL}...")
  sqa_engine = create_engine(PG_SQA_URL)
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
    print(f"Querying the {table_name} table...")
    sqa_result = sqa_conn.execute(sqa_stmt).fetchall()
    num_rows = len(sqa_result)
    print(f"Queried {len(sqa_result)} rows from the {table_name} table.")
    #print(sqa_result)
    #if(1): sys.exit(1)
    matched_count = 0
    for sqx,sqa_row in enumerate(sqa_result):
      sdesc = sqa_row[sdesc_idx]
      #print(f"{sqx:03d} \t {sdesc}")
      #print(f"\"{sdesc}\",")
      #if(1):continue
      try:
       print(f"bef parsing : {sdesc}")
       parse_func = desc_parse.use_parse_func(sdesc)
       print(f"Using parse function {parse_func.__name__}")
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
  """_summary_
      try:
        #sdesc_parsed = desc_parse.ckg.parse_string(sdesc)
        #print(sdesc_parsed.dump())
        #goog_businfo = gg.goog_get_business_address(sdesc_parsed.bus_textnm)
        #has_businfo  = True if len(goog_businfo) > 0 else False
        #print(f"Got business info of {len(goog_businfo)}")

        goog_businfo = gg.goog_get_business_address(sdesc)
        if(40 == sqx): sys.exit(1)

      except Exception as err:
         print(err)
  """



  return True