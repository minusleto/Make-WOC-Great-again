"""ВВП стран мода на 1988 год для стартового значения woc_econ_gdp (млрд долларов).

Единая мера: ВВП по паритету покупательной способности (ППС), в текущих международных долларах 1988 года. Почему ППС, а не
номинал в долларах по курсу: у плановых и неконвертируемых валют (СССР, Китай, Восточная Европа) курс ничего не значит
(у номинала Россия 1988 года 555 млрд против 5236 у США), а ППС лучше показывает реальный объём производства, который
и должен определять вес страны в игре. У ТДФ ВВП тоже взят по ППС (со слов владельца, самим ТДФ как источник не проверялся).

Классы доказательности по AGENTS.md:
  imf  Внешнее (данные): МВФ, WEO, ВВП по ППС в млн текущих международных долларов, колонка 1988, по таблице
       https://en.wikipedia.org/wiki/List_of_countries_by_past_and_projected_GDP_(PPP) (выгружена 20 декабря 2026,
       издание таблицы «October 2026»). Это перепечатка, не сам файл МВФ: первоисточник не открывался.
  cia  Внешнее (данные): CIA World Factbook 1989/1990 в перепечатке theodora.com, GNP в долларах (для социалистических
       стран оценка ЦРУ близка к ППС, для остальных к номиналу): CZE 158,2 млрд (1988), YUG 154,1 млрд (1988), SOV: в
       издании 1990 года 2659,5 млрд за 1989 год при росте 1,4%, для 1988 года пересчитано делением на 1,014 (Гипотеза).
  wb   Внешнее (данные): Всемирный банк, «GDP (current US$)» 1988, по перепечатке geofactbook.com. Это НОМИНАЛ, для бедных
       стран он занижает ППС примерно вдвое-втрое: заменить, как только появится ряд по ППС.
У тегов, которых нет в таблице, стоит старая заглушка 100 (см. woc_econ_seed_gdp): DDR, KPA, AFG, BRM, YEM и мелкие
территории. Для них нужны данные от владельца.

Соответствие тег -> страна взято из имени файла history/countries (класс WOC): BRD это Бурунди (не ФРГ: ФРГ в моде GER),
CHI это Тайвань (state 524-Taiwan.txt: owner = CHI, класс WOC), PER это Иран, COG это Конго (Заир), RCG Республика Конго,
VOL Верхняя Вольта (Буркина-Фасо), DAH Дахомея (Бенин), SIA Таиланд, SNG Сингапур, VIN Вьетнам, TZN Танзания. Верность
соответствия COG не подтверждена (Гипотеза).
"""

# тег: (млрд, источник, страна)
GDP_1988 = {
    "ALB": (9.263, "imf", "Albania"), "ALG": (136.148, "imf", "Algeria"), "ANG": (22.006, "imf", "Angola"),
    "ARG": (271.340, "imf", "Argentina"), "AST": (277.507, "imf", "Australia"), "AUS": (144.923, "imf", "Austria"),
    "BAH": (4.832, "imf", "Bahamas"), "BAN": (95.588, "imf", "Bangladesh"), "BEL": (183.698, "imf", "Belgium"),
    "BHR": (11.626, "imf", "Bahrain"), "BHU": (0.747, "imf", "Bhutan"), "BLZ": (0.510, "imf", "Belize"),
    "BOL": (19.598, "imf", "Bolivia"), "BOT": (6.631, "imf", "Botswana"), "BRA": (864.942, "imf", "Brazil"),
    "BRD": (3.162, "imf", "Burundi"), "BRN": (10.447, "imf", "Brunei"), "BUL": (84.860, "imf", "Bulgaria"),
    "CAM": (5.492, "imf", "Cambodia"), "CAN": (513.134, "imf", "Canada"), "CAR": (2.946, "imf", "Central African Republic"),
    "CHA": (4.619, "imf", "Chad"), "CHI": (157.227, "imf", "Taiwan"), "CHL": (63.176, "imf", "Chile"),
    "CMR": (23.439, "imf", "Cameroon"), "COG": (37.892, "imf", "DR Congo"), "COL": (140.311, "imf", "Colombia"),
    "COS": (15.599, "imf", "Costa Rica"), "CYP": (6.827, "imf", "Cyprus"), "DAH": (5.834, "imf", "Benin"),
    "DEN": (107.938, "imf", "Denmark"), "DOM": (25.226, "imf", "Dominican Republic"), "ECU": (41.288, "imf", "Ecuador"),
    "EGY": (193.515, "imf", "Egypt"), "ELS": (14.938, "imf", "El Salvador"), "ENG": (944.096, "imf", "United Kingdom"),
    "EQG": (0.162, "imf", "Equatorial Guinea"), "ESW": (1.940, "imf", "Eswatini"), "ETH": (19.714, "imf", "Ethiopia"),
    "FIJ": (2.865, "imf", "Fiji"), "FIN": (85.819, "imf", "Finland"), "FRA": (986.702, "imf", "France"),
    "GAB": (8.056, "imf", "Gabon"), "GAM": (1.156, "imf", "Gambia"), "GER": (1472.289, "imf", "Germany (West)"),
    "GHA": (18.586, "imf", "Ghana"), "GNA": (8.010, "imf", "Guinea"), "GNB": (0.907, "imf", "Guinea-Bissau"),
    "GRE": (130.385, "imf", "Greece"), "GUA": (31.701, "imf", "Guatemala"), "GYA": (2.172, "imf", "Guyana"),
    "HAI": (13.977, "imf", "Haiti"), "HOL": (278.188, "imf", "Netherlands"), "HON": (10.584, "imf", "Honduras"),
    "HUN": (108.706, "imf", "Hungary"), "ICE": (5.130, "imf", "Iceland"), "INS": (357.737, "imf", "Indonesia"),
    "IRE": (45.483, "imf", "Ireland"), "ISR": (55.595, "imf", "Israel"), "ITA": (1087.383, "imf", "Italy"),
    "IVO": (30.722, "imf", "Ivory Coast"), "JAM": (11.655, "imf", "Jamaica"), "JAP": (2064.983, "imf", "Japan"),
    "JOR": (19.117, "imf", "Jordan"), "KEN": (42.730, "imf", "Kenya"), "KOR": (261.055, "imf", "South Korea"),
    "KUW": (35.326, "imf", "Kuwait"), "LAO": (3.930, "imf", "Laos"), "LBA": (58.040, "imf", "Libya"),
    "LEB": (33.871, "imf", "Lebanon"), "LES": (1.163, "imf", "Lesotho"), "LUX": (12.610, "imf", "Luxembourg"),
    "MAD": (11.266, "imf", "Madagascar"), "MAL": (89.051, "imf", "Malaysia"), "MEX": (674.742, "imf", "Mexico"),
    "MLD": (0.931, "imf", "Maldives"), "MLI": (9.020, "imf", "Mali"), "MLT": (3.422, "imf", "Malta"),
    "MLW": (4.388, "imf", "Malawi"), "MON": (5.959, "imf", "Mongolia"), "MOR": (54.905, "imf", "Morocco"),
    "MZB": (3.024, "imf", "Mozambique"), "NEP": (15.607, "imf", "Nepal"), "NGR": (5.133, "imf", "Niger"),
    "NIC": (8.178, "imf", "Nicaragua"), "NOR": (95.562, "imf", "Norway"), "NZL": (50.870, "imf", "New Zealand"),
    "OMA": (25.891, "imf", "Oman"), "PAK": (172.850, "imf", "Pakistan"), "PAN": (12.835, "imf", "Panama"),
    "PAR": (18.315, "imf", "Paraguay"), "PER": (248.143, "imf", "Iran"), "PHI": (128.885, "imf", "Philippines"),
    "PNG": (5.369, "imf", "Papua New Guinea"), "POL": (247.350, "imf", "Poland"), "POR": (111.655, "imf", "Portugal"),
    "PRC": (855.225, "imf", "China"), "PRU": (80.943, "imf", "Peru"), "QAT": (17.695, "imf", "Qatar"),
    "RCG": (5.571, "imf", "Republic of the Congo"), "ROM": (199.159, "imf", "Romania"), "RWA": (3.906, "imf", "Rwanda"),
    "SAF": (223.799, "imf", "South Africa"), "SAM": (0.288, "imf", "Samoa"), "SAU": (318.392, "imf", "Saudi Arabia"),
    "SEN": (10.093, "imf", "Senegal"), "SIA": (180.604, "imf", "Thailand"), "SIE": (6.798, "imf", "Sierra Leone"),
    "SNG": (52.062, "imf", "Singapore"), "SOL": (0.327, "imf", "Solomon Islands"), "SPR": (538.787, "imf", "Spain"),
    "SRL": (32.929, "imf", "Sri Lanka"), "SUD": (35.929, "imf", "Sudan"), "SUR": (3.055, "imf", "Suriname"),
    "SWE": (157.335, "imf", "Sweden"), "SWI": (196.199, "imf", "Switzerland"), "SYR": (32.594, "imf", "Syria"),
    "TOG": (3.954, "imf", "Togo"), "TRI": (7.093, "imf", "Trinidad and Tobago"), "TUN": (24.080, "imf", "Tunisia"),
    "TUR": (340.688, "imf", "Turkey"), "TZN": (16.791, "imf", "Tanzania"), "UAE": (71.751, "imf", "United Arab Emirates"),
    "UGA": (8.256, "imf", "Uganda"), "URG": (19.407, "imf", "Uruguay"), "USA": (5236.425, "imf", "United States"),
    "VEN": (189.754, "imf", "Venezuela"), "VIN": (68.642, "imf", "Vietnam"), "VOL": (5.030, "imf", "Burkina Faso"),
    "ZAM": (11.114, "imf", "Zambia"),
    # оценки ЦРУ (World Factbook, GNP в долларах)
    "CZE": (158.2, "cia", "Czechoslovakia"), "YUG": (154.1, "cia", "Yugoslavia"), "SOV": (2623.0, "cia", "Soviet Union"),
    # номинал Всемирного банка (занижает ППС)
    "CUB": (27.459, "wb", "Cuba"), "IRQ": (62.685, "wb", "Iraq"), "NGA": (49.648, "wb", "Nigeria"),
    "ZIM": (7.819, "wb", "Zimbabwe"), "DJI": (0.396, "wb", "Djibouti"), "LIB": (1.038, "wb", "Liberia"),
    "SOM": (1.052, "wb", "Somalia"), "MRT": (1.415, "wb", "Mauritania"), "FSM": (0.125, "wb", "Micronesia"),
    "TAH": (2.723, "wb", "French Polynesia"),
}

# реальные страны 1988 года, для которых нет ряда: остаётся заглушка 100 (нужны данные от владельца)
GDP_MISSING = {"DDR": "East Germany", "KPA": "North Korea", "AFG": "Afghanistan", "BRM": "Burma", "YEM": "Yemen"}

GDP_STUB = 100              # старая заглушка для остальных тегов (мелкие территории, вымышленные государства)
GDP_FLOOR = 1               # меньше миллиарда в переменную не кладём: точность переменной около трёх знаков
