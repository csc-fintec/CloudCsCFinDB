"""
===========================================================
  Tests to use to test the parsing functions and grammers
===========================================================
"""

#Checkcard tests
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


bad_chkcard_tests = [
  "Checkcard, 1109 Donut Basket, x-x3314, CA x6363x2160",
  "Checkcard, 1009 Safeway #1879, Milpitas, CA x6862x9192",
  "Checkcard, 1223 Go! Calendars,games,boo, San Jose, CA x0033x2255"
]

#short descrition with state tests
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


#passing short descrition with state tests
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

#failing short descrition with state tests
swsg_tests_fail = [
"Ting* TX#x9965 Ting.com MS",
"SWA*PREMSEAT x-x-9792 TX",
"Starbucks Store X3597 San Jose CA",
"Kindle Unltd*p52o33l23 x-x-3080 WA",
"Google *smartyme Micro x-x-3987 CA",
"Kindle Unltd*my8vc9at3 x-x-3080 WA"
]

swsg_tests_cmplx_city = [
  "Starbucks Store X3597 San Jose CA",
  "Kindle Unltd*p52o33l23 San Carlos CA",
  "Google *smartyme Micro Los Angeles CA",
  "Kindle Unltd*my8vc9at3 Los Gatos CA",
  "Google *smartyme Micro Sioux City CA",
  "Kindle Unltd*my8vc9at3  Oklahoma City CA"
]

swsg_tests_mini = [
"Kindle Unltd*p52o33l23 x-x-3080 WA",
"Google *smartyme Micro x-x-3987 CA",
"Kindle+*hd7fk9r73 x-x-3080 WA",
"A.NordVPN, x-x8607, NY",
"Ga-online Books, x-x9835, NV",
"Fastrak Csc, x-x-8655 CA",
"Tropsunprod.com, x-x7029, NJ",
"CLR*StretchLabx9757 x-x5848, CA"
]

#Tests to select between various parsing functions tests.
use_parse_func_tests = [
  "Checkcard, 1011 Fsp*hiller Aviation Mus, San Carlos, CA x0062x6778",
  "Kindle Unltd*my8vc9at3 x-x-3080 WA"
]

spanish_name_tests = [
"San Jose",
"San Carlos",
"Los Gatos",
"Los Angeles"
]

webname_tests = [
  "Ting.com",
  "olo.com",
  "boyscout.org",
  "whitehouse.gov"
] 

des_id_tests = [
  "Acorns Invest Des:goodlead S, Id:2bxqp32, Indn:chukwuweta Chukwudebe, CO ID:x2693 Web",
  "Paypal, Des:inst Xfer, Id:dropbox, Indn:chukwuweta Chukwudebe, CO Id:paypalsi77 Web",
  "Paypal, Des:inst Xfer, Id:espn Plus, Indn:chukwuweta Chukwudebe, CO Id:paypalsi77 Web",
  "Paypal, Des:inst Xfer, Id:onnit Labs 6052, Indn:chukwuweta Chukwudebe, CO Id:paypalsi77 Web",
  "Paypal, Des:purchase,  Id:patreon, Member, Indn:chukwuweta Chukwudebe, CO Id:paypalsi77 Web",
]

xxx_id_tests = [

  "Acorns Invest Des:transfer, Id:2bxqp32, Indn:chukwuweta Chukwudebe, CO ID:x2693 Web",
  "Subscription, Des:acorns, Id:c4dj7b, Indn:chukwuweta Chukwudebe, CO ID:x2694 Web",
  "Goodleap Servici, Des:goodleap S Id:st-i6j3k7a3b7d3, Indn:chukwuweta Chukwudebe, CO ID:x8598 Web",
  "Wobo.ai, Des:wobo.ai, Id:st-i7w8y1u9w6k6, Indn:chukwuweta S Chukwudeb, CO ID:x8598 Web",
  "Tesla Motors, Des:tesla Moto Id:2x90sjn06tdjbfv, Indn:chukwuweta Chukwudebe, CO ID:x7729 Web",
  "Rocket Money, Des:premium, Id:st-f9d6z4n9z5i9, Indn:chukwuweta Chukwudebe, co ID:x8598 Ccd",
  "Pl*commoninteres Des:web Pmts, Id:4pyl24, Indn:chukwuweta Chukwudebe, Co ID:x4437 Web",
  "Pl*paylease, Des:web Pmts, Id:tnyl24, Indn:chukwuweta Chukwudebe, CO Id:x7225 Web",
]

digi_tests = [
  "Paypal",
  "Venmo",
  "Zelle payment to, Savannah Randall, Conf# s9n4hllfa"
"11/25 #x1028 Purchase",
"10/24 #x8343 Purchase",
]

purch_w_state_tests = [
"Target T-2581, 11/25 #x1028 Purchase, Target T-2581, San Jose, CA",
"Sei X7983, 10/24 #x8343 Purchase, Sei X7983, Monterey, CA",
]

purchase_w_state_tests = [
"Target T-2581, 11/25 #x1028 Purchase,  Sei X7983, Monterey, CA",
"Bart-clipper M, 10/12 #x2973 Purchase, 1755 Milpitas Blv, Milpitas, CA",
"Bart-clipper M, 10/12 #x0579 Purchase, 1755 Milpitas Blv, Milpitas, CA",
"Unisport Socce, 09/05 #x0788 Purchase, Unisport Soccer, Carlsbad, CA",
"Petsmart # 141, 09/08 #x1456 Purchase, Petsmart # 1418, San Jose, CA",
"Target T-2581, 08/25 #x2373 Purchase, Target T-2581, San Jose, CA",
"Costco Gas #10, 06/27 #x5802 Purchase, Costco Gas #1004, San Jose, CA",
"O'reilly 2558, 06/27 #x4650 Purchase, O'reilly 2558, Milpitas, CA",
"Costco Whse #1, 06/12 #x3801 Purchase, Costco Whse #1004, San Jose, CA",
"Usps Po Xx4962, 06/05 #x1920 Purchase, Usps Po x6201, Milpitas, CA",
"El Puerto, 05/23 #x2508 Purchase, El Puerto, Fremont, CA",
"Michaels Store, 03/11 #x1410 Purchase, 15 Ranch Dr, Milpitas, CA",
"Usps Po Xx4962, 03/07 #x3143 Purchase, Usps Po x6201, Milpitas, CA",
"Target T-2581, 03/03 #x2277 Purchase, Target T-2581, San Jose, CA",
"Target T-0626, 02/07 #x5969 Purchase, Target T-0626, San Jose, CA",
"Target T-0626, 02/08 #x1320 Purchase, Target T-0626, San Jose, CA",
"Target T-0626, 02/08 #x6734 Purchase, Target T-0626, San Jose, CA",
"Costco Whse #1, 02/15 #x3880 Purchase, Costco Whse #1004, San Jose, CA",
"Walgreens Stor, 12/17 #x0540 Purchase, Walgreens Store 3, Milpitas, CA",
"Costco Whse #1, 12/17 #x2261 Purchase, Costco Whse #1004, San Jose, CA",
"Airfield, Airf, 01/28 #x3662 Purchase, Airfield, Airfiel, San Jose, CA",
"Usps Po Xx6999, 01/21 #x0708 Purchase, Usps Po x9902, Santa Clara, CA",
"Grand Gas Unio, 12/06 #x3377 Purchase, Grand Gas Union, San Jose, CA",
"Deluxe Foods O, 11/13 #x8874 Purchase, Deluxe Foods Of, Aptos, CA",
"Lucky #727.mil, 10/29 #x5882 Purchase, Lucky #727.milp, Milpitas, CA",
]



