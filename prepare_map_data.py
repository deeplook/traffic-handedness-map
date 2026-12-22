#!/usr/bin/env python3
"""
Prepare verified Left-Hand vs Right-Hand Traffic world map data (1850–2026).

Inputs (in the script's directory (e.g. world-traffic-handedness/)):
  - countries-110m.json (Natural Earth 110m TopoJSON via world-atlas@2)
  - countries-centroids.csv (Google DSPL canonical ISO country centroids for microstates/islands)
  - wikipedia-lht-rht-raw.wikitext (Wikipedia "Left- and right-hand traffic")

Output:
  - world-traffic-data.json: projected Natural Earth I SVG polygons (177) + point markers (34)
    with verified 1850–2026 historical switch timelines, reasons, and antimeridian verification.
"""

from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TOPO_PATH = BASE_DIR / "countries-110m.json"
CENTROIDS_PATH = BASE_DIR / "countries-centroids.csv"
WIKI_PATH = BASE_DIR / "wikipedia-lht-rht-raw.wikitext"
OUT_PATH = BASE_DIR / "world-traffic-data.json"

OMIT_NAMES: set[str] = set()

NO_ROAD_TERRITORIES: dict[str, str] = {
    "Antarctica": "No public road network; research stations follow local or national conventions.",
    "French Southern and Antarctic Lands": "Uninhabited and research-only sub-Antarctic islands; no public road network.",
}

DISPLAY_NAMES = {
    "United States of America": "United States",
    "Dem. Rep. Congo": "DR Congo",
    "Central African Rep.": "Central African Republic",
    "Dominican Rep.": "Dominican Republic",
    "Eq. Guinea": "Equatorial Guinea",
    "Bosnia and Herz.": "Bosnia and Herzegovina",
    "S. Sudan": "South Sudan",
    "W. Sahara": "Western Sahara",
    "Falkland Is.": "Falkland Islands",
    "Solomon Is.": "Solomon Islands",
    "N. Cyprus": "Northern Cyprus",
    "eSwatini": "Eswatini",
    "Macedonia": "North Macedonia",
    "Fr. S. Antarctic Lands": "French Southern and Antarctic Lands",
}

WIKI_ALIASES = {
    "United States of America": "United States",
    "Dem. Rep. Congo": "Democratic Republic of the Congo",
    "Congo": "Republic of the Congo",
    "Central African Rep.": "Central African Republic",
    "Dominican Rep.": "Dominican Republic",
    "Eq. Guinea": "Equatorial Guinea",
    "Bosnia and Herz.": "Bosnia and Herzegovina",
    "S. Sudan": "South Sudan",
    "Falkland Is.": "Falkland Islands",
    "Solomon Is.": "Solomon Islands",
    "eSwatini": "Eswatini",
    "Timor-Leste": "East Timor",
    "Czechia": "Czech Republic",
    "Macedonia": "North Macedonia",
    "Côte d'Ivoire": "Ivory Coast",
    "Gambia": "Gambia",
    "Netherlands": "Kingdom of the Netherlands",
    "Bahamas": "Bahamas",
    "Puerto Rico": "Puerto Rico",
    "Greenland": "Denmark",
    "New Caledonia": "France",
    "Palestine": "Palestine",
    "Taiwan": "China",
    "W. Sahara": "Morocco",
    "N. Cyprus": "Cyprus",
    "Somaliland": "Somalia",
    "Kosovo": "Serbia",
}

REGIONS: dict[str, str] = {
    # Europe
    "Albania": "Europe", "Austria": "Europe", "Belarus": "Europe", "Belgium": "Europe",
    "Bosnia and Herz.": "Europe", "Bulgaria": "Europe", "Croatia": "Europe", "Cyprus": "Europe",
    "Czechia": "Europe", "Denmark": "Europe", "Estonia": "Europe", "Finland": "Europe",
    "France": "Europe", "Germany": "Europe", "Greece": "Europe", "Hungary": "Europe",
    "Iceland": "Europe", "Ireland": "Europe", "Italy": "Europe", "Kosovo": "Europe",
    "Latvia": "Europe", "Lithuania": "Europe", "Luxembourg": "Europe", "Macedonia": "Europe",
    "Moldova": "Europe", "Montenegro": "Europe", "N. Cyprus": "Europe", "Netherlands": "Europe",
    "Norway": "Europe", "Poland": "Europe", "Portugal": "Europe", "Romania": "Europe",
    "Russia": "Europe", "Serbia": "Europe", "Slovakia": "Europe", "Slovenia": "Europe",
    "Spain": "Europe", "Sweden": "Europe", "Switzerland": "Europe", "Ukraine": "Europe",
    "United Kingdom": "Europe",
    # Asia
    "Afghanistan": "Asia", "Armenia": "Asia", "Azerbaijan": "Asia", "Bangladesh": "Asia",
    "Bhutan": "Asia", "Brunei": "Asia", "Cambodia": "Asia", "China": "Asia",
    "Georgia": "Asia", "India": "Asia", "Indonesia": "Asia", "Iran": "Asia",
    "Iraq": "Asia", "Israel": "Asia", "Japan": "Asia", "Jordan": "Asia",
    "Kazakhstan": "Asia", "Kuwait": "Asia", "Kyrgyzstan": "Asia", "Laos": "Asia",
    "Lebanon": "Asia", "Malaysia": "Asia", "Mongolia": "Asia", "Myanmar": "Asia",
    "Nepal": "Asia", "North Korea": "Asia", "Oman": "Asia", "Pakistan": "Asia",
    "Palestine": "Asia", "Philippines": "Asia", "Qatar": "Asia", "Saudi Arabia": "Asia",
    "South Korea": "Asia", "Sri Lanka": "Asia", "Syria": "Asia", "Taiwan": "Asia",
    "Tajikistan": "Asia", "Thailand": "Asia", "Timor-Leste": "Asia", "Turkey": "Asia",
    "Turkmenistan": "Asia", "United Arab Emirates": "Asia", "Uzbekistan": "Asia",
    "Vietnam": "Asia", "Yemen": "Asia",
    # Africa
    "Algeria": "Africa", "Angola": "Africa", "Benin": "Africa", "Botswana": "Africa",
    "Burkina Faso": "Africa", "Burundi": "Africa", "Cameroon": "Africa",
    "Central African Rep.": "Africa", "Chad": "Africa", "Congo": "Africa",
    "Côte d'Ivoire": "Africa", "Dem. Rep. Congo": "Africa", "Djibouti": "Africa",
    "Egypt": "Africa", "Eq. Guinea": "Africa", "Eritrea": "Africa", "eSwatini": "Africa",
    "Ethiopia": "Africa", "Gabon": "Africa", "Gambia": "Africa", "Ghana": "Africa",
    "Guinea": "Africa", "Guinea-Bissau": "Africa", "Kenya": "Africa", "Lesotho": "Africa",
    "Liberia": "Africa", "Libya": "Africa", "Madagascar": "Africa", "Malawi": "Africa",
    "Mali": "Africa", "Mauritania": "Africa", "Morocco": "Africa", "Mozambique": "Africa",
    "Namibia": "Africa", "Niger": "Africa", "Nigeria": "Africa", "Rwanda": "Africa",
    "S. Sudan": "Africa", "Senegal": "Africa", "Sierra Leone": "Africa", "Somalia": "Africa",
    "Somaliland": "Africa", "South Africa": "Africa", "Sudan": "Africa", "Tanzania": "Africa",
    "Togo": "Africa", "Tunisia": "Africa", "Uganda": "Africa", "W. Sahara": "Africa",
    "Zambia": "Africa", "Zimbabwe": "Africa",
    # Americas
    "Argentina": "Americas", "Bahamas": "Americas", "Belize": "Americas", "Bolivia": "Americas",
    "Brazil": "Americas", "Canada": "Americas", "Chile": "Americas", "Colombia": "Americas",
    "Costa Rica": "Americas", "Cuba": "Americas", "Dominican Rep.": "Americas",
    "Ecuador": "Americas", "El Salvador": "Americas", "Falkland Is.": "Americas",
    "Greenland": "Americas", "Guatemala": "Americas", "Guyana": "Americas", "Haiti": "Americas",
    "Honduras": "Americas", "Jamaica": "Americas", "Mexico": "Americas", "Nicaragua": "Americas",
    "Panama": "Americas", "Paraguay": "Americas", "Peru": "Americas", "Puerto Rico": "Americas",
    "Suriname": "Americas", "Trinidad and Tobago": "Americas",
    "United States of America": "Americas", "Uruguay": "Americas", "Venezuela": "Americas",
    # Oceania
    "Australia": "Oceania", "Fiji": "Oceania", "New Caledonia": "Oceania",
    "New Zealand": "Oceania", "Papua New Guinea": "Oceania", "Solomon Is.": "Oceania",
    "Vanuatu": "Oceania",
    # Antarctica
    "Antarctica": "Antarctica",
    "Fr. S. Antarctic Lands": "Antarctica",
}

# 29 missing UN sovereign countries + 5 major distinct territories (34 point markers)
# Tuple: (iso2, display_name, region, wiki_table_key)
POINT_MARKERS: list[tuple[str, str, str, str]] = [
    ("AD", "Andorra", "Europe", "Andorra"),
    ("AG", "Antigua and Barbuda", "Americas", "Antigua and Barbuda"),
    ("BH", "Bahrain", "Asia", "Bahrain"),
    ("BB", "Barbados", "Americas", "Barbados"),
    ("CV", "Cabo Verde", "Africa", "Cape Verde"),
    ("KM", "Comoros", "Africa", "Comoros"),
    ("DM", "Dominica", "Americas", "Dominica"),
    ("GD", "Grenada", "Americas", "Grenada"),
    ("KI", "Kiribati", "Oceania", "Kiribati"),
    ("LI", "Liechtenstein", "Europe", "Liechtenstein"),
    ("MV", "Maldives", "Asia", "Maldives"),
    ("MT", "Malta", "Europe", "Malta"),
    ("MH", "Marshall Islands", "Oceania", "Marshall Islands"),
    ("MU", "Mauritius", "Africa", "Mauritius"),
    ("FM", "Micronesia", "Oceania", "Micronesia"),
    ("MC", "Monaco", "Europe", "Monaco"),
    ("NR", "Nauru", "Oceania", "Nauru"),
    ("PW", "Palau", "Oceania", "Palau"),
    ("KN", "Saint Kitts and Nevis", "Americas", "Saint Kitts and Nevis"),
    ("LC", "Saint Lucia", "Americas", "Saint Lucia"),
    ("VC", "Saint Vincent and the Grenadines", "Americas", "Saint Vincent and the Grenadines"),
    ("WS", "Samoa", "Oceania", "Samoa"),
    ("SM", "San Marino", "Europe", "San Marino"),
    ("ST", "São Tomé and Príncipe", "Africa", "São Tomé and Príncipe"),
    ("SC", "Seychelles", "Africa", "Seychelles"),
    ("SG", "Singapore", "Asia", "Singapore"),
    ("TO", "Tonga", "Oceania", "Tonga"),
    ("TV", "Tuvalu", "Oceania", "Tuvalu"),
    ("VA", "Vatican City", "Europe", "Vatican City"),
    # 5 major distinct territories with separate rows in Wikipedia's table
    ("HK", "Hong Kong", "Asia", "Hong Kong"),
    ("MO", "Macau", "Asia", "Macau"),
    ("GI", "Gibraltar", "Europe", "Gibraltar"),
    ("BM", "Bermuda", "Americas", "Bermuda"),
    ("VI", "U.S. Virgin Islands", "Americas", "U.S. Virgin Islands"),
]

# Verified historical switch timelines (from Wikipedia "Left- and right-hand traffic").
# Keyed by display_name -> dict with:
#   category: "rht_switched" | "lht_switched" | None (regional note only)
#   switchYear: display string (e.g. "1967", "1921–1938")
#   switchReason: concise verified reason from Wikipedia
#   events: list of [effective_year_in_1850_2026, to_side ("RHT"|"LHT")] sorted ascending.
TIMELINES: dict[str, dict] = {
    # --- LHT -> RHT switches ---
    "Afghanistan": {
        "category": "rht_switched", "switchYear": "1955",
        "switchReason": "Kabul adopted RHT in 1955 to standardize national road rules",
        "events": [[1955, "RHT"]],
    },
    "Albania": {
        "category": "rht_switched", "switchYear": "1926",
        "switchReason": "Standardized to RHT in 1926 alongside continental European neighbours",
        "events": [[1926, "RHT"]],
    },
    "Angola": {
        "category": "rht_switched", "switchYear": "1928",
        "switchReason": "Switched alongside Portugal's 1928 colonial standardization",
        "events": [[1928, "RHT"]],
    },
    "Argentina": {
        "category": "rht_switched", "switchYear": "1945",
        "switchReason": "Switched 10 June 1945 to align with Pan-American RHT & US vehicle imports",
        "events": [[1945, "RHT"]],
    },
    "Austria": {
        "category": "rht_switched", "switchYear": "1921–1938",
        "switchReason": "Gradual switch from Austro-Hungarian LHT, completed after 1938 annexation by Germany",
        "events": [[1938, "RHT"]],
    },
    "Bahrain": {
        "category": "rht_switched", "switchYear": "1967",
        "switchReason": "Former British protectorate; switched Nov 1967 to match Arabian mainland neighbours",
        "events": [[1967, "RHT"]],
    },
    "Belgium": {
        "category": "rht_switched", "switchYear": "1899",
        "switchReason": "Switched to RHT in 1899 to harmonize with neighbouring France and Germany",
        "events": [[1899, "RHT"]],
    },
    "Belize": {
        "category": "rht_switched", "switchYear": "1961",
        "switchReason": "Switched 1 Oct 1961 to match neighbouring Mexico and Guatemala",
        "events": [[1961, "RHT"]],
    },
    "Bosnia and Herzegovina": {
        "category": "rht_switched", "switchYear": "1918",
        "switchReason": "Switched after the 1918 collapse of Austria-Hungary",
        "events": [[1918, "RHT"]],
    },
    "Brazil": {
        "category": "rht_switched", "switchYear": "1928",
        "switchReason": "Standardized nationally to RHT in 1928",
        "events": [[1928, "RHT"]],
    },
    "Cabo Verde": {
        "category": "rht_switched", "switchYear": "1928",
        "switchReason": "Switched alongside Portugal's 1928 standardization",
        "events": [[1928, "RHT"]],
    },
    "Cameroon": {
        "category": "rht_switched", "switchYear": "1961",
        "switchReason": "British Southern Cameroons switched to match French-speaking Cameroon upon unification",
        "events": [[1961, "RHT"]],
    },
    "Canada": {
        "category": "rht_switched", "switchYear": "1920–1947",
        "switchReason": "BC (1920–22), NB (1922), NS (1923), PEI (1924) & Newfoundland (1947) aligned with US & central Canada",
        "events": [[1947, "RHT"]],
    },
    "China": {
        "category": "rht_switched", "switchYear": "1946",
        "switchReason": "Standardized nationally 1 Jan 1946 amid post-WWII US vehicle imports & regional unification",
        "events": [[1946, "RHT"]],
    },
    "Croatia": {
        "category": "rht_switched", "switchYear": "1926",
        "switchReason": "Standardized in 1926 under the Kingdom of Serbs, Croats and Slovenes",
        "events": [[1926, "RHT"]],
    },
    "Czechia": {
        "category": "rht_switched", "switchYear": "1939",
        "switchReason": "Switched during the 1939 German occupation of Czechoslovakia",
        "events": [[1939, "RHT"]],
    },
    "Eritrea": {
        "category": "rht_switched", "switchYear": "1964",
        "switchReason": "Switched 8 June 1964 during federation/union with Ethiopia",
        "events": [[1964, "RHT"]],
    },
    "Ethiopia": {
        "category": "rht_switched", "switchYear": "1964",
        "switchReason": "Switched 8 June 1964 to standardize national traffic",
        "events": [[1964, "RHT"]],
    },
    "Finland": {
        "category": "rht_switched", "switchYear": "1858",
        "switchReason": "Switched 8 June 1858 from Swedish LHT under Russian Empire administration",
        "events": [[1858, "RHT"]],
    },
    "Gambia": {
        "category": "rht_switched", "switchYear": "1965",
        "switchReason": "Switched 1 Oct 1965 to match surrounding former French colony Senegal",
        "events": [[1965, "RHT"]],
    },
    "Ghana": {
        "category": "rht_switched", "switchYear": "1974",
        "switchReason": "Switched 4 Aug 1974 ('Nifa, Nifa Enan') to harmonize with RHT West African neighbours",
        "events": [[1974, "RHT"]],
    },
    "Gibraltar": {
        "category": "rht_switched", "switchYear": "1929",
        "switchReason": "Switched 16 June 1929 because of its land border with RHT Spain",
        "events": [[1929, "RHT"]],
    },
    "Greece": {
        "category": "rht_switched", "switchYear": "1926",
        "switchReason": "Traffic code officially switched Greece from informal LHT to RHT in 1926",
        "events": [[1926, "RHT"]],
    },
    "Guinea-Bissau": {
        "category": "rht_switched", "switchYear": "1928",
        "switchReason": "Switched with Portugal in 1928, matching surrounding West African neighbours",
        "events": [[1928, "RHT"]],
    },
    "Hungary": {
        "category": "rht_switched", "switchYear": "1941",
        "switchReason": "Switched from Austro-Hungarian LHT during WWII to align with continental neighbours",
        "events": [[1941, "RHT"]],
    },
    "Iceland": {
        "category": "rht_switched", "switchYear": "1968",
        "switchReason": "Switched 26 May 1968 (H-dagurinn); most passenger cars were already left-hand drive",
        "events": [[1968, "RHT"]],
    },
    "Italy": {
        "category": "rht_switched", "switchYear": "1924",
        "switchReason": "Standardized nationally to RHT in 1924 (major cities like Rome & Milan had used LHT)",
        "events": [[1924, "RHT"]],
    },
    "Myanmar": {
        "category": "rht_switched", "switchYear": "1970",
        "switchReason": "Switched 6 Dec 1970 by decree of military ruler Ne Win",
        "events": [[1970, "RHT"]],
    },
    "Netherlands": {
        "category": "rht_switched", "switchYear": "1906",
        "switchReason": "Switched 1 Jan 1906 to harmonize with continental European neighbours",
        "events": [[1906, "RHT"]],
    },
    "Nigeria": {
        "category": "rht_switched", "switchYear": "1972",
        "switchReason": "Switched 2 Apr 1972 to match surrounding RHT former French colonies",
        "events": [[1972, "RHT"]],
    },
    "North Korea": {
        "category": "rht_switched", "switchYear": "1946",
        "switchReason": "Switched after Japanese colonial rule ended following WWII",
        "events": [[1946, "RHT"]],
    },
    "Panama": {
        "category": "rht_switched", "switchYear": "1943",
        "switchReason": "Switched 15 Apr 1943 to align with the Pan-American Highway & US Canal Zone traffic",
        "events": [[1943, "RHT"]],
    },
    "Paraguay": {
        "category": "rht_switched", "switchYear": "1945",
        "switchReason": "Switched 25 Jan 1945 as part of South American RHT harmonization",
        "events": [[1945, "RHT"]],
    },
    "Philippines": {
        "category": "rht_switched", "switchYear": "1946",
        "switchReason": "Switched after WWII liberation (had used LHT under Spanish & US colonial periods)",
        "events": [[1946, "RHT"]],
    },
    "Portugal": {
        "category": "rht_switched", "switchYear": "1928",
        "switchReason": "Switched 1 June 1928 to match Spain (colonies bordering LHT nations kept LHT)",
        "events": [[1928, "RHT"]],
    },
    "Qatar": {
        "category": "rht_switched", "switchYear": "1960s",
        "switchReason": "Former British protectorate; switched to match neighbouring Arabian states",
        "events": [[1966, "RHT"]],
    },
    "Romania": {
        "category": "rht_switched", "switchYear": "1919",
        "switchReason": "Former Austro-Hungarian regions (Transylvania, Bukovina, Banat) unified on RHT",
        "events": [[1919, "RHT"]],
    },
    "São Tomé and Príncipe": {
        "category": "rht_switched", "switchYear": "1928",
        "switchReason": "Switched alongside Portugal's 1928 colonial standardization",
        "events": [[1928, "RHT"]],
    },
    "Saudi Arabia": {
        "category": "rht_switched", "switchYear": "1942",
        "switchReason": "Switched to RHT in 1942",
        "events": [[1942, "RHT"]],
    },
    "Serbia": {
        "category": "rht_switched", "switchYear": "1926",
        "switchReason": "Unified under Kingdom of Serbs, Croats & Slovenes (Vojvodina had used Austro-Hungarian LHT)",
        "events": [[1926, "RHT"]],
    },
    "Sierra Leone": {
        "category": "rht_switched", "switchYear": "1971",
        "switchReason": "Switched 1 Mar 1971 to match surrounding former French colonies",
        "events": [[1971, "RHT"]],
    },
    "Slovakia": {
        "category": "rht_switched", "switchYear": "1939–1941",
        "switchReason": "Switched during WWII German occupation/alignment",
        "events": [[1941, "RHT"]],
    },
    "Slovenia": {
        "category": "rht_switched", "switchYear": "1926",
        "switchReason": "Unified on RHT in 1926 (officially LHT under Austria-Hungary)",
        "events": [[1926, "RHT"]],
    },
    "Somalia": {
        "category": "rht_switched", "switchYear": "1960",
        "switchReason": "Former British Somaliland switched after uniting with RHT Italian Somaliland",
        "events": [[1960, "RHT"]],
    },
    "Somaliland": {
        "category": "rht_switched", "switchYear": "1960",
        "switchReason": "Former British Somaliland switched after the 1960 union with Italian Somaliland",
        "events": [[1960, "RHT"]],
    },
    "South Korea": {
        "category": "rht_switched", "switchYear": "1946",
        "switchReason": "Switched 1 Apr 1946 under USAMGIK Ordinance 65 after Japanese rule ended",
        "events": [[1946, "RHT"]],
    },
    "South Sudan": {
        "category": "rht_switched", "switchYear": "1973",
        "switchReason": "Switched in 1973 as part of Sudan to match neighbouring RHT states",
        "events": [[1973, "RHT"]],
    },
    "Spain": {
        "category": "rht_switched", "switchYear": "1924",
        "switchReason": "Madrid switched to RHT in 1924 to unify with Barcelona and neighbouring France",
        "events": [[1924, "RHT"]],
    },
    "Sudan": {
        "category": "rht_switched", "switchYear": "1973",
        "switchReason": "Former Anglo-Egyptian Sudan switched in 1973 to match neighbours",
        "events": [[1973, "RHT"]],
    },
    "Sweden": {
        "category": "rht_switched", "switchYear": "1967",
        "switchReason": "Switched 3 Sep 1967 (Dagen H) to match Nordic neighbours; ~90% of cars were already LHD",
        "events": [[1967, "RHT"]],
    },
    "Taiwan": {
        "category": "rht_switched", "switchYear": "1946",
        "switchReason": "Switched in 1946 under Republic of China rule after Japanese colonization (1895–1945)",
        "events": [[1946, "RHT"]],
    },
    "Ukraine": {
        "category": "rht_switched", "switchYear": "1922",
        "switchReason": "Western regions switched from Austro-Hungarian LHT in 1922",
        "events": [[1922, "RHT"]],
    },
    "United Arab Emirates": {
        "category": "rht_switched", "switchYear": "1966",
        "switchReason": "Former British protectorate; switched 1 Sep 1966 to match regional neighbours",
        "events": [[1966, "RHT"]],
    },
    "Uruguay": {
        "category": "rht_switched", "switchYear": "1945",
        "switchReason": "Adopted LHT in 1918, then switched back to RHT on 2 Sep 1945 for South American harmonization",
        "events": [[1918, "LHT"], [1945, "RHT"]],
    },
    "Yemen": {
        "category": "rht_switched", "switchYear": "1977",
        "switchReason": "South Yemen (former British Aden) switched in 1977 to match North Yemen & neighbours",
        "events": [[1977, "RHT"]],
    },

    # --- RHT -> LHT switches ---
    "Namibia": {
        "category": "lht_switched", "switchYear": "1920",
        "switchReason": "Switched after South Africa occupied German South West Africa in WWI",
        "events": [[1920, "LHT"]],
    },
    "Nauru": {
        "category": "lht_switched", "switchYear": "1918",
        "switchReason": "Switched after Australian administration replaced German rule in WWI",
        "events": [[1918, "LHT"]],
    },
    "Papua New Guinea": {
        "category": "lht_switched", "switchYear": "1918–1920",
        "switchReason": "Switched after Australia occupied German New Guinea in WWI",
        "events": [[1920, "LHT"]],
    },
    "Samoa": {
        "category": "lht_switched", "switchYear": "2009",
        "switchReason": "Switched 7 Sep 2009 to allow cheaper RHD car imports from Australia, NZ & Japan",
        "events": [[2009, "LHT"]],
    },
    "Timor-Leste": {
        "category": "lht_switched", "switchYear": "1976",
        "switchReason": "Switched L→R with Portugal in 1928, then R→L on 19 Jul 1976 after Indonesian annexation",
        "events": [[1928, "RHT"], [1976, "LHT"]],
    },

    # --- Regional / brief historical notes (unchanged nationally) ---
    "Japan": {
        "category": None, "switchYear": "",
        "switchReason": "Okinawa Prefecture used RHT (1945–1978) under US administration before returning to LHT",
        "events": [],
    },
    "Falkland Islands": {
        "category": None, "switchYear": "",
        "switchReason": "Briefly used RHT during the 1982 Falklands War",
        "events": [],
    },
    "Poland": {
        "category": None, "switchYear": "",
        "switchReason": "South-eastern Poland (former Austrian Partition) used LHT until the 1920s",
        "events": [],
    },
    "Suriname": {
        "category": None, "switchYear": "",
        "switchReason": "Retained LHT as a Dutch colony; did not switch when the Netherlands moved to RHT in 1906",
        "events": [],
    },
}



# Verified rail handedness overrides & notes from Wikipedia:
#   - "Left- and right-hand traffic" (Rail traffic section)
#   - "Double-track railway" (Handedness section)
#   - "List of countries by rail transport network size"
RAIL_OVERRIDES: dict[str, tuple[str, str]] = {
    # --- Road RHT, Rail LHT (27 jurisdictions explicitly documented by Wikipedia) ---
    "Argentina": ("lht", "British-built mainline rail & Buenos Aires Subte run LHT despite RHT roads"),
    "Belgium": ("lht", "Mainline rail runs LHT (British-influenced early network) despite RHT roads"),
    "Bolivia": ("lht", "Mainline rail runs LHT despite RHT roads"),
    "Brazil": ("lht", "Mainline rail runs LHT; most urban metros run RHT (Belo Horizonte & Porto Alegre LHT)"),
    "Cambodia": ("lht", "Mainline rail runs LHT despite RHT roads"),
    "China": ("lht", "Mainline rail runs LHT despite RHT roads; urban metros run RHT"),
    "Egypt": ("lht", "Mainline rail & Cairo Metro run LHT (British-built); Cairo Monorail runs RHT"),
    "France": ("lht", "LHT nationally & Paris RER; Alsace–Moselle (German-built 1871–1918) & Paris Métro run RHT (Lyon Metro LHT)"),
    "Iraq": ("lht", "Mainline rail runs LHT (British-built) despite RHT roads"),
    "Israel": ("lht", "Mainline rail runs LHT (British Mandate heritage) despite RHT roads"),
    "Italy": ("lht", "Mainline rail & Rome/Naples/Catania Metros run LHT; Milan & Turin Metros run RHT"),
    "Laos": ("lht", "Mainline rail runs LHT despite RHT roads"),
    "Monaco": ("lht", "Double-track SNCF mainline through Monaco runs LHT"),
    "Morocco": ("lht", "Mainline rail runs LHT (French-built network) despite RHT roads"),
    "Myanmar": ("lht", "Kept LHT rail (British-built) after 1970 road switch to RHT"),
    "Nigeria": ("lht", "Kept LHT rail (British-built) after 1972 road switch to RHT"),
    "Peru": ("lht", "Mainline rail runs LHT; Lima Metro Line 1 runs LHT, Line 2 runs RHT"),
    "Portugal": ("lht", "Heavy rail, high-speed & Lisbon Metro run LHT; Porto Metro & light rail run RHT"),
    "Senegal": ("lht", "Mainline rail runs LHT (French-built) despite RHT roads"),
    "Slovenia": ("lht", "Mainline rail runs LHT; Zidani Most–Dobova runs RHT to connect with Croatia"),
    "South Korea": ("lht", "Korail mainline & Korail-integrated Seoul subway lines run LHT; other Seoul Metro lines run RHT"),
    "Sweden": ("lht", "Kept LHT rail & Stockholm Metro after 1967 road switch; Malmö–Denmark line & trams run RHT"),
    "Switzerland": ("lht", "LHT nationally; German border lines, Lausanne Metro & trams run RHT"),
    "Taiwan": ("lht", "Mainline rail runs LHT (Japanese-era heritage) despite RHT roads"),
    "Tunisia": ("lht", "Mainline rail runs LHT (French-built) despite RHT roads"),
    "Uruguay": ("lht", "Mainline rail runs LHT (British-built) despite 1945 road switch to RHT"),
    "Venezuela": ("lht", "Mainline rail runs LHT despite RHT roads"),

    # --- Road LHT, Rail RHT (the sole national case worldwide per Wikipedia) ---
    "Indonesia": ("rht", "Only country with RHT mainline, LRT & MRT rail alongside LHT roads (built by Dutch colonial engineers)"),

    # --- Mixed mainline rail ---
    "Austria": ("mixed", "Historically LHT; gradually converted to RHT, with Bruck an der Mur–Graz still running LHT"),
    "Spain": ("mixed", "Predominantly RHT, while historic Norte broad-gauge lines (e.g. León–A Coruña) and Madrid/Bilbao Metros run LHT"),

    # --- Notable RHT / LHT rail exception notes (same primary side as roads) ---
    "United States": ("rht", "Predominantly RHT (bi-directional CTC common); three Chicago Metra/CNW commuter lines run LHT"),
    "Canada": ("rht", "Predominantly RHT; multi-track corridors commonly use bi-directional CTC"),
    "Russia": ("rht", "RHT nationally; Moscow–Ryazan line & Nizhny Novgorod Metro Line 2 run LHT"),
    "Finland": ("rht", "RHT nationally; Helsinki Ring Rail Line & Kerava/Leppävaara commuter tracks run LHT"),
    "Philippines": ("rht", "One of few rail networks to switch sides: moved from LHT to RHT in 2010 to match roads"),
    "Hungary": ("rht", "RHT; Budapest Metro Line M1 is the only metro line to switch sides (L→R in 1973)"),
    "Ukraine": ("rht", "RHT nationally; Kryvyi Rih Metrotram underground section runs LHT"),
    "Hong Kong": ("lht", "MTR runs LHT except the former Ma On Shan section of the Tuen Ma line (RHT)"),
    "Singapore": ("lht", "MRT rapid transit network runs LHT, matching roads"),
    "Japan": ("lht", "Mainline rail, Shinkansen & metros run LHT, matching roads"),
    "United Kingdom": ("lht", "Mainline rail & London Underground run LHT, origin of 19th-century LHT rail standard"),
}

# Verified jurisdictions with no railway or only tiny single-track / industrial spurs (<20 km, no double-track mainline)
# Cross-checked against Wikipedia "List of countries by rail transport network size"
NO_MAINLINE_RAIL: dict[str, str] = {
    "Andorra": "No rail network",
    "Antarctica": "No railways.",
    "French Southern and Antarctic Lands": "No railways.",
    "Antigua and Barbuda": "No rail network",
    "Bahamas": "No rail network",
    "Bahrain": "No rail network",
    "Barbados": "No rail network",
    "Belize": "No rail network",
    "Bermuda": "No rail network",
    "Bhutan": "No rail network",
    "Brunei": "Only a 13 km private industrial line; no mainline rail",
    "Burundi": "No rail network",
    "Cabo Verde": "No rail network",
    "Central African Republic": "No rail network",
    "Chad": "No rail network",
    "Comoros": "No rail network",
    "Cyprus": "No rail network",
    "Dominica": "No rail network",
    "Equatorial Guinea": "No rail network",
    "Falkland Islands": "No rail network",
    "Fiji": "Narrow-gauge sugar-cane lines only; no mainline passenger/freight double-track",
    "Gambia": "No rail network",
    "Gibraltar": "No rail network",
    "Greenland": "No rail network",
    "Grenada": "No rail network",
    "Guatemala": "No active mainline rail (1.6 km museum track only)",
    "Guinea-Bissau": "No rail network",
    "Guyana": "No active mainline rail",
    "Haiti": "No rail network",
    "Iceland": "No rail network",
    "Kiribati": "No rail network",
    "Kuwait": "No rail network",
    "Lebanon": "No active rail network",
    "Lesotho": "Only a 1.6 km single-track freight spur from South Africa",
    "Libya": "No active rail network",
    "Liechtenstein": "9 km single-track line operated by Austrian Federal Railways (ÖBB)",
    "Macau": "Urban Light Rapid Transit (13 km) only; no mainline rail",
    "Maldives": "No rail network",
    "Malta": "No rail network",
    "Marshall Islands": "No rail network",
    "Mauritius": "Urban light rail (Metro Express) only; no mainline rail",
    "Micronesia": "No rail network",
    "Nauru": "3.9 km narrow-gauge phosphate line only",
    "New Caledonia": "No rail network",
    "Nicaragua": "No active rail network",
    "Niger": "No active mainline rail",
    "Northern Cyprus": "No rail network",
    "Oman": "No active mainline rail",
    "Palau": "No rail network",
    "Palestine": "No active rail network",
    "Papua New Guinea": "No rail network",
    "Puerto Rico": "Urban Tren Urbano metro (17 km, RHT) only; no mainline rail",
    "Rwanda": "No rail network",
    "Saint Kitts and Nevis": "Scenic narrow-gauge loop only; no mainline rail",
    "Saint Lucia": "No rail network",
    "Saint Vincent and the Grenadines": "No rail network",
    "Samoa": "No rail network",
    "San Marino": "No rail network",
    "São Tomé and Príncipe": "No rail network",
    "Seychelles": "No rail network",
    "Solomon Islands": "No rail network",
    "Somalia": "No rail network",
    "Somaliland": "No rail network",
    "Suriname": "No active mainline rail",
    "Timor-Leste": "No rail network",
    "Tonga": "No rail network",
    "Trinidad and Tobago": "No rail network",
    "Tuvalu": "No rail network",
    "U.S. Virgin Islands": "No rail network",
    "Vanuatu": "No rail network",
    "Vatican City": "0.3 km single-track spur connected to Italian railways",
    "Western Sahara": "No rail network",
    "Yemen": "No rail network",
}


def parse_wikipedia_table(wikitext: str) -> dict[str, str]:
    idx = wikitext.index("Worldwide distribution by country")
    start = wikitext.index('{| class="wikitable sortable sticky-header"', idx)
    end = wikitext.index("\n|}", start)
    table = wikitext[start:end]

    result: dict[str, str] = {}
    for row in table.split("\n|-")[1:]:
        side_match = re.search(r"\|\s*(?:style=\"[^\"]*\"\s*\|)?\s*(LHT|RHT)\b", row)
        if not side_match:
            continue
        side = side_match.group(1)

        flag_match = re.search(r"\{\{[Ff]lag(?:country|icon|u)?\|([^}|]+)", row)
        if flag_match:
            name = flag_match.group(1).strip()
        else:
            link_match = re.search(r"\[\[(?:[^\]|]+\|)?([^\]]+)\]\]", row)
            if not link_match:
                continue
            name = link_match.group(1).strip()
        result[name] = side
    return result


def project_natural_earth(lon_deg: float, lat_deg: float) -> tuple[float, float]:
    lam = math.radians(lon_deg)
    phi = math.radians(lat_deg)
    phi2 = phi * phi
    phi4 = phi2 * phi2

    l = (
        0.870700
        - 0.131979 * phi2
        - 0.013791 * phi4
        + 0.003971 * phi4 * phi2
        - 0.001529 * phi4 * phi4
    )
    d = (
        1.007226
        + 0.015085 * phi2
        - 0.044475 * phi4 * phi2
        + 0.028874 * phi4 * phi4
        - 0.005916 * phi4 * phi4 * phi2
    )
    x_raw = lam * l
    y_raw = phi * d

    scale = 166.0
    cx = 480.0
    cy = 250.0
    return round(cx + x_raw * scale, 1), round(cy - y_raw * scale, 1)


def decode_arcs(topo: dict) -> list[list[tuple[float, float]]]:
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    decoded = []
    for arc in topo["arcs"]:
        pts = []
        x = y = 0
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        decoded.append(pts)
    return decoded


def stitch_ring(arc_indices: list[int], decoded_arcs: list[list[tuple[float, float]]]) -> list[tuple[float, float]]:
    ring: list[tuple[float, float]] = []
    for idx in arc_indices:
        pts = list(reversed(decoded_arcs[~idx])) if idx < 0 else decoded_arcs[idx]
        ring.extend(pts[1:] if ring else pts)
    return ring


def clip_polygon_lon_min(poly: list[tuple[float, float]], x_min: float) -> list[tuple[float, float]]:
    if not poly:
        return []
    out: list[tuple[float, float]] = []
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        in1, in2 = x1 >= x_min, x2 >= x_min
        if in1 and in2:
            out.append((x2, y2))
        elif in1 and not in2:
            t = (x_min - x1) / (x2 - x1) if x2 != x1 else 0.0
            out.append((x_min, y1 + t * (y2 - y1)))
        elif not in1 and in2:
            t = (x_min - x1) / (x2 - x1) if x2 != x1 else 0.0
            out.append((x_min, y1 + t * (y2 - y1)))
            out.append((x2, y2))
    return out


def clip_polygon_lon_max(poly: list[tuple[float, float]], x_max: float) -> list[tuple[float, float]]:
    if not poly:
        return []
    out: list[tuple[float, float]] = []
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        in1, in2 = x1 <= x_max, x2 <= x_max
        if in1 and in2:
            out.append((x2, y2))
        elif in1 and not in2:
            t = (x_max - x1) / (x2 - x1) if x2 != x1 else 0.0
            out.append((x_max, y1 + t * (y2 - y1)))
        elif not in1 and in2:
            t = (x_max - x1) / (x2 - x1) if x2 != x1 else 0.0
            out.append((x_max, y1 + t * (y2 - y1)))
            out.append((x2, y2))
    return out


def split_antimeridian_ring(ring: list[tuple[float, float]]) -> list[list[tuple[float, float]]]:
    if len(ring) < 3:
        return []
    pts = ring[:-1] if ring[0] == ring[-1] else list(ring)
    if len(pts) < 3:
        return []
    interior_wrap = any(abs(pts[i + 1][0] - pts[i][0]) > 180.0 for i in range(len(pts) - 1))
    closing_jump = abs(pts[0][0] - pts[-1][0])
    if not interior_wrap and closing_jump > 350.0 and all(lat < -50.0 for _, lat in pts):
        # South Polar ring spanning -180..+180 (Antarctica): close along the southern edge
        pole_lat = min(pts[0][1], pts[-1][1])
        start_lon, end_lon = pts[-1][0], pts[0][0]
        steps = 18
        closing = [
            (start_lon + (end_lon - start_lon) * k / steps, pole_lat)
            for k in range(1, steps)
        ]
        return [pts + closing]
    has_wrap = interior_wrap or closing_jump > 180.0
    if not has_wrap:
        return [pts]

    unwrapped: list[tuple[float, float]] = [pts[0]]
    for lon, lat in pts[1:]:
        prev_lon = unwrapped[-1][0]
        adj_lon = lon
        while adj_lon - prev_lon > 180.0:
            adj_lon -= 360.0
        while adj_lon - prev_lon < -180.0:
            adj_lon += 360.0
        unwrapped.append((adj_lon, lat))

    min_lon = min(p[0] for p in unwrapped)
    max_lon = max(p[0] for p in unwrapped)
    k_min = math.floor((min_lon + 180.0) / 360.0)
    k_max = math.floor((max_lon + 180.0) / 360.0)

    pieces: list[list[tuple[float, float]]] = []
    for k in range(k_min, k_max + 1):
        band_min = k * 360.0 - 180.0
        band_max = k * 360.0 + 180.0
        clipped = clip_polygon_lon_min(unwrapped, band_min)
        clipped = clip_polygon_lon_max(clipped, band_max)
        if len(clipped) >= 3:
            shift = k * 360.0
            pieces.append([(max(-180.0, min(180.0, lon - shift)), lat) for lon, lat in clipped])
    return pieces


def ring_to_svg(ring: list[tuple[float, float]]) -> str:
    if len(ring) < 3:
        return ""
    proj: list[tuple[float, float]] = []
    for lon, lat in ring:
        px, py = project_natural_earth(lon, lat)
        if not proj or proj[-1] != (px, py):
            proj.append((px, py))
    if len(proj) >= 2 and proj[0] == proj[-1]:
        proj.pop()
    if len(proj) < 3:
        return ""
    parts = [f"M{proj[0][0]:g},{proj[0][1]:g}"]
    for px, py in proj[1:]:
        parts.append(f"L{px:g},{py:g}")
    parts.append("Z")
    return "".join(parts)


def geometry_to_svg_path(geom: dict, decoded_arcs: list[list[tuple[float, float]]]) -> str:
    gtype = geom["type"]
    subpaths: list[str] = []
    polys = [geom["arcs"]] if gtype == "Polygon" else geom["arcs"]
    for poly in polys:
        for ring_arcs in poly:
            for clean_ring in split_antimeridian_ring(stitch_ring(ring_arcs, decoded_arcs)):
                d = ring_to_svg(clean_ring)
                if d:
                    subpaths.append(d)
    return "".join(subpaths)



def get_rail_info(display_name: str, road_side: str) -> tuple[str, str]:
    if display_name in RAIL_OVERRIDES:
        return RAIL_OVERRIDES[display_name]
    if display_name in NO_MAINLINE_RAIL:
        return ("none", NO_MAINLINE_RAIL[display_name])
    if road_side == "NA":
        return ("none", "No railways.")
    return ("rht" if road_side == "RHT" else "lht", "")



# Verified national mainline rail switch events (strictly from Wikipedia "Left- and right-hand traffic").
# Keyed by display_name -> list of [year, to_side ("rht"|"lht"), reason]
RAIL_SWITCH_EVENTS: dict[str, list[list]] = {
    "Philippines": [
        [2010, "rht", "Philippine National Railways switched mainline rail from LHT to RHT in 2010 to match roads"],
    ],
}


def derive_rail_initial(current_rail: str, rail_events: list[list]) -> str:
    if not rail_events:
        return current_rail
    if rail_events[-1][1] != current_rail:
        raise SystemExit(f"Rail timeline mismatch: final event {rail_events[-1]} != {current_rail}")
    return "lht" if rail_events[0][1] == "rht" else "rht"


def derive_side_start(current_side: str, events: list[list]) -> str:
    """Derive 1850 starting driving side by walking backwards from current_side across events."""
    if not events:
        return current_side
    # Verify final event matches current_side
    if events[-1][1] != current_side:
        raise SystemExit(f"Timeline mismatch: final event {events[-1]} != current_side {current_side}")
    first_target = events[0][1]
    return "LHT" if first_target == "RHT" else "RHT"


def main() -> None:
    topo = json.loads(TOPO_PATH.read_text(encoding="utf-8"))
    wiki_sides = parse_wikipedia_table(WIKI_PATH.read_text(encoding="utf-8"))
    decoded_arcs = decode_arcs(topo)

    centroids: dict[str, tuple[float, float]] = {}
    with CENTROIDS_PATH.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["latitude"] and row["longitude"]:
                centroids[row["country"].upper()] = (float(row["latitude"]), float(row["longitude"]))

    countries = []

    # 1. Process 177 Natural Earth 110m polygons
    for i, geom in enumerate(topo["objects"]["countries"]["geometries"]):
        raw_name = geom["properties"]["name"]
        if raw_name in OMIT_NAMES:
            continue
        display_name = DISPLAY_NAMES.get(raw_name, raw_name)
        region = REGIONS.get(raw_name)
        if region is None:
            raise SystemExit(f"Missing region for polygon: {raw_name}")

        if display_name in NO_ROAD_TERRITORIES:
            side = "NA"
            tl = {"switchReason": NO_ROAD_TERRITORIES[display_name]}
            events = []
            cat = "na"
            side_start = "NA"
        else:
            wiki_key = WIKI_ALIASES.get(raw_name, raw_name)
            side = wiki_sides.get(wiki_key)
            if side is None:
                raise SystemExit(f"Unmatched polygon in Wikipedia table: {raw_name} ({wiki_key})")
            tl = TIMELINES.get(display_name, {})
            events = tl.get("events", [])
            cat = tl.get("category") or ("rht" if side == "RHT" else "lht")
            side_start = derive_side_start(side, events)
        d = geometry_to_svg_path(geom, decoded_arcs)
        cid = geom.get("id") or f"X{i}"

        rail_side, rail_note = get_rail_info(display_name, side)
        rail_events = RAIL_SWITCH_EVENTS.get(display_name, [])
        rail_initial = derive_rail_initial(rail_side, rail_events)
        countries.append(
            {
                "id": cid,
                "name": display_name,
                "kind": "poly",
                "topoIndex": i,
                "railSide": rail_side,
                "railInitialSide": rail_initial,
                "railEvents": rail_events,
                "railNote": rail_note,
                "side": side,
                "side1850": side_start,
                "category": cat,
                "switchYear": tl.get("switchYear", ""),
                "switchReason": tl.get("switchReason", ""),
                "events": events,
                "region": region,
                "d": d,
            }
        )

    # 2. Process 34 microstate & territory point markers
    existing_names = {c["name"] for c in countries}
    for iso2, display_name, region, wiki_key in POINT_MARKERS:
        if display_name in existing_names:
            raise SystemExit(f"Duplicate point marker: {display_name}")
        side = wiki_sides.get(wiki_key)
        if side is None:
            raise SystemExit(f"Unmatched point marker in Wikipedia table: {display_name} ({wiki_key})")
        if iso2 not in centroids:
            raise SystemExit(f"Missing centroid for {iso2} ({display_name})")
        lat, lon = centroids[iso2]
        px, py = project_natural_earth(lon, lat)

        tl = TIMELINES.get(display_name, {})
        events = tl.get("events", [])
        cat = tl.get("category") or ("rht" if side == "RHT" else "lht")
        side_start = derive_side_start(side, events)

        rail_side, rail_note = get_rail_info(display_name, side)
        rail_events = RAIL_SWITCH_EVENTS.get(display_name, [])
        rail_initial = derive_rail_initial(rail_side, rail_events)
        countries.append(
            {
                "id": f"P-{iso2}",
                "name": display_name,
                "kind": "point",
                "railSide": rail_side,
                "railInitialSide": rail_initial,
                "railEvents": rail_events,
                "railNote": rail_note,
                "side": side,
                "side1850": side_start,
                "category": cat,
                "switchYear": tl.get("switchYear", ""),
                "switchReason": tl.get("switchReason", ""),
                "events": events,
                "region": region,
                "x": px,
                "y": py,
                "lon": round(lon, 2),
                "lat": round(lat, 2),
            }
        )

    countries.sort(key=lambda c: c["name"])

    # Verify antimeridian clipping on all polygon subpaths
    max_dx = 0.0
    max_dx_country = ""
    for c in countries:
        if c["kind"] != "poly":
            continue
        for sub in c["d"].split("Z"):
            if not sub:
                continue
            pts = [
                (float(m.group(2)), float(m.group(3)))
                for m in re.finditer(r"([ML])(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)", sub)
            ]
            for j in range(len(pts)):
                dx = abs(pts[(j + 1) % len(pts)][0] - pts[j][0])
                if dx > max_dx:
                    max_dx = dx
                    max_dx_country = c["name"]
    if max_dx > 100.0:
        raise SystemExit(f"Antimeridian jump detected: max_dx={max_dx:.1f} in {max_dx_country}")

    rht_2026 = sum(1 for c in countries if c["side"] == "RHT")
    lht_2026 = sum(1 for c in countries if c["side"] == "LHT")
    na_2026 = sum(1 for c in countries if c["side"] == "NA")
    rht_1850 = sum(1 for c in countries if c["side1850"] == "RHT")
    lht_1850 = sum(1 for c in countries if c["side1850"] == "LHT")
    na_1850 = sum(1 for c in countries if c["side1850"] == "NA")
    cat_counts = {
        "rht": sum(1 for c in countries if c["category"] == "rht"),
        "rht_switched": sum(1 for c in countries if c["category"] == "rht_switched"),
        "lht": sum(1 for c in countries if c["category"] == "lht"),
        "lht_switched": sum(1 for c in countries if c["category"] == "lht_switched"),
        "na": sum(1 for c in countries if c["category"] == "na"),
    }
    rail_counts = {
        "rht": sum(1 for c in countries if c["railSide"] == "rht"),
        "lht": sum(1 for c in countries if c["railSide"] == "lht"),
        "mixed": sum(1 for c in countries if c["railSide"] == "mixed"),
        "none": sum(1 for c in countries if c["railSide"] == "none"),
    }
    compare_counts = {
        "both_rht": sum(1 for c in countries if c["side"] == "RHT" and c["railSide"] == "rht"),
        "both_lht": sum(1 for c in countries if c["side"] == "LHT" and c["railSide"] == "lht"),
        "road_rht_rail_lht": sum(1 for c in countries if c["side"] == "RHT" and c["railSide"] == "lht"),
        "road_lht_rail_rht": sum(1 for c in countries if c["side"] == "LHT" and c["railSide"] == "rht"),
        "mixed": rail_counts["mixed"],
        "none": rail_counts["none"],
    }

    out = {
        "viewBox": "0 0 960 500",
        "sources": {
            "geometry": "Natural Earth 110m (world-atlas@2/countries-110m.json)",
            "centroids": "Google DSPL canonical countries.csv (ISO 3166-1 centroids)",
            "classification": "Wikipedia: Left- and right-hand traffic",
        },
        "omitted": sorted(OMIT_NAMES),
        "counts": {
            "total": len(countries),
            "polygons": sum(1 for c in countries if c["kind"] == "poly"),
            "points": sum(1 for c in countries if c["kind"] == "point"),
            "y1850": {"rht": rht_1850, "lht": lht_1850, "na": na_1850},
            "y2026": {"rht": rht_2026, "lht": lht_2026, "na": na_2026},
            "categories": cat_counts,
            "rail": rail_counts,
            "compare": compare_counts,
        },
        "topology": {
            "type": topo["type"],
            "transform": topo["transform"],
            "arcs": topo["arcs"],
            "objects": {
                "countries": {
                    "type": "GeometryCollection",
                    "geometries": [
                        dict(g, properties={"cid": g.get("id") or f"X{idx}"})
                        for idx, g in enumerate(topo["objects"]["countries"]["geometries"])
                        if g["properties"]["name"] not in OMIT_NAMES
                    ],
                }
            },
        },
        "countries": countries,
    }
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")
    print(f"Total mapped: {len(countries)} ({out['counts']['polygons']} polygons + {out['counts']['points']} point markers)")
    print(f"1850 split: RHT={rht_1850} ({rht_1850/len(countries)*100:.1f}%), LHT={lht_1850} ({lht_1850/len(countries)*100:.1f}%), NA={na_1850}")
    print(f"2026 split: RHT={rht_2026} ({rht_2026/len(countries)*100:.1f}%), LHT={lht_2026} ({lht_2026/len(countries)*100:.1f}%), NA={na_2026}")
    print(f"2026 categories: {cat_counts} (total switched={cat_counts['rht_switched']+cat_counts['lht_switched']})")
    print(f"Rail counts: {rail_counts}")
    print(f"Road vs Rail: {compare_counts}")
    print(f"Verification passed: max horizontal segment jump = {max_dx:.1f} px ({max_dx_country})")


if __name__ == "__main__":
    main()
