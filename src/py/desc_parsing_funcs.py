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


#-----------------------------------------------------------------------------
# Define a quick grammer for parsing addresses...
#-----------------------------------------------------------------------------
import pyparsing as pp

adg_st_wd  = pp.Word(pp.alphanums + "-'#/(")
adg_st_nm  = pp.Combine(pp.OneOrMore(adg_st_wd),join_string=" ",adjacent=False)
adg_st_no  = pp.Word(pp.nums + pp.alphas,min=1)
adg_street = pp.Combine(adg_st_no + pp.OneOrMore(pp.White(" ") + adg_st_nm))("street")

adg_us_state = pp.one_of(\
  "AL AK AZ AR CA CO CT DE DC FL GA \
   HI ID IL IN IA KS KY LA ME MD \
   MA MI MN MS MO MT NE NV NH NJ \
   NM NY NC ND OH OK OR PA RI SC \
   SD TN TX UT VT VA WA WV WI WY",
   caseless=True)("state")

adg_city = pp.Word(pp.alphas + " -")("city")
adg_zip  = pp.Word(pp.nums,exact=5).addParseAction(lambda t: int(t[0]))("zipcode")
adg_ctry = pp.Word(pp.alphas)("country")
adg      = adg_street   + pp.Literal(",").suppress() + \
           adg_city     + pp.Literal(",").suppress() + \
           adg_us_state + adg_zip       + \
           pp.Optional(pp.Literal(",").suppress() + adg_ctry)
address_tests = [
  "McCarthy Ranch Marketplace, 153 Ranch Dr, Milpitas, CA 95035, USA",
  "174 W Calaveras Blvd (at, Butler St, Milpitas, CA 95035, USA",
  "290 the Crossroads, Carmel-By-The-Sea, CA 93923, USA",
  "2215 S Melrose Dr #106/107, Vista, CA 92081, USA"
  "790 Montague Expy STE 209, San Jose, CA 95131, USA",
]  

#-----------------------------------------------------------------------------
# Define a quick grammer for parsing CheckCard Transactions lineitem
#-----------------------------------------------------------------------------

ckg_st_wd  = pp.Word(pp.alphanums + "-'#*.@&|*")
ckg_st_nm  = pp.Combine(pp.OneOrMore(ckg_st_wd),join_string=" ",adjacent=False)

ckg_city_land = pp.Combine(pp.Word(pp.alphas + " 07") + pp.Literal(",").suppress())("city_irl")
ckg_city_inte = pp.Combine(pp.Word(pp.nums + "-x") + pp.Optional(pp.Literal(",").suppress()))("city_vrt")
ckg_city      = ckg_city_inte | ckg_city_land
ckg_chkcard   = pp.Literal('Checkcard').suppress()
ckg_bzip      = pp.Combine(pp.Literal('x') + pp.Word(pp.nums + "ax"))('bus_zipcode')
ckg_state_zip = adg_us_state + pp.ZeroOrMore(pp.White(" ")).suppress() + pp.Optional(ckg_bzip)
ckg_business  = pp.Word(pp.nums,min=1)("bus_id_no") + pp.White(" ").suppress() + ckg_st_nm("bus_textnm")
ckg           = ckg_chkcard  + pp.Literal(",").suppress() + \
                ckg_business + pp.OneOrMore(pp.Literal(",")).suppress() + \
                ckg_city     + \
                ckg_state_zip

chkcard_tests = [
  "Checkcard, 1109 Donut Basket, x-x3314, CA x6363x2160",
  "Checkcard, 1004 Barnes & Noble #1944, San Jose, CA x4632x6061",
  "Checkcard, 0209 Atl Travel@ease 2028, Atlanta, GA x3860x5082",
  "Checkcard, 0116 Burger King #5270, Q07, Milpitas, CA x1640x1088",
  "Checkcard, 1107 Kqed Public Media, x-x2150, CA x4163x1383 Recurring",
  "Checkcard, 0418 Ovations Food Services,, San Jose, CA x2961x5917",
  "Checkcard, 0710 Sei*soccer.com, x-x-1994 NC x1661x0660",
  "Checkcard, 1106 Orkin Llc 002, Atlanta, GA",
  "Checkcard, 0418 Ovations Food Services,, San Jose, CA x2961x5917",
  "Checkcard, 1107 Kqed Public Media, x-x2150, CA x4163x1383 Recurring",
  "Checkcard, 1106 Orkin Llc 002, Atlanta, GA",
  "Checkcard, 0914 Publicrecords.us, x-x8184, NM x4162x6325",
  "Checkcard, 1012 Hiller Aviation Museum, San Carlos, CA x3862x2225a",
  "Checkcard, 1011 Fsp*hiller Aviation Mus, San Carlos, CA x0062x6778",
  "Checkcard, 1106 Orkin Llc 002, Atlanta, GA",
  "Checkcard, 1109 Donut Basket, x-x3314, CA x6363x2160",
  "Checkcard, 1009 Safeway #1879, Milpitas, CA x6862x9192",
  "Checkcard, 1223 Go! Calendars,games,boo, San Jose, CA x0033x2255"
]



""" 
 --------------------------------------------------------------------------------
    Get the address of a business from a short description
    that starts with "Checkcard,"
 --------------------------------------------------------------------------------
"""
def parse_desc_w_checkcard(sdesc_chkcard : str = "Googleplex Mountain View"):
  """ Parse a short description that starts with "Checkcard," to 
      extract the business name, city, state, and zip code. 
      
    Args:
       sdesc_chkcard : A short description of the business, usually 
                       obtained from the short_description

    Returns:
        If Failure  : tuple (sdesc_chkcard,An empty dictionary}
        If Success  : tuple (parsed_business_name, A dictionary containing the following keys
                      {
                        "state"  : ...
                        "busnum" : ...
                        "bustxt" : ...
                        "buszip" : ...
            city_irl or city_vrt : ...
                      }
            city_irl is used if city is real city name like San Jose
            city_vrt is used if city name is form x123x456
    Raises:
        Nothing

  """
  if not sdesc_chkcard.startswith("Checkcard,"):
    return sdesc_chkcard,{} 

  try:
    bquery_parsed = ckg.parse_string(sdesc_chkcard)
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


# ---------------------------------------------------------------------------
# A small grammer for parsing a short description that has a state at the end 
# ----------------------------------------------------------------------------

swsg_tests = [
"Kindle+*qb35i6dh3 x-x-3080 WA",
"Ting* TX#x9965 Ting.com MS",
"Southwes x-x-9792 TX",
"SWA*PREMSEATx-x-9792 TX",
"Csj Dot Ips Meter, San Jose, CA",
"Starbucks Store X3597 San Jose CA",
"Tropsunprod.com, x-x7029, DE",
"Kindle+*hd7fk9r73 x-x-3080 WA",
"Kindle Unltd*p52o33l23 x-x-3080 WA",
"Google *smartyme Micro x-x-3987 CA",
"Kindle Unltd*my8vc9at3 x-x-3080 WA",
"A.NordVPN, x-x8607, NY",
"Dd *doordash Fiveguysb, Doordash.com CA",
"Ga-online Books, x-x9835, NV",
"Fastrak Csc, x-x-8655 CA",
"Tropsunprod.com, x-x7029, NJ",
"CLR*StretchLabx9757 x-x5848, CA",
"Walmart.com, x-x-6278 AR",
"Walmart.com x, x-x-6546 AR",
"Amazon Prime*g683t8893, x-x-3080 WA",
"Amznfreetime*rh2wz3ku0, x-x-3080 WA",
"Amzn Mktp Us*rz5qw4i51, Seattle, WA",
"Kindle Svcs*rn4wa4lr2, x-x-3080 WA",
"Kp Ncal Online Check-in, x-x-4000 CA",
"Kindle Unltd*rw2s79u72, x-x-3080 WA",
"Prime Video *ri04h5y81, x-x-3080 WA",
"Amznfreetime*ri46v6rd2, x-x-3080 WA",
"Kindle Svcs*ri8241of1, x-x-3080 WA",
"Prime Video *ri4in5ck0, x-x-3080 WA",
"Prime Video *rb0w62gy0, x-x-3080 WA",
"Kindle Unltd*r01ot6wy0, x-x-3080 WA",
"Kindle Svcs*r81ua9562, x-x-3080 WA",
"Kindle Svcs*r81wz9091, x-x-3080 WA",
"Kindle Svcs*r80dd2502, x-x-3080 WA",
"Kindle Svcs*r00wp0jg0, x-x-3080 WA",
"Amznfreetime*rx5331ee2, x-x-3080 WA",
"Prime Video *zi26k2733, x-x-3080 WA",
"Amznfreetime*tt8db7pq3, x-x-3080 WA",
"Prime Video *cd9ea44n3, x-x-3080 WA",
"Kindle Svcs*ok7v07cc3, x-x-3080 WA",
"Kindle Svcs*xd3ug25z3, x-x-3080 WA",
"Kindle Svcs*tlx0339m3, x-x-3080 WA",
"Prime Video *h834x8f83, x-x-3080 WA",
"Amznfreetime*ic60v9g03, x-x-3080 WA",
"Prime Video *td2x18n61, x-x-3080 WA",
"Romanos 1346, olo.com, CA",
"Grand Canyon Activities, x3830, AZ",
"Gr Cnyn Activities Dep, x2757, CO",
"Ncal Kaiser Online Pay, x-x-2123 CA",
"Prime Video*9m3744y43, x-x-3080 WA",
"Prime Video*c81n21tg3, x-x-3080 WA",
"Wu *, x-x-6000 Co",
"Service Fee, x-x-7949 TN",
"Santa Clara Ttc, x-x-7900 CA",
"Ting* INV#x3588, Ting.com, MS",
"Ting* INV#x3848, Ting.com, MS",
"Bluechew.com, x-x8311, IL",
"Ting* INV#x8503, Ting.com, MS",
"Custom Medical, x-x8311, IL",
"Ting* INV#x3253, Ting.com, MS",
"Generics4you.com, x-x2407, MA",
"Custom Rx x-x-x, x-x-7412 IL",
"Ting* INV#x7998, Ting.com, MS",
"Tropsunprod.com, x-x-7029 CA",
"Ting* INV#x3022, Ting.com, MS",
"Ting* INV#x8940, Ting.com, MS",
"Rx Medical x-x-x, x-x-1222 IL",
"Ting* INV#x5037, Ting.com, MS",
"Southwes, x-x-9792 TX",
"Custom Medical, x-x2583, IL"         
"Kindle+*qb35i6dh3 x-x-3080 WA",
"Southes x-x-9792 TX",
"Kindle+*hd7fk9r73 x-x-3080 WA",
"CLR*StretchLabx9757 x-x5848, CA"
]

swsg_tests_pass = [
"Kindle+*qb35i6dh3 x-x-3080 WA",
"Southwes x-x-9792 TX",
"Tropsunprod.com, x-x7029, DE",
"Kindle+*hd7fk9r73 x-x-3080 WA",
"A.NordVPN, x-x8607, NY",
"Ga-online Books, x-x9835, NV",
"Fastrak Csc, x-x-8655 CA",
"Tropsunprod.com, x-x7029, NJ",
"CLR*StretchLabx9757 x-x5848, CA",
"Walmart.com, x-x-6278 AR",
"Walmart.com x, x-x-6546 AR",
"Amazon Prime*g683t8893, x-x-3080 WA",
"Amznfreetime*rh2wz3ku0, x-x-3080 WA",
"Kindle Svcs*rn4wa4lr2, x-x-3080 WA",
"Kp Ncal Online Check-in, x-x-4000 CA",
"Kindle Unltd*rw2s79u72, x-x-3080 WA",
"Prime Video *ri04h5y81, x-x-3080 WA",
"Amznfreetime*ri46v6rd2, x-x-3080 WA",
"Kindle Svcs*ri8241of1, x-x-3080 WA",
"Prime Video *ri4in5ck0, x-x-3080 WA",
"Prime Video *rb0w62gy0, x-x-3080 WA",
"Kindle Unltd*r01ot6wy0, x-x-3080 WA",
"Kindle Svcs*r81ua9562, x-x-3080 WA",
"Kindle Svcs*r81wz9091, x-x-3080 WA",
"Kindle Svcs*r80dd2502, x-x-3080 WA",
"Kindle Svcs*r00wp0jg0, x-x-3080 WA",
"Amznfreetime*rx5331ee2, x-x-3080 WA",
"Prime Video *zi26k2733, x-x-3080 WA",
"Amznfreetime*tt8db7pq3, x-x-3080 WA",
"Prime Video *cd9ea44n3, x-x-3080 WA",
"Kindle Svcs*ok7v07cc3, x-x-3080 WA",
"Kindle Svcs*xd3ug25z3, x-x-3080 WA",
"Kindle Svcs*tlx0339m3, x-x-3080 WA",
"Prime Video *h834x8f83, x-x-3080 WA",
"Amznfreetime*ic60v9g03, x-x-3080 WA",
"Prime Video *td2x18n61, x-x-3080 WA",
"Grand Canyon Activities, x3830, AZ",
"Gr Cnyn Activities Dep, x2757, CO",
"Ncal Kaiser Online Pay, x-x-2123 CA",
"Prime Video*9m3744y43, x-x-3080 WA",
"Prime Video*c81n21tg3, x-x-3080 WA",
"Service Fee, x-x-7949 TN",
"Santa Clara Ttc, x-x-7900 CA",
"Bluechew.com, x-x8311, IL",
"Custom Medical, x-x8311, IL",
"Generics4you.com, x-x2407, MA",
"Custom Rx x-x-x, x-x-7412 IL",
"Tropsunprod.com, x-x-7029 CA",
"Rx Medical x-x-x, x-x-1222 IL",
"Southwes, x-x-9792 TX",
"Custom Medical, x-x2583, IL",
"Kindle+*qb35i6dh3 x-x-3080 WA",
"Southes x-x-9792 TX",
"Kindle+*hd7fk9r73 x-x-3080 WA",
"CLR*StretchLabx9757 x-x5848, CA",
"Wu *, x-x-6000 Co",
"Csj Dot Ips Meter, San Jose, CA",
"Amzn Mktp Us*rz5qw4i51, Seattle, WA",
"Dd *doordash Fiveguysb, Doordash.com CA",
"Romanos 1346, olo.com, CA",
"Ting* INV#x3588, Ting.com, MS",
"Ting* INV#x3848, Ting.com, MS",
"Ting* INV#x8503, Ting.com, MS",
"Ting* INV#x3253, Ting.com, MS",
"Ting* INV#x7998, Ting.com, MS",
"Ting* INV#x3022, Ting.com, MS",
"Ting* INV#x8940, Ting.com, MS",
"Ting* INV#x5037, Ting.com, MS",
"Ting* TX#x9965 Ting.com MS",
"SWA*PREMSEAT x-x-9792 TX",
"Starbucks Store X3597 San Jose CA",
"Kindle Unltd*p52o33l23 x-x-3080 WA",
"Google *smartyme Micro x-x-3987 CA",
"Kindle Unltd*my8vc9at3 x-x-3080 WA"
]

swsg_tests_fail = [
"Ting* TX#x9965 Ting.com MS",
"SWA*PREMSEAT x-x-9792 TX",
"Starbucks Store X3597 San Jose CA",
"Kindle Unltd*p52o33l23 x-x-3080 WA",
"Google *smartyme Micro x-x-3987 CA",
"Kindle Unltd*my8vc9at3 x-x-3080 WA"
]


sws_wd       = pp.Word(pp.alphanums + "-'#*.@&|*+")
sws_id       = pp.Combine(pp.OneOrMore(sws_wd),join_string=" ",adjacent=False)

sws_city_lnd  = pp.Combine(pp.Word(pp.alphas + " 07") + pp.Literal(",").suppress())("city_irl")
sws_city_vrt  = pp.Combine(pp.Word(pp.nums + "-x") + pp.Optional(pp.Literal(",").suppress()))("city_vrt")
sws_city_land = pp.Combine(pp.Word(pp.alphas + ".") + pp.Literal(",").suppress())("city_irl")
sws_city_obs  = pp.Word(pp.nums + "-x")

sws_city_irl = pp.Word(pp.alphas + ".")
sws_city_bth = pp.Combine(pp.OneOrMore(sws_city_obs | sws_city_irl),join_string=" ",adjacent=False)

swsg_type_1  = sws_id("bus_id")   + pp.Literal(",").suppress() + \
              (sws_city_vrt | sws_city_lnd)("city") + \
               adg_us_state 

swsg_type_2  = sws_id("bus_id")          + pp.Optional(pp.Literal(",").suppress()) + \
               sws_city_irl("city_irl")  + pp.Optional(pp.Literal(",").suppress()) + \
               adg_us_state 

swsg_type_3  = sws_wd("bus_id")      + pp.Optional(pp.Literal(",").suppress()) + \
               sws_city_obs("city_vrt")  + pp.Optional(pp.Literal(",").suppress()) + \
               adg_us_state 

swsg_type_4  = sws_wd("bus_id")      + pp.Optional(pp.Literal(",").suppress()) + \
               sws_city_irl("city_irl")  + pp.Optional(pp.Literal(",").suppress()) + \
               adg_us_state 

swsg        = swsg_type_1 | \
              swsg_type_2 | \
              swsg_type_3 | \
              swsg_type_4

swsg_rvsd   = adg_us_state            + \
             (sws_city_obs("city_vrt") | sws_city_irl("city_irl"))("city") + \
              sws_id("bus_id")


""" 
 --------------------------------------------------------------------------------
    Get the address of a business from a short description
    in the form <business name>, <city>, <state>
    e.g.  
         Amazon Prime*g683t8893, x-x-3080, WA
         Gr Cnyn Activities Dep, x2757, CO
 --------------------------------------------------------------------------------
"""
def is_desc_w_state(sdesc_raw : str = "Gr Cnyn Activities Dep, x2757, CO"):
  sdesc_raw_rvsd = " ".join(sdesc_raw.split()[::-1])
  sdesc_toks = sdesc_raw_rvsd.split()
  #print(f"Rvsd : {sdesc_toks}")
  if(0 == len(sdesc_toks)):
    return False
  return True if(adg_us_state.matches(sdesc_toks[0])) else False


def parse_desc_w_state(sdesc_w_state : str = "Gr Cnyn Activities Dep, x2757, CO"):
  """ 
      Parse a short description in the form <business_name>, <city>, <state> 
  """
  try:
    sdesc_parsed = swsg.parse_string(sdesc_w_state).as_dict()
    #print(f"Parsed\t{sdesc_w_state}\t{sdesc_parsed}")
    bustxt_val = sdesc_parsed.get("bus_id","") 
    return bustxt_val,{
                       "state"   : sdesc_parsed.get("state",""),
                       "bustxt"  : bustxt_val,
                       "city"    : sdesc_parsed.get("city","")
                       }
  except Exception as err:
    pass

  try:
    sdesc_fwd = sdesc_w_state
    if("San Jose" in sdesc_fwd):
      sdesc_fwd = sdesc_fwd.replace("San Jose","SanJose")

    sdesc_rvs = " ".join(sdesc_fwd.split()[::-1])
    sdesc_parsed = swsg_rvsd.parse_string(sdesc_rvs).as_dict()

    if("city_r1" in sdesc_parsed) and ("SanJose" == sdesc_parsed["city_r1"]):
      sdesc_parsed["city"] = "San Jose"

    #if "city_irl" in bquery_dict:
    #  bquery_txt+=f", {bquery_dict.get(city_key,"")}"
    #  bquery_txt+=f", {bquery_dict.get("state","")}"

    city_key   = "city_vrt" if "city_vrt" in sdesc_parsed else "city_irl"
    bustxt_val = sdesc_parsed.get("bus_id","") 
    return bustxt_val,{
                       "state"   : sdesc_parsed.get("state",""),
                       "bustxt"  : bustxt_val,
                       "city"    : sdesc_parsed.get("city",""),
                        city_key : sdesc_parsed.get(city_key,"")
                       }
  except Exception as err:
     return sdesc_w_state,{}

"""
 --------------------------------------------------------------------------------
    A default parse function that does nothing and returns the original short description
 --------------------------------------------------------------------------------
"""
def parse_default(sdesc_raw : str = "Gr Cnyn Activities Dep, x2757, CO"):
  return sdesc_raw,{} 

use_parse_func_tests = [
  "Checkcard, 1011 Fsp*hiller Aviation Mus, San Carlos, CA x0062x6778",
  "Kindle Unltd*my8vc9at3 x-x-3080 WA"
]

""" 
 --------------------------------------------------------------------------------
    Determine which parse function to use based on the short description
 --------------------------------------------------------------------------------
"""
def use_parse_func(sdesc_raw : str = "Gr Cnyn Activities Dep, x2757, CO"):

  if sdesc_raw.startswith("Checkcard,"): return parse_desc_w_checkcard 
  elif is_desc_w_state(sdesc_raw): return parse_desc_w_state
  else: return parse_default

"""
  -------------------------------------------------------------------------
   Main function  
  -------------------------------------------------------------------------
"""

if __name__ == "__main__":

  tests_to_run = use_parse_func_tests

  num_tests = len(tests_to_run)
  print(f"Number of tests {num_tests}\n")
  matched_count = 0
  for tdx,stest in enumerate(tests_to_run):
     parse_func = use_parse_func(stest)
     print(f"\nUsing parse function {parse_func.__name__}")
     parsed_desc,parsed_dict = use_parse_func(stest)(stest)
     print(f"parsed_desc : {parsed_desc}")
     print(f"parsed_dict : {parsed_dict}\n")
     
