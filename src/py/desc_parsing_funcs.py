"""
=========================================================
  Parsing functions and grammers 
=========================================================
"""
import sys
import os.path

from dotenv import load_dotenv

import asyncio
import requests


import pyparsing as pp
import parsing_tests as ptests
#import coid_tests as ctests

#-----------------------------------------------------------------------------
# Define a quick grammer for parsing addresses...
#-----------------------------------------------------------------------------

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
adg_zip  = pp.Word(pp.nums,exact=5).add_parse_action(lambda t: int(t[0]))("zipcode")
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
ckg_chkcard   = pp.Keyword('Checkcard').suppress()
ckg_bzip      = pp.Combine(pp.Literal('x') + pp.Word(pp.nums + "ax"))('bus_zipcode')
ckg_state_zip = adg_us_state + pp.ZeroOrMore(pp.White(" ")).suppress() + pp.Optional(ckg_bzip)
ckg_business  = pp.Word(pp.nums,min=1)("bus_id_no") + pp.White(" ").suppress() + ckg_st_nm("bus_textnm")
ckg           = ckg_chkcard  + pp.Literal(",").suppress() + \
                ckg_business + pp.OneOrMore(pp.Literal(",").suppress()) + \
                ckg_city     + \
                ckg_state_zip


""" 
 --------------------------------------------------------------------------------
    Get the address of a business from a short description
    that starts with "Checkcard,"
 --------------------------------------------------------------------------------
"""
def parse_desc_w_checkcard(sdesc_chkcard : str = "Checkcard, 1004 Barnes & Noble #1944, San Jose, CA x4632x6061"):
  """ Parse a short description that starts with "Checkcard," to 
      extract the business name, city, state, and zip code. 
      
    Args:
       sdesc_chkcard : A short description of the business, usually 
                       obtained from the short_description

    Returns:
        If Failure  : tuple (sdesc_chkcard,An empty dictionary}
        If Success  : tuple ("Barnes & Noble", A dictionary containing the following keys
                      {
                        "state"    : "CA",
                        "busnum"   : "1004",
                        "bustxt"   : "Barnes & Noble",
                        "buszip"   : "x4632x6061",
            city_vrt or "city_irl" : "San Jose"
                      }
            city_irl is used if city is real city name like San Jose
            city_vrt is used if city name is form x123x456
    Raises:
        Nothing

  """
  if not sdesc_chkcard.startswith("Checkcard,"): return sdesc_chkcard,{} 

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
    pass
    #print(f"Could not parse checkcard:\n{sdesc_chkcard}\nUse as is.")
    
  #Possibly because of wrong number of commas.Try splitting the string up...
  fscomma  = sdesc_chkcard.find(",") #Last comma
  #print(f"fscomma {fscomma}")
  if(fscomma < 0): return sdesc_chkcard,{} 
  lscomma  = sdesc_chkcard.rfind(",") #Last comma
  #print(f"lscomma {lscomma}")
  if(lscomma < 0): return sdesc_chkcard,{} 
  slcomma  = sdesc_chkcard.rfind(",",0,lscomma) #Second to last
  #print(f"slcomma {slcomma}")
  if(slcomma < 0): return sdesc_chkcard,{} 
  
  beg_desc = sdesc_chkcard[0:fscomma].strip()
  mid_desc = sdesc_chkcard[(fscomma + 1):slcomma].strip()
  end_desc = sdesc_chkcard[(slcomma + 1):].strip()

  #print(f"beg_desc {beg_desc}")
  #print(f"mid_desc {mid_desc}")
  #print(f"end_desc {end_desc}")

  try:
    parsed_cty_sta =  (ckg_city + ckg_state_zip).parse_string(end_desc).as_dict()
    #parsed_busidnm =  ckg_business.parse_string(mid_desc).as_dict()

    bus_wd  = pp.Word(pp.alphanums + " -'#*.@&|!*,")
    bus_nm  = pp.Combine(pp.OneOrMore(bus_wd),join_string=" ",adjacent=False)
    parsed_busidnm =  (pp.Word(pp.nums,min=1)("bus_id_no") + bus_nm("bus_textnm")).parse_string(mid_desc).as_dict()

    #print(f"parsed_busidnm {parsed_busidnm}")
    #print(f"parsed_cty_sta {parsed_cty_sta}")
    city_key   = "city_vrt" if "city_irl" not in parsed_cty_sta else "city_irl"
    bquery_txt = parsed_busidnm.get("bus_textnm","").strip()
    #print(f"bquery_txt {bquery_txt}")
    if "city_irl" in parsed_cty_sta:
      bquery_txt+=f", {parsed_cty_sta.get(city_key,"")}"
      bquery_txt+=f", {parsed_cty_sta.get("state","")}"

    return bquery_txt,{
                       "state"   : parsed_cty_sta.get("state",""),
                       "busnum"  : parsed_busidnm.get("bus_id_no",""),
                       "bustxt"  : parsed_busidnm.get("bus_textnm",""),
                       "buszip"  : parsed_cty_sta.get("bus_zipcode",""),
                        city_key : parsed_cty_sta.get(city_key,"")
                       }

  except Exception as e:
    print(f"Error : {e}")
    print(f"Could not parse checkcard:\n{sdesc_chkcard}\nUse as is.")

  #Use the original 
  return sdesc_chkcard,{} 


# ---------------------------------------------------------------------------
# A small grammer for parsing a short description that has a state at the end 
# ----------------------------------------------------------------------------
sws_wd  = pp.Word(pp.alphanums + "-'#*.@&|*+")
sws_id  = pp.Combine(pp.OneOrMore(sws_wd),join_string=" ",adjacent=False)
adg_zip = pp.Word(pp.nums,exact=5).add_parse_action(lambda t: int(t[0]))("zipcode")

#sws_city_land = pp.Combine(pp.Word(pp.alphas + ".") + pp.Literal(",").suppress())("city_irl")
#sws_city_bth = pp.Combine(pp.OneOrMore(sws_city_obs | sws_city_irl),join_string=" ",adjacent=False)

sws_city_lnd  = pp.Combine(pp.Word(pp.alphas + " 07") + pp.Literal(",").suppress())("tk_city")
sws_city_vrt  = pp.Combine(pp.Word(pp.nums + "-x") + pp.Optional(pp.Literal(",").suppress()))("tk_city")
sws_city_obs  = pp.Word(pp.nums + "-x")

sws_dot_com   = pp.Keyword(".com") | pp.Keyword(".gov") | pp.Keyword(".org")
sws_city_web  = pp.Word(pp.alphas) + pp.Keyword(".com")

sws_city_irl = pp.Word(pp.alphas + ".")

swsg_type_1  = sws_id("tk_busnm")   + pp.Literal(",").suppress() + \
              (sws_city_vrt | sws_city_lnd) + \
               adg_us_state 

swsg_type_2  = sws_id("tk_busnm")          + pp.Optional(pp.Literal(",").suppress()) + \
               sws_city_irl("tk_city")  + pp.Optional(pp.Literal(",").suppress()) + \
               adg_us_state 

swsg_type_3  = sws_wd("tk_busnm")     + pp.Optional(pp.Literal(",").suppress()) + \
               sws_city_obs("tk_city")  + pp.Optional(pp.Literal(",").suppress()) + \
               adg_us_state 

swsg_type_4  = sws_wd("tk_busnm")      + pp.Optional(pp.Literal(",").suppress()) + \
               sws_city_irl("tk_city")  + pp.Optional(pp.Literal(",").suppress()) + \
               adg_us_state 

swsg        = swsg_type_1 | \
              swsg_type_2 | \
              swsg_type_3 | \
              swsg_type_4

swsg_rvsd   = adg_us_state            + \
             (sws_city_obs("tk_city") | sws_city_irl("tk_city")) + \
              sws_id("tk_busnm")



""" 
 --------------------------------------------------------------------------------
    Get the address of a business from a short description
    in the form <business name>, <city>, <state>
    e.g.  
         Amazon Prime*g683t8893, x-x-3080, WA
         Gr Cnyn Activities Dep, x2757, CO
 --------------------------------------------------------------------------------
"""

def parse_desc_w_state(sdesc_w_state : str = "Gr Cnyn Activities Dep, x2757, CO"):
  """ 
   Parse a short description in the form <business_name>, <city>, <state> 
      
    Args:
       sdesc_w_state : A short description of the business, usually 
                       obtained from the short_description

    Returns:
        If Failure  : tuple (sdesc_w_desc,An empty dictionary}
        If Success  : tuple (parsed_business_name, A dictionary containing the following keys
                      {
                        "state"    : "CO",
                        "bustxt"   : "Gr Cnyn Activities Dep",
            city_irl or "city_vrt" : "x2757"
                      }
            city_irl is used if city is real city name like "San Jose" or "Oakland"
            city_vrt is used if city name is form x123x456
            city_web is used if city name is "anything.com"
    Raises:
        Nothing
  """
  #A spanish city name of the form San Jose or San Carlos or Los Gatos etc
  tk_spn_los   = pp.Keyword("Los")
  tk_spn_san   = pp.Keyword("San")
  tk_spn_santa = pp.Keyword("Santa")
  tk_spn_idf   = pp.Word(pp.alphas)

  #A city with two names e.g. Sioux City
  tk_two_cty = pp.Keyword("City") | pp.Keyword("View")

  spn_city  = pp.Combine((tk_spn_los | tk_spn_san | tk_spn_santa)("tk_bef") + \
                              pp.White(" ")("tk_btw") + \
                              tk_spn_idf("tk_aft"))

  two_city  = pp.Combine(tk_spn_idf("tk_bef")    + \
                         pp.White(" ")("tk_btw") + \
                         (tk_two_cty)("tk_aft"))

  cmplx_city = spn_city | two_city

  web_city   = pp.Combine(pp.Word(pp.alphanums + "-") + "." + pp.one_of("com gov org ai"))

  #print(f"Found : {spn_city.search_string(sdesc_w_state)}")
  #result = "PASS" if (spn_city.matches(sdesc_w_state)) else "FAIL"
  #print(f"{matches} matches : {sdesc_w_state}")

  is_reversed = False
  has_transforms = True if 0 < len(cmplx_city.search_string(sdesc_w_state,1).as_list()) else False

  transformed = {}
  def gather_transformed(tks):
    transformed[f"{tks.tk_bef}{tks.tk_aft}"] = f"{tks.tk_bef}{tks.tk_btw}{tks.tk_aft}"
    return f"{tks.tk_bef}{tks.tk_aft}"
  cmplx_city.set_parse_action(gather_transformed)

  sdesc_to_parse = sdesc_w_state if not has_transforms else cmplx_city.transform_string(sdesc_w_state)

  #print(f"transformed    : {transformed}")
  #print(f"sdesc_to_parse : {sdesc_to_parse}")

  #Try parsing left to right
  try:
    sdesc_parsed = swsg.parse_string(sdesc_to_parse).as_dict()
    #Switch back the transformed 
    if (0 < len(transformed)) and \
       ("tk_city" in sdesc_parsed) and \
       (sdesc_parsed["tk_city"] in transformed): 
        sdesc_parsed["tk_city"] = transformed[sdesc_parsed["tk_city"]]  
    #print(f"sdesc_parsed : {sdesc_parsed}")
    bustxt_val   = sdesc_parsed.get("tk_busnm","") 
    parsed_city  = sdesc_parsed.get("tk_city","")
    #parsed_city  = sdesc_parsed("tk_city","")

    is_web_city = web_city.matches(parsed_city)
    is_vrt_city = sws_city_obs.matches(parsed_city)
    city_key    = "city_vrt" if is_vrt_city else \
                  "city_web" if is_web_city else "city_irl"
    #print(f"parsed_city  : {parsed_city} - is_vrt_city : {is_vrt_city}")
    return bustxt_val,{
                       "state"   : sdesc_parsed.get("state",""),
                       "bustxt"  : bustxt_val,
                        city_key : sdesc_parsed.get("tk_city","")
                       }
  except Exception as err:
    pass

  #Flip the order of the tokens to try reading right to left...
  try:
    sdesc_fwd = sdesc_to_parse
    sdesc_rvs = " ".join(sdesc_fwd.split()[::-1])
    sdesc_parsed = swsg_rvsd.parse_string(sdesc_rvs).as_dict()
    is_reversed = True
     
    #print(f"Parsed\t{sdesc_to_parse}\t{sdesc_parsed}")

    #Switch back the transformed 
    if (0 < len(transformed)) and \
       ("tk_city" in sdesc_parsed) and \
       (sdesc_parsed["tk_city"] in transformed): 
        sdesc_parsed["tk_city"] = transformed[sdesc_parsed["tk_city"]] 

    bustxt_val = sdesc_parsed.get("tk_busnm","") 
    if(is_reversed):
       bustxt_val = " ".join(bustxt_val.split()[::-1])

    parsed_city = sdesc_parsed.get("tk_city","")
    is_vrt_city = sws_city_obs.matches(parsed_city)
    is_web_city = web_city.matches(parsed_city)
    is_vrt_city = sws_city_obs.matches(parsed_city)
    city_key    = "city_vrt" if is_vrt_city else \
                  "city_web" if is_web_city else "city_irl"

    return bustxt_val,{
                       "state"   : sdesc_parsed.get("state",""),
                       "bustxt"  : bustxt_val,
                       city_key  : parsed_city
                      }
  except Exception as err:
     return sdesc_w_state,{}


"""
 --------------------------------------------------------------------------------
    A function to determine to use the parse_desc_w_state function based on the
    short description
 --------------------------------------------------------------------------------
"""
def is_desc_w_state(sdesc_raw : str = "Gr Cnyn Activities Dep, x2757, CO"):
  sdesc_raw_rvsd = " ".join(sdesc_raw.split()[::-1])
  sdesc_toks = sdesc_raw_rvsd.split()
  #print(f"Rvsd : {sdesc_toks}")
  if(0 == len(sdesc_toks)): return False
  return True if(adg_us_state.matches(sdesc_toks[0])) else False


pug_day   = pp.Word(pp.nums,exact=2)
pug_month = pp.Word(pp.nums,exact=2)
pug_date  = pp.Combine(pug_month + pp.Literal('/') + pug_day)("tk_date")
#pug_acnt  = pp.Combine(pp.Literal("#x") + pp.Word(pp.nums))('tk_acnt')
pug_acnt  = pp.Word(pp.nums + '#x')('tk_acnt')
pug_prch  = pp.Literal("Purchase")('tk_purchase')
pug       = pug_date + pug_acnt + pug_prch

pug_wrd  = pp.Word(pp.alphanums + "-'#*.@&|*+")
pug_txt  = pp.Combine(pp.OneOrMore(sws_wd),join_string=" ",adjacent=False)

pug       = pug_txt("tk_bus_1")            + pp.Literal(',').suppress() + \
            pug_date.suppress() + pug_acnt.suppress() + pug_prch.suppress() + pp.Literal(',').suppress() + \
            pug_txt("tk_bus_2")            + pp.Literal(',').suppress() + \
            pug_txt("tk_city")             + pp.Literal(',').suppress() + \
            adg_us_state("tk_state")


def parse_desc_purchase_w_state(sdesc_w_state : str = "El Puerto, 05/23 #x2508 Purchase, El Puerto, Fremont, CA"):
  """ 
   Parse a short description in the form <business_name>, <city>, <state> 
      
    Args:
       sdesc_w_state : A short description of the business, usually 
                       obtained from the short_description

    Returns:
        If Failure  : tuple (sdesc_w_desc,An empty dictionary}
        If Success  : tuple (parsed_business_name, A dictionary containing the following keys
                      {
                        "bustxt"   : "El Puerto"
                        "state"    : "CA"
                        "city_irl" : "Fremont"
                      }
            city_irl is used if city is real city name like "San Jose" or "Oakland"
    Raises:
        Nothing
  """

  try:
    sdesc_parsed = pug.parse_string(sdesc_w_state).as_dict()
    bustxt_val   = sdesc_parsed.get("tk_bus_1","")

    return bustxt_val,{
                       "state"    : sdesc_parsed.get("tk_state",""),
                       "bustxt"   : sdesc_parsed.get("tk_bus_1",""),
                       "city_irl" : sdesc_parsed.get("tk_city","")
                       }
  except Exception as err:
    print(err)
    return sdesc_w_state,{}

"""
 --------------------------------------------------------------------------------
    A function to determine to use the parse_desc_purchase_w_state function based on the
    short description
 --------------------------------------------------------------------------------
"""
def is_desc_purchase_w_state(sdesc_raw : str = "El Puerto, 05/23 #x2508 Purchase, El Puerto, Fremont, CA"):
  sdesc_raw_rvsd = " ".join(sdesc_raw.split()[::-1])
  sdesc_toks = sdesc_raw_rvsd.split()
  ends_w_state = True if(adg_us_state.matches(sdesc_toks[0])) else False
  matches = (pug_date + pug_acnt + pug_prch).search_string(sdesc_raw)
  has_matches = True if (0 < len(matches)) else False
  return True if (ends_w_state and has_matches) else False


  """ 
 --------------------------------------------------------------------------------
    Get the address of a business from a short description
    in the form <business name>, <city>, <state>
    e.g.  
         Amazon Prime*g683t8893, x-x-3080, WA
         Gr Cnyn Activities Dep, x2757, CO
 --------------------------------------------------------------------------------
"""
def parse_desc_w_des_id(
    sdesc_w_des_id : str = "Subscription, Des:abcde efgh, Id:c4dj7b, Indn:CSC, CO ID:x2694 Web")->tuple[str,dict]:
  """ 
   Parse a short description in the form 
              <text>, Des:<text>, Id:<text>, Indn:<text>,CO ID:<text> <text>
      
    Args:
       sdesc_w_des_id : A short description of the business, usually 
                          obtained from the short_description

    Returns:
        If Failure  : tuple (sdesc_w_des_id,An empty dictionary}
        If Success  : tuple ((ftxt | Des | Id), A dictionary containing the following keys
                      {
                        "ftxt"   : "Subscription"
                        "Des"    : "abcde efgh"
                        "Id"     : "c4dj7b" 
                        "Indn"   : "CSC"
                        "CoId"   : "x2694 Web" 
                        city_vrt : "x2694 Web"
                      })
    Raises:
        Nothing
  """
  
  idx_Des  = sdesc_w_des_id.lower().find("des:")
  idx_Id   = sdesc_w_des_id.lower().find("id:")
  idx_Indn = sdesc_w_des_id.lower().find("indn:")
  idx_CoId = sdesc_w_des_id.lower().find("co id:")

  #Should never happen...
  if((-1 == idx_Des)  or
     (-1 == idx_Id)   or
     (-1 == idx_Indn) or
     (-1 == idx_CoId)): return sdesc_w_des_id,{}
 
  tk_ftxt  = sdesc_w_des_id[0:idx_Des].replace(",","").strip()
  str_Des  = sdesc_w_des_id[idx_Des:idx_Id].replace(",","")
  str_Id   = sdesc_w_des_id[idx_Id:idx_Indn].replace(",","")
  str_Indn = sdesc_w_des_id[idx_Indn:idx_CoId].replace(",","")
  str_CoId = sdesc_w_des_id[idx_CoId:].replace(",","")

  p_wrd  = pp.Word(pp.alphanums + "-#*.@&*_")
  p_txt  = pp.Combine(pp.OneOrMore(p_wrd),join_string=" ",adjacent=False)
  g_Des  = pp.CaselessLiteral("Des:").suppress()   + p_txt("tk_txt")
  g_Id   = pp.CaselessLiteral("Id:").suppress()    + p_txt("tk_Id")
  g_Indn = pp.CaselessLiteral("Indn:").suppress()  + p_txt("tk_Indn")
  g_CoId = pp.CaselessLiteral("CO ID:").suppress() + p_txt("tk_CoId")

  p_Des  = g_Des.parse_string(str_Des)
  p_Id   = g_Id.parse_string(str_Id)
  p_CoId = g_CoId.parse_string(str_CoId)
  p_Indn = g_Indn.parse_string(str_Indn)

  tk_Des  = p_Des[0]  if (0 < len(p_Des))  else ""
  tk_Id   = p_Id[0]   if (0 < len(p_Id))   else ""
  tk_Indn = p_Indn[0] if (0 < len(p_Indn)) else ""
  tk_CoId = p_CoId[0] if (0 < len(p_CoId)) else ""

  """
  print(f"tk_ftxt - {tk_ftxt}")
  print(f"tk_Des  - {tk_Des}")
  print(f"tk_Id   - {tk_Id}")
  print(f"tk_Indn - {tk_Indn}")
  print(f"tk_CoId - {tk_CoId}")
  """

  busdesc = tk_Des if (tk_ftxt == "Subscription") else \
            tk_Id  if (tk_ftxt == "Paypal") else tk_ftxt

  return str(busdesc),{
                       "ftxt"    : tk_ftxt,
                       "Des"     : tk_Des,
                       "Id"      : tk_Id,
                       "Indn"    : tk_Indn,
                       "CoId"    : tk_CoId,
                       "city_vrt": tk_CoId
                      }
"""
 --------------------------------------------------------------------------------
    A function to determine to use the parse_desc_w_state function based on 
    the short description.
 --------------------------------------------------------------------------------
"""
def is_desc_w_des_id(sdesc_raw : str = "Subscription, Des:magazine, Id:co4dj7b, Indn:CSC, CO ID:x2694 Web"):
  subs = ["des:","id:","indn:","co id:"]
  sdesc_lwr = sdesc_raw.lower()
  return True if all(sub in sdesc_lwr for sub in subs) else False

"""
 --------------------------------------------------------------------------------
    A default parse function that does nothing and returns the original short description
 --------------------------------------------------------------------------------
"""
def parse_default(sdesc_raw : str = "Gr Cnyn Activities Dep, x2757, CO"):
  return sdesc_raw,{} 


""" 
 --------------------------------------------------------------------------------
    Determine which parse function to use based on the short description
 --------------------------------------------------------------------------------
"""
def use_parse_func(sdesc_raw : str = "Gr Cnyn Activities Dep, x2757, CO"):
  if sdesc_raw.startswith("Checkcard,"): return parse_desc_w_checkcard 
  elif is_desc_purchase_w_state(sdesc_raw): return parse_desc_purchase_w_state
  elif is_desc_w_state(sdesc_raw): return parse_desc_w_state
  elif is_desc_w_des_id(sdesc_raw): return parse_desc_w_des_id
  else: return parse_default


"""
 --------------------------------------------------------------------------------
    A function to determine whether the given string fits into the class of 
    digital financial instruments e.g. Paypal or Venmo
 --------------------------------------------------------------------------------
"""
def is_digital(sdesc_raw : str = "Venmo"):
  subs = ["venmo","paypal","zelle"]
  sdesc_lwr = sdesc_raw.lower()
  return True if any(sub in sdesc_lwr for sub in subs) else False

"""
  -------------------------------------------------------------------------
   Main function  
  -------------------------------------------------------------------------
"""
if __name__ == "__main__":

  tests_to_run = ptests.bad_chkcard_tests

  num_tests = len(tests_to_run)

  print(f"\n-----------------------------------------------------------------")
  print(f"Number of tests {num_tests}\n")
  for tdx,stest in enumerate(tests_to_run):
    #res = "PASS" if (is_desc_purchase_w_state(stest)) else "FAIL"
    #matches = pug.search_string(stest)
    #parsed_dict = pug.parse_string(stest).as_dict()
    #print(f"matches : {len(matches)}\t{stest}\n{matches}\n")
    parsed_desc,parsed_dict = use_parse_func(stest)(stest)
    print(stest)
    print(f"parsed_desc : {parsed_desc}")
    print(f"parsed_dict : {parsed_dict}\n")
    #print(f"{res}\t{stest}")
