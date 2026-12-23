"""Bayrak ve ülke adları: GFW'nin ISO3 kodları ve MMSI'nin ilk üç hanesi (MID) için Türkçe adlar."""
from __future__ import annotations

ISO3_AD = {
    "ALB": "Arnavutluk", "ARE": "BAE", "ATG": "Antigua ve Barbuda", "AZE": "Azerbaycan", "BEL": "Belçika",
    "BGR": "Bulgaristan", "BHR": "Bahreyn", "BHS": "Bahamalar", "BLZ": "Belize", "BOL": "Bolivya", "BRB": "Barbados",
    "CHE": "İsviçre", "CHN": "Çin", "CMR": "Kamerun", "COK": "Cook Adaları", "COM": "Komorlar", "CYP": "Güney Kıbrıs (GKRY)", "CYN": "Kuzey Kıbrıs (KKTC)",
    "DEU": "Almanya", "DJI": "Cibuti", "DMA": "Dominika", "DNK": "Danimarka", "DZA": "Cezayir", "EGY": "Mısır",
    "ESP": "İspanya", "FRA": "Fransa", "GAB": "Gabon", "GBR": "Birleşik Krallık", "GEO": "Gürcistan",
    "GIB": "Cebelitarık", "GNB": "Gine-Bissau", "GNQ": "Ekvator Ginesi", "GRC": "Yunanistan", "GUY": "Guyana",
    "HKG": "Hong Kong", "HND": "Honduras", "HRV": "Hırvatistan", "IMN": "Man Adası", "IND": "Hindistan",
    "IRN": "İran", "IRQ": "Irak", "ISR": "İsrail", "ITA": "İtalya", "JAM": "Jamaika", "JOR": "Ürdün",
    "JPN": "Japonya", "KAZ": "Kazakistan", "KHM": "Kamboçya", "KNA": "Saint Kitts ve Nevis", "KOR": "Güney Kore",
    "KWT": "Kuveyt", "LBN": "Lübnan", "LBR": "Liberya", "LBY": "Libya", "LCA": "Saint Lucia", "LUX": "Lüksemburg",
    "MAR": "Fas", "MDA": "Moldova", "MHL": "Marshall Adaları", "MLT": "Malta", "MNE": "Karadağ", "MNG": "Moğolistan",
    "NLD": "Hollanda", "NOR": "Norveç", "OMN": "Umman", "PAK": "Pakistan", "PAN": "Panama", "PLW": "Palau",
    "PRT": "Portekiz", "QAT": "Katar", "ROU": "Romanya", "RUS": "Rusya", "SAU": "Suudi Arabistan", "SGP": "Singapur",
    "SLE": "Sierra Leone", "STP": "São Tomé ve Príncipe", "SVN": "Slovenya", "SWE": "İsveç", "SYR": "Suriye",
    "TGO": "Togo", "TUN": "Tunus", "TUR": "Türkiye", "TUV": "Tuvalu", "TZA": "Tanzanya", "UKR": "Ukrayna",
    "USA": "ABD", "MYS": "Malezya", "VNM": "Vietnam", "URY": "Uruguay", "COL": "Kolombiya", "LKA": "Sri Lanka",
    "ZAF": "Güney Afrika", "BRA": "Brezilya", "ARG": "Arjantin", "MEX": "Meksika", "CAN": "Kanada", "IDN": "Endonezya",
    "THA": "Tayland", "TWN": "Tayvan", "PHL": "Filipinler", "BGD": "Bangladeş", "AUS": "Avustralya", "NGA": "Nijerya",
    "SEN": "Senegal", "CIV": "Fildişi Sahili", "GHA": "Gana", "KEN": "Kenya", "SDN": "Sudan", "YEM": "Yemen",
    "ERI": "Eritre", "FIN": "Finlandiya", "POL": "Polonya", "LVA": "Letonya", "LTU": "Litvanya", "EST": "Estonya",
    "IRL": "İrlanda", "ISL": "İzlanda", "PER": "Peru", "CHL": "Şili", "ECU": "Ekvador", "VEN": "Venezuela",
    "TTO": "Trinidad ve Tobago", "CUB": "Küba", "DOM": "Dominik Cumhuriyeti", "PRI": "Porto Riko", "VCT": "Saint Vincent ve Grenadinler", "VUT": "Vanuatu", "XXX": "X ülkesi", "YYY": "Y ülkesi",
}

# MMSI'nin ilk üç hanesi (Maritime Identification Digits) → ISO3; sık görülen bayraklar
MID_ISO3 = {
    "205": "BEL", "207": "BGR", "209": "CYP", "210": "CYP", "211": "DEU", "212": "CYP", "213": "GEO", "214": "MDA",
    "215": "MLT", "218": "DEU", "219": "DNK", "220": "DNK", "224": "ESP", "225": "ESP", "226": "FRA", "227": "FRA",
    "228": "FRA", "229": "MLT", "232": "GBR", "233": "GBR", "234": "GBR", "235": "GBR", "236": "GIB", "237": "GRC",
    "238": "HRV", "239": "GRC", "240": "GRC", "241": "GRC", "242": "MAR", "244": "NLD", "245": "NLD", "246": "NLD",
    "247": "ITA", "248": "MLT", "249": "MLT", "253": "LUX", "255": "PRT", "256": "MLT", "257": "NOR", "258": "NOR",
    "259": "NOR", "263": "PRT", "264": "ROU", "265": "SWE", "266": "SWE", "271": "TUR", "272": "UKR", "273": "RUS",
    "304": "ATG", "305": "ATG", "308": "BHS", "309": "BHS", "311": "BHS", "312": "BLZ", "314": "BRB", "325": "DMA",
    "334": "HND", "339": "JAM", "341": "KNA", "351": "PAN", "352": "PAN", "353": "PAN", "354": "PAN", "355": "PAN",
    "356": "PAN", "357": "PAN", "370": "PAN", "371": "PAN", "372": "PAN", "373": "PAN", "374": "PAN", "375": "VCT",
    "376": "VCT", "377": "VCT", "403": "SAU", "412": "CHN", "413": "CHN", "414": "CHN", "419": "IND", "422": "IRN",
    "423": "AZE", "428": "ISR", "431": "JPN", "436": "KAZ", "438": "JOR", "440": "KOR", "441": "KOR", "447": "KWT",
    "450": "LBN", "457": "MNG", "461": "OMN", "463": "PAK", "466": "QAT", "468": "SYR", "470": "ARE", "471": "ARE",
    "477": "HKG", "511": "PLW", "515": "KHM", "518": "COK", "538": "MHL", "563": "SGP", "564": "SGP", "565": "SGP",
    "566": "SGP", "572": "TUV", "576": "VUT", "577": "VUT", "605": "DZA", "613": "CMR", "616": "COM", "621": "DJI",
    "622": "EGY", "626": "GAB", "630": "GNB", "631": "GNQ", "636": "LBR", "637": "LBR", "642": "LBY", "667": "SLE",
    "668": "STP", "671": "TGO", "672": "TUN", "674": "TZA", "677": "TZA", "720": "BOL", "750": "GUY",
}


# İngilizce ve Arapça adlar (CLDR, Unicode; birkaç ad kısaltıldı)
ISO3_EN = {
    "ALB": "Albania", "ARE": "UAE", "ARG": "Argentina", "ATG": "Antigua and Barbuda", "AUS": "Australia",
    "AZE": "Azerbaijan", "BEL": "Belgium", "BGD": "Bangladesh", "BGR": "Bulgaria", "BHR": "Bahrain",
    "BHS": "Bahamas", "BLZ": "Belize", "BOL": "Bolivia", "BRA": "Brazil", "BRB": "Barbados", "CAN": "Canada",
    "CHE": "Switzerland", "CHL": "Chile", "CHN": "China", "CIV": "Côte d’Ivoire", "CMR": "Cameroon",
    "COK": "Cook Islands", "COL": "Colombia", "COM": "Comoros", "CUB": "Cuba", "CYP": "Cyprus (south)", "CYN": "Northern Cyprus (TRNC)", "DEU": "Germany",
    "DJI": "Djibouti", "DMA": "Dominica", "DNK": "Denmark", "DOM": "Dominican Republic", "DZA": "Algeria",
    "ECU": "Ecuador", "EGY": "Egypt", "ERI": "Eritrea", "ESP": "Spain", "EST": "Estonia", "FIN": "Finland",
    "FRA": "France", "GAB": "Gabon", "GBR": "United Kingdom", "GEO": "Georgia", "GHA": "Ghana", "GIB": "Gibraltar",
    "GNB": "Guinea-Bissau", "GNQ": "Equatorial Guinea", "GRC": "Greece", "GUY": "Guyana", "HKG": "Hong Kong",
    "HND": "Honduras", "HRV": "Croatia", "IDN": "Indonesia", "IMN": "Isle of Man", "IND": "India", "IRL": "Ireland",
    "IRN": "Iran", "IRQ": "Iraq", "ISL": "Iceland", "ISR": "Israel", "ITA": "Italy", "JAM": "Jamaica",
    "JOR": "Jordan", "JPN": "Japan", "KAZ": "Kazakhstan", "KEN": "Kenya", "KHM": "Cambodia",
    "KNA": "Saint Kitts and Nevis", "KOR": "South Korea", "KWT": "Kuwait", "LBN": "Lebanon", "LBR": "Liberia",
    "LBY": "Libya", "LCA": "Saint Lucia", "LKA": "Sri Lanka", "LTU": "Lithuania", "LUX": "Luxembourg", "LVA": "Latvia",
    "MAR": "Morocco", "MDA": "Moldova", "MEX": "Mexico", "MHL": "Marshall Islands", "MLT": "Malta",
    "MNE": "Montenegro", "MNG": "Mongolia", "MYS": "Malaysia", "NGA": "Nigeria", "NLD": "Netherlands",
    "NOR": "Norway", "OMN": "Oman", "PAK": "Pakistan", "PAN": "Panama", "PER": "Peru", "PHL": "Philippines",
    "PLW": "Palau", "POL": "Poland", "PRI": "Puerto Rico", "PRT": "Portugal", "QAT": "Qatar", "ROU": "Romania",
    "RUS": "Russia", "SAU": "Saudi Arabia", "SDN": "Sudan", "SEN": "Senegal", "SGP": "Singapore",
    "SLE": "Sierra Leone", "STP": "São Tomé and Príncipe", "SVN": "Slovenia", "SWE": "Sweden", "SYR": "Syria",
    "TGO": "Togo", "THA": "Thailand", "TTO": "Trinidad and Tobago", "TUN": "Tunisia", "TUR": "Türkiye",
    "TUV": "Tuvalu", "TWN": "Taiwan", "TZA": "Tanzania", "UKR": "Ukraine", "URY": "Uruguay", "USA": "United States",
    "VCT": "Saint Vincent and the Grenadines", "VEN": "Venezuela", "VNM": "Vietnam", "VUT": "Vanuatu", "YEM": "Yemen",
    "ZAF": "South Africa",
}

ISO3_AR = {
    "ALB": "ألبانيا", "ARE": "الإمارات العربية المتحدة", "ARG": "الأرجنتين", "ATG": "أنتيغوا وبربودا",
    "AUS": "أستراليا", "AZE": "أذربيجان", "BEL": "بلجيكا", "BGD": "بنغلاديش", "BGR": "بلغاريا", "BHR": "البحرين",
    "BHS": "جزر البهاما", "BLZ": "بليز", "BOL": "بوليفيا", "BRA": "البرازيل", "BRB": "بربادوس", "CAN": "كندا",
    "CHE": "سويسرا", "CHL": "تشيلي", "CHN": "الصين", "CIV": "ساحل العاج", "CMR": "الكاميرون", "COK": "جزر كوك",
    "COL": "كولومبيا", "COM": "جزر القمر", "CUB": "كوبا", "CYP": "قبرص (الجنوب)", "CYN": "شمال قبرص", "DEU": "ألمانيا", "DJI": "جيبوتي",
    "DMA": "دومينيكا", "DNK": "الدانمرك", "DOM": "جمهورية الدومينيكان", "DZA": "الجزائر", "ECU": "الإكوادور",
    "EGY": "مصر", "ERI": "إريتريا", "ESP": "إسبانيا", "EST": "إستونيا", "FIN": "فنلندا", "FRA": "فرنسا",
    "GAB": "الغابون", "GBR": "المملكة المتحدة", "GEO": "جورجيا", "GHA": "غانا", "GIB": "جبل طارق",
    "GNB": "غينيا بيساو", "GNQ": "غينيا الاستوائية", "GRC": "اليونان", "GUY": "غيانا", "HKG": "هونغ كونغ",
    "HND": "هندوراس", "HRV": "كرواتيا", "IDN": "إندونيسيا", "IMN": "جزيرة مان", "IND": "الهند", "IRL": "أيرلندا",
    "IRN": "إيران", "IRQ": "العراق", "ISL": "آيسلندا", "ISR": "إسرائيل", "ITA": "إيطاليا", "JAM": "جامايكا",
    "JOR": "الأردن", "JPN": "اليابان", "KAZ": "كازاخستان", "KEN": "كينيا", "KHM": "كمبوديا",
    "KNA": "سانت كيتس ونيفيس", "KOR": "كوريا الجنوبية", "KWT": "الكويت", "LBN": "لبنان", "LBR": "ليبيريا",
    "LBY": "ليبيا", "LCA": "سانت لوسيا", "LKA": "سريلانكا", "LTU": "ليتوانيا", "LUX": "لوكسمبورغ", "LVA": "لاتفيا",
    "MAR": "المغرب", "MDA": "مولدوفا", "MEX": "المكسيك", "MHL": "جزر مارشال", "MLT": "مالطا", "MNE": "الجبل الأسود",
    "MNG": "منغوليا", "MYS": "ماليزيا", "NGA": "نيجيريا", "NLD": "هولندا", "NOR": "النرويج", "OMN": "عُمان",
    "PAK": "باكستان", "PAN": "بنما", "PER": "بيرو", "PHL": "الفلبين", "PLW": "بالاو", "POL": "بولندا",
    "PRI": "بورتوريكو", "PRT": "البرتغال", "QAT": "قطر", "ROU": "رومانيا", "RUS": "روسيا",
    "SAU": "المملكة العربية السعودية", "SDN": "السودان", "SEN": "السنغال", "SGP": "سنغافورة", "SLE": "سيراليون",
    "STP": "ساو تومي وبرينسيبي", "SVN": "سلوفينيا", "SWE": "السويد", "SYR": "سوريا", "TGO": "توغو", "THA": "تايلاند",
    "TTO": "ترينيداد وتوباغو", "TUN": "تونس", "TUR": "تركيا", "TUV": "توفالو", "TWN": "تايوان", "TZA": "تنزانيا",
    "UKR": "أوكرانيا", "URY": "أورغواي", "USA": "الولايات المتحدة", "VCT": "سانت فنسنت وجزر غرينادين",
    "VEN": "فنزويلا", "VNM": "فيتنام", "VUT": "فانواتو", "YEM": "اليمن", "ZAF": "جنوب أفريقيا",
}


def ulke_adi(iso3: str | None, dil: str = "tr") -> str:
    tablo = {"en": ISO3_EN, "ar": ISO3_AR}.get(dil, ISO3_AD)
    return tablo.get(iso3 or "", ISO3_AD.get(iso3 or "", iso3 or ""))


def bayrak(iso3: str | None = None, mmsi=None) -> str:
    """Geminin bayrağı: GFW'nin verdiği ISO3 kodu, yoksa MMSI'nin ilk üç hanesi."""
    if iso3:
        return ulke_adi(iso3)
    s = str(mmsi or "")
    return ulke_adi(MID_ISO3.get(s[:3])) if len(s) == 9 else ""
