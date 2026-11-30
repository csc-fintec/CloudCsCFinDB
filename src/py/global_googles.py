"""
=========================================================
      The global functions of Google
=========================================================
"""
import sys
import os.path

from dotenv import load_dotenv

import asyncio
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import googlemaps
from googlemaps import places

import desc_parsing_funcs as parse_funcs
#
#define a quick grammer for parsing addresses...
"""
import pyparsing as pp
adg_st_wd  = pp.Word(pp.alphanums + "-'#")
adg_st_nm  = pp.Combine(pp.OneOrMore(adg_st_wd),join_string=" ",adjacent=False)
adg_st_no  = pp.Word(pp.nums + pp.alphas,min=1)
adg_street = pp.Combine(adg_st_no + pp.OneOrMore(pp.White(" ") + adg_st_nm))("street")

adg_us_state = pp.oneOf(\
  "AL AK AZ AR CA CO CT DE FL GA \
   HI ID IL IN IA KS KY LA ME MD \
   MA MI MN MS MO MT NE NV NH NJ \
   NM NY NC ND OH OK OR PA RI SC \
   SD TN TX UT VT VA WA WV WI WY"
)("state")

adg_city = pp.Word(pp.alphas + " ")("city")
adg_zip  = pp.Word(pp.nums,exact=5).addParseAction(lambda t: int(t[0]))("zipcode")
adg_ctry = pp.Word(pp.alphas)("country")
adg      = adg_street   + pp.Literal(",").suppress() + \
           adg_city     + pp.Literal(",").suppress() + \
           adg_us_state + adg_zip       + \
           pp.Optional(pp.Literal(",").suppress() + adg_ctry)
"""

# If modifying these scopes, delete the file token.json.
GOOG_SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]

GOOG_CREDENTIALS    = None
GOOG_SPREADSHEETS   = None
GOOG_SHEETS_SERVICE = None

GOOG_MAPS_API       = None
GOOG_MAPS_URL       = "https://places.googleapis.com/v1/places:searchText"
GOOG_MAPS_HDR       = {
    "Content-Type": "application/json",
    "X-Goog-Api-Key": "",
    # Specify only the fields you need to control billing costs
    "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress"
}

"""
------------------------------------------------------------------------------
  Initialize the google credentials and objects for the tiller data reader.
------------------------------------------------------------------------------
"""
def goog_init():
  # The file token.json stores the user's access and refresh tokens, and is
  # created automatically when the authorization flow completes for the first
  # time.
  global GOOG_CREDENTIALS
  global GOOG_SPREADSHEETS
  global GOOG_SHEETS_SERVICE

  global GOOG_MAPS_API
  global GOOG_MAPS_HDR

  print("Initializing googlemaps..")
  if os.path.exists("./.env"):
    load_dotenv()
    gmaps_api_key = os.getenv("ENV_GOOG_MAPS_API_KEY")
    if not gmaps_api_key:
      raise ValueError("API KEY GOOG_MAPS_API_KEY not found. Check .env file")
    else:
      GOOG_MAPS_API = googlemaps.Client(key=gmaps_api_key)
      GOOG_MAPS_HDR["X-Goog-Api-Key"] = gmaps_api_key
      print("Initialized google maps api.")
  else:    
      raise ValueError("Missing .env for google maps api file");


  print("Initializing google credentials for tiller data reader...")

  if os.path.exists("./token.json"):
    GOOG_CREDENTIALS = Credentials.from_authorized_user_file("token.json", GOOG_SCOPES)

  # If there are no (valid) credentials available, let the user log in.
  if not GOOG_CREDENTIALS or not GOOG_CREDENTIALS.valid:
    if GOOG_CREDENTIALS and GOOG_CREDENTIALS.expired and GOOG_CREDENTIALS.refresh_token:
      GOOG_CREDENTIALS.refresh(Request())
    else:
      print('No valid credentials available. Please run the function init_credentials script to authorize access.') 
      flow = InstalledAppFlow.from_client_secrets_file(
          "credentials.json", GOOG_SCOPES
      )
      GOOG_CREDENTIALS = flow.run_local_server(port=0)
    # Save the credentials for the next run
    with open("token.json", "w") as token:
      token.write(GOOG_CREDENTIALS.to_json())

  # Build the service object for the Google Sheets API
  GOOG_SHEETS_SERVICE = build("sheets", "v4", credentials=GOOG_CREDENTIALS)

  # Call the Sheets API
  GOOG_SPREADSHEETS = GOOG_SHEETS_SERVICE.spreadsheets()

  print("Initialized google credentials for tiller data reader.")


""" Get the address of a business from a short description
    that starts with "Checkcard,....
"""
def parse_checkcard(sdesc_chkcard : str = "Googleplex Mountain View"):

  if not sdesc_chkcard.startswith("Checkcard,"):
    return sdesc_chkcard,{} 

  try:
    bquery_parsed = parse_funcs.ckg.parse_string(sdesc_chkcard)
    bquery_dict   = bquery_parsed.as_dict()
    city_key      = "city_vrt" if "city_irl" not in bquery_dict else "city_irl"

    bquery_txt = bquery_dict.get("bus_textnm","")
    #print(f"!!! bquery_txt {bquery_txt} !!!")
    if "city_irl" in bquery_dict:
      bquery_txt+=f", {bquery_dict.get(city_key,"")}"
      bquery_txt+=f", {bquery_dict.get("state","")}"

    return bquery_txt,{
                       "state"   : bquery_dict.get("state",""),
                       "busnum"  : bquery_dict.get("bus_id_no",""),
                       "bustxt"  : bquery_dict.get("bus_textnm",""),
                       "buszip"  : bquery_dict.get("bus_zipcode",""),
                        city_key : bquery_dict.get(city_key,"")
                       }
  except Exception as e:
    print(f"Could not parse checkcard shrt_desc. Use as is.")

  #Use the original 
  return sdesc_chkcard,{} 

"""
 --------------------------------------------------------------------------------
   Get the address of a business from a short description using Google Maps API
 --------------------------------------------------------------------------------
"""
def goog_get_business_address(bus_desc : str = "Googleplex Mountain View"):
  """ Get the address of a business from a short description 
      using Google Maps API

    Args:
       bus_desc     : A short description of the business, usually 
                      obtained from the short_description

    Returns:
        If failure  : An empty dictionary
        If Success  : A dictionary containing the following keys
                      {
                        "busname" : ...
                        "street"  : ...
                        "city"    : ...
                        "state"   : ...
                        "zipcode" : ...
                        "country" : ...
                        "phoneno" : ""
                      }
    Raises:
        Nothing
  """
  print(f"\nGetting business address of {bus_desc}")
   
  #If its the check card description use the parsed busname, 
  # else use the given description
  parsed_busnm,parsed_dict = parse_checkcard(bus_desc) \
                             if bus_desc.startswith("Checkcard,") \
                             else (bus_desc,{})

  print(f"parsed_busnm\t{parsed_busnm}")
  print(f"parsed_dict\t{parsed_dict}")
    
  has_irl_city = True if "city_irl" in parsed_dict  else False
  bus_name_req = {"textQuery": parsed_busnm}
  
   #Make the query from Google Maps here.
  #bus_name_req["textQuery"] = bquery_txt
  bus_query_res = requests.post(GOOG_MAPS_URL, json=bus_name_req, headers=GOOG_MAPS_HDR)
  print(f"Got response code {bus_query_res.status_code}")
  
  if(200 == bus_query_res.status_code):
      bus_query_data = bus_query_res.json()
      bus_places = bus_query_data.get("places",[])
      #print(f"Found {len(bus_places)} addresses for bus_name {bus_query}")
      print(f"Found {len(bus_places)} addresses for bus_name  {bus_name_req["textQuery"]} ")
       
      if(0 == len(bus_places)): return {}

      #elif(1 == len(bus_places) or (not has_irl_city)):
      else:
       for bdx,bus_place in enumerate(bus_places):
        bus_data  = bus_place.get("displayName")
        bus_name  = bus_data.get("text")
        bus_addr  = bus_place.get("formattedAddress")
        print(f"{bdx}\t{bus_addr}")        

       #But just use the first one....
       bus_place = bus_places[0]
       bus_data  = bus_place.get("displayName")
       bus_name  = bus_data.get("text","")
       bus_addr  = bus_place.get("formattedAddress","")
       print(f"Name : {bus_name}")
       print(f"Addr : {bus_addr}")
       try:
        adg_parsed  = parse_funcs.adg.parse_string(bus_addr)
        #print(adg_parsed.dump())
        return {
          "busname" : bus_name,
          "street"  : adg_parsed.street,
          "city"    : adg_parsed.city,
          "state"   : adg_parsed.state,
          "zipcode" : adg_parsed.zipcode,
          "country" : adg_parsed.country,
          "phoneno" : ""
       }
       except Exception as e:
          print(f"{e}")
          return {} 

      #else(1 < len(bus_places)):
      """_summary_
      else:

      """
        #if(1):sys.exit(1)
  
  else:
      #print(f"NOT something for bus_name {bus_name_res.text}")
      print(f"Found NO addresses for bus_query {bus_desc}")
      return {}
