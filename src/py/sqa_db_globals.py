"""
=========================================================
   The globals of sqlAlchemy and the database
=========================================================
"""
import sys
import os.path
import zlib

from dotenv import load_dotenv
from sqlalchemy.engine import URL

#PostgreSQL database connection constants
PG_DRIVER = "postgresql+psycopg"
PG_USER   = "legba"
PG_HOST   = "localhost"
PG_PORT   = "5432"
PG_DBNAME = "cscfindby"

#SqlAlchemy connection url. Initialized in sqa_init
PG_SQA_URL  = None
PG_SQA_URL1 = None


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


""""
 ------------------------------------------------------------------------------
  Initialize the SQLAlchemy URL and database.
------------------------------------------------------------------------------
"""
def sqa_init(use_dbname: str = PG_DBNAME):


  global PG_SQA_URL
  global PG_SQA_URL1

  print("Initializing SqlAlchemy PostgreSql URL connection...")
  if os.path.exists("./.env"):
    load_dotenv()
    pgdb_passwd = os.getenv("ENV_PGDB_PASSWORD")

    if not pgdb_passwd:
      raise ValueError("The PostGreSQL password found in env. Check .env file")
    else:
      print(f"Opening link to PostRegSQL database {use_dbname}...")

    if PG_SQA_URL == None: 
       print(f"Initializing URL PG_SQL_URL")
       PG_SQA_URL = URL.create(
                  drivername=PG_DRIVER,
                  username=PG_USER,
                  password=pgdb_passwd,
                  host=PG_HOST,
                  port=int(PG_PORT),
                  database=use_dbname
      )
    else: 
      print(f"Initializing URL PG_SQL_URL1")
      PG_SQA_URL1 = URL.create(
                        drivername=PG_DRIVER,
                        username=PG_USER,
                        password=pgdb_passwd,
                        host=PG_HOST,
                        port=int(PG_PORT),
                        database=use_dbname
            )

    print(f"Opened link to PostRegSQL database {use_dbname}.")
    print("Initialized SqlAlchemy URL connection.\n")
  else:    
      raise ValueError("Missing .env for SqlAlchemy connection credentials")

#===========================================================================