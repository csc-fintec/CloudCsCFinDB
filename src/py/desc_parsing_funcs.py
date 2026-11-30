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

adg_us_state = pp.oneOf(\
  "AL AK AZ AR CA CO CT DE FL GA \
   HI ID IL IN IA KS KY LA ME MD \
   MA MI MN MS MO MT NE NV NH NJ \
   NM NY NC ND OH OK OR PA RI SC \
   SD TN TX UT VT VA WA WV WI WY"
)("state")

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

ckg_st_wd  = pp.Word(pp.alphanums + "-'#*.@&|")
ckg_st_nm  = pp.Combine(pp.OneOrMore(ckg_st_wd),join_string=" ",adjacent=False)

ckg_city_land = pp.Combine(pp.Word(pp.alphas + " 07") + pp.Literal(",").suppress())("city_irl")
ckg_city_inte = pp.Combine(pp.Word(pp.nums + "-x") + pp.Optional(pp.Literal(",").suppress()))("city_vrt")
#ckg_city     = (ckg_city_land | ckg_city_inte)("city")
#ckg_city     = ckg_city_inte("city")
#ckg_city      = (ckg_city_inte | ckg_city_land)("city")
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
  -------------------------------------------------------------------------
   Main function  
  -------------------------------------------------------------------------
"""
if __name__ == "__main__":
  print(f"Parsing --|{chkcard_tests[0]}|--\n")
  ckg_parsed = ckg.parse_string(chkcard_tests[0])
  print(ckg_parsed.dump())
  #print(f"Parsing --|{address_tests[0]}|--\n")
  #adg_parsed = adg.parse_string(address_tests[0])
  #print(adg_parsed.dump())