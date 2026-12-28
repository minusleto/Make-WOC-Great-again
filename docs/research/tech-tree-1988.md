# Дерево технологий 1965–1995: пехота, артиллерия, ПВО, ПТРК, инженеры, электроника

WOC: ветка `combat/1988`, коммит `ea0b31c2`, пути от корня. `TDF:` — от `mdredux/` репозитория TDF (`992b572`). Задача B2 к issue #17, код мода не менялся.

**Теги стран.** В задании названы WGR, DDR и CHI, но эти теги не владеют нужными регионами: на карте ФРГ — `GER`, ГДР — `PRE`, КНР — `PRC`, а `CHI` — Тайвань (`docs/combat-1988.md:69`, `history/states`). Ниже «ФРГ», «ГДР», «Кит.» — это `GER`, `PRE`, `PRC`.

**Мод не запускался.** Ссылки и строки получены разбором файлов. Всё о поведении игры и всё, что взято не из файлов, помечено словом «гипотеза».

## 1. Что сейчас в WOC

`common/technologies` заменён целиком (`descriptor.mod`, `replace_path="common/technologies"`). Всего 467 технологий:

| Файл | Технологий | Годы | Папка |
|---|---|---|---|
| `MTG_naval.txt` | 54 | 1922–1944 | mtgnavalfolder |
| `MTG_naval_Support.txt` | 43 | 1922–1944 | mtgnavalsupportfolder |
| `NSB_armor.txt` | 29 | 1918–1945 | nsb_armour_folder |
| `air_techs.txt` | 42 | 1933–1950 | air_techs_folder |
| `armor.txt` | 50 | 1918–1945 | armour_folder |
| `artillery.txt` | 33 | 1936–1995 | artillery_folder |
| `bba_air_techs.txt` | 43 | 1922–1950 | bba_air_techs_folder |
| `electronic_mechanical_engineering.txt` | 42 | 1936–1946 | electronics_folder |
| `industry.txt` | 43 | 1936–1943 | industry_folder |
| `infantry.txt` | 49 | 1960–2017 | infantry_folder |
| `naval.txt` | 33 | 1922–1944 | naval_folder |
| `special_projects_tech.txt` | 6 | 1936–1950 | — |

Танковые, авиационные и морские ветки здесь не разбираются.

### 1.1. Пехота (`common/technologies/infantry.txt`)

Пять цепочек: стрелковое оружие, мотопехота, защита, поддержка, десант. Уже «современные» годы, но часть уходит за 1995.

| ID | Строка | Год | Открывает | Ведёт к |
|---|---|---|---|---|
| `infantry_weapons` | 17 | 1960 | infantry_equipment_0; подразделения: infantry, militia, irregular_infantry; модулей: 3 | extended_magazine, stamped_receivers, muzzle_compensator |
| `extended_magazine` | 65 | 1965 | модификаторы | infantry_weapons1 |
| `stamped_receivers` | 101 | 1962 | модификаторы | — |
| `muzzle_compensator` | 133 | 1962 | модификаторы | — |
| `infantry_weapons1` | 165 | 1978 | infantry_equipment_1 | low_impulse_cartridge, chrome_plating, optics_mount |
| `low_impulse_cartridge` | 210 | 1980 | модификаторы | infantry_weapons2 |
| `chrome_plating` | 247 | 1978 | модификаторы | — |
| `optics_mount` | 279 | 1978 | модификаторы | — |
| `infantry_weapons2` | 313 | 1986 | infantry_equipment_2 | adjustable_diopters, underbarrel_grenade_launcher, muzzle_brake_compensator |
| `adjustable_diopters` | 368 | 1990 | модификаторы | infantry_weapons3 |
| `underbarrel_grenade_launcher` | 405 | 1988 | модификаторы | — |
| `muzzle_brake_compensator` | 436 | 1988 | модификаторы | — |
| `infantry_weapons3` | 468 | 1995 | infantry_equipment_3 | modular_design, polymer_buttstock, collimator_sights |
| `modular_design` | 522 | 2000 | модификаторы | infantry_weapons4 |
| `polymer_buttstock` | 559 | 1998 | модификаторы | — |
| `collimator_sights` | 591 | 1998 | модификаторы | — |
| `infantry_weapons4` | 631 | 2005 | infantry_equipment_4 | improved_magazines, standard_picatinny_rails, laser_and_tactical_flashlight |
| `improved_magazines` | 685 | 2010 | модификаторы | infantry_weapons5 |
| `standard_picatinny_rails` | 722 | 2007 | модификаторы | — |
| `laser_and_tactical_flashlight` | 754 | 2007 | модификаторы | — |
| `infantry_weapons5` | 788 | 2012 | infantry_equipment_5 | advanced_sight, tactical_silencer, ergonomics_both_hands |
| `advanced_sight` | 843 | 2015 | модификаторы | — |
| `ergonomics_both_hands` | 877 | 2015 | модификаторы | — |
| `tactical_silencer` | 931 | 2015 | модификаторы | — |
| `motorised_infantry` | 963 | 1962 | mechanized_equipment_1, ifv_equipment_1, mbt_equipment_1, mbt_chassis_1, afv_equipment_1 +1; подразделения: motorized, mechanized, armored_infantry, mot_anti_tank_brigade +3; модулей: 14 | motorised_infantry1 |
| `motorised_infantry1` | 1055 | 1976 | mechanized_equipment_2, ifv_equipment_2, mbt_equipment_2, mbt_chassis_2, afv_equipment_2 +1; модулей: 10 | motorised_infantry2 |
| `motorised_infantry2` | 1140 | 1989 | mechanized_equipment_3, ifv_equipment_3, mbt_equipment_3, mbt_chassis_3, afv_equipment_3 +1; модулей: 7 | motorised_infantry3 |
| `motorised_infantry3` | 1217 | 2001 | mechanized_equipment_4, ifv_equipment_4, mbt_equipment_4, mbt_chassis_4, afv_equipment_4 +1; модулей: 8 | motorised_infantry4 |
| `motorised_infantry4` | 1296 | 2011 | motorized_equipment_4 | — |
| `protection_1` | 1347 | 1965 | модификаторы | protection_2 |
| `protection_2` | 1384 | 1980 | модификаторы | protection_3 |
| `protection_3` | 1421 | 1990 | модификаторы | protection_4 |
| `protection_4` | 1458 | 2000 | модификаторы | protection_5 |
| `protection_5` | 1495 | 2010 | модификаторы | protection_6 |
| `protection_6` | 1532 | 2015 | модификаторы | — |
| `tech_support` | 1565 | 1962 | support_equipment_0; подразделения: engineer, recon, mot_recon, armored_car_recon +13 | tech_support1 |
| `tech_support1` | 1635 | 1975 | support_equipment_1 | tech_support2 |
| `tech_support2` | 1676 | 1987 | support_equipment_2 | tech_support3 |
| `tech_support3` | 1717 | 1999 | support_equipment_3 | tech_support4 |
| `tech_support4` | 1758 | 2008 | support_equipment_4 | tech_support5 |
| `tech_support5` | 1799 | 2017 | support_equipment_5 | — |
| `paratroopers` | 1836 | 1960 | подразделения: paratrooper, marine, mountaineers, hq_paratrooper | paratroopers2 |
| `paratroopers2` | 1926 | 1965 | модификаторы | paratroopers3, paratroopers4 |
| `paratroopers3` | 1979 | 1980 | модификаторы | paratroopers5 |
| `paratroopers4` | 2021 | 1980 | модификаторы | paratroopers5 |
| `paratroopers5` | 2062 | 1986 | модификаторы | paratroopers6 |
| `paratroopers6` | 2103 | 1995 | модификаторы | paratroopers7 |
| `paratroopers7` | 2144 | 2005 | модификаторы | paratroopers8 |
| `paratroopers8` | 2185 | 2012 | модификаторы | — |

- `motorised_infantry…3` открывают сразу БТР, БМП, танки, ББМ и грузовики (963–1217) — временное решение (`docs/combat-1988.md:75`). С поколения 1 по 4 они же выдают проекты танков (`woc_mbt_design_*`).
- `tech_support` (1565) открывает разом все роты поддержки, включая `engineer`; отдельной инженерной ветки нет.

### 1.2. Артиллерия, РСЗО, ПВО, ПТРК (`common/technologies/artillery.txt`)

| ID | Строка | Год | Открывает | Ведёт к |
|---|---|---|---|---|
| `gw_artillery` | 6 | — | artillery_equipment_1; подразделения: field_guns; модулей: 3 | interwar_artillery, interwar_antitank, interwar_antiair |
| `interwar_artillery` | 88 | 1970 | модулей: 2 | artillery1 |
| `artillery1` | 161 | 1975 | artillery_equipment_2; модулей: 4 | artillery2, sp_artillery_rocket_assisted_projectiles_tech, sp_artillery_purpose_built_gun_motor_carriages_tech |
| `artillery2` | 229 | 1978 | модификаторы | artillery3, rocket_artillery |
| `artillery3` | 290 | 1982 | модулей: 1 | artillery4 |
| `artillery4` | 344 | 1985 | artillery_equipment_3; модулей: 1 | artillery5 |
| `artillery5` | 399 | 1995 | artillery_equipment_4; модулей: 2 | — |
| `mountain_gun` | 458 | — | модификаторы | — |
| `rocket_artillery` | 482 | 1978 | rocket_artillery_equipment_1; модулей: 3 | rocket_artillery2 |
| `rocket_artillery2` | 534 | 1982 | rocket_artillery_equipment_2 | rocket_artillery3 |
| `rocket_artillery3` | 577 | 1985 | rocket_artillery_equipment_3 | rocket_artillery4 |
| `rocket_artillery4` | 619 | 1995 | rocket_artillery_equipment_4; модулей: 1 | — |
| `interwar_antiair` | 655 | 1970 | anti_air_equipment_1; подразделения: anti_air_battery; постройки: anti_air_building; модулей: 5 | antiair1 |
| `antiair1` | 736 | 1975 | модификаторы | antiair2 |
| `antiair2` | 794 | 1978 | anti_air_equipment_2; модулей: 4 | antiair3, sp_shock_hardening_techniques |
| `antiair3` | 855 | 1982 | модулей: 1 | antiair4 |
| `antiair4` | 917 | 1985 | anti_air_equipment_3 | antiair5 |
| `antiair5` | 979 | 1995 | anti_air_equipment_4; модулей: 5 | — |
| `interwar_antitank` | 1031 | 1970 | anti_tank_equipment_1; подразделения: anti_tank_battery; модулей: 4 | antitank1 |
| `antitank1` | 1143 | 1975 | модулей: 2 | antitank2 |
| `antitank2` | 1215 | 1978 | anti_tank_equipment_2; модулей: 2 | antitank3 |
| `antitank3` | 1296 | 1982 | модулей: 1 | antitank4, sp_advance_sabot_shells |
| `antitank4` | 1383 | 1985 | anti_tank_equipment_3; модулей: 1 | antitank5 |
| `antitank5` | 1458 | 1995 | anti_tank_equipment_4; модулей: 4 | — |
| `SWE_bofors_antitank_gun` | 1529 | — | модификаторы | — |
| `sp_artillery_rocket_assisted_projectiles_tech` | 1581 | 1940 | модификаторы | — |
| `sp_artillery_purpose_built_gun_motor_carriages_tech` | 1634 | 1940 | модификаторы | — |
| `sp_shock_hardening_techniques` | 1687 | 1941 | модификаторы | sp_variable_time_fuze_shells |
| `sp_variable_time_fuze_shells` | 1725 | 1942 | модификаторы | — |
| `the_thunder_at_our_gates_artillery` | 1769 | — | модификаторы | — |
| `sp_land_large_caliber_kinetic_energy_sabot_gd_tech` | 1781 | 1936 | модификаторы | — |
| `sp_land_large_caliber_kinetic_energy_sabot_no_gd_tech` | 1836 | 1936 | модификаторы | — |
| `sp_advance_sabot_shells` | 1878 | 1942 | модификаторы | — |

Годы техники (`common/units/equipment/{artillery,anti_air,anti_tank}.txt`, поле `year`) не везде совпадают с годами технологий:

| Техника | Год техники | Технология и её год |
|---|---|---|
| `rocket_artillery_equipment_1` (`artillery.txt:144`) | 1965 | `rocket_artillery`, 1978 |
| `rocket_artillery_equipment_2` (152) | 1975 | `rocket_artillery2`, 1982 |
| `anti_air_equipment_2` (`anti_air.txt:50`) | 1975 | `antiair2`, 1978 |
| `anti_tank_equipment_2` (`anti_tank.txt:279`) | 1975 | `antitank2`, 1978 |
| `*_equipment_1` артиллерии, ПВО, ПТРК (42, 42, 248) | 1965 | `gw_artillery` без года; `interwar_antiair`, `interwar_antitank` — 1970 |

`anti_tank.txt:43–176` содержит `Anti_tank_0…4`, которые ни одна технология не открывает.

### 1.3. Электроника (`common/technologies/electronic_mechanical_engineering.txt`)

Годы 1936–1946. В этой же папке лежат форты, ракеты, реактивные двигатели и атомная ветка.

| ID | Строка | Год | Открывает | Ведёт к |
|---|---|---|---|---|
| `electronic_mechanical_engineering` | 16 | 1936 | модулей: 1 | radio, mechanical_computing, cavity_magnatron |
| `radio` | 74 | — | модулей: 3 | improved_radio |
| `improved_radio` | 122 | 1938 | модулей: 3 | advanced_radio |
| `advanced_radio` | 170 | 1941 | модулей: 2 | — |
| `radio_detection` | 214 | — | постройки: radar_station | cavity_magnatron |
| `cavity_magnatron` | 252 | 1938 | постройки: radar_station; модулей: 1 | centimetric_radar |
| `centimetric_radar` | 369 | 1940 | постройки: radar_station; модулей: 2 | phased_array |
| `phased_array` | 425 | 1941 | постройки: radar_station; модулей: 2 | monopulse_radar |
| `monopulse_radar` | 481 | 1942 | постройки: radar_station; модулей: 2 | — |
| `mechanical_computing` | 528 | — | модулей: 1 | computing_machine, basic_fire_control_system |
| `computing_machine` | 565 | 1938 | модификаторы | improved_computing_machine, basic_encryption, basic_decryption, improved_fire_control_system |
| `improved_computing_machine` | 617 | 1940 | модулей: 2 | advanced_computing_machine, improved_encryption, improved_decryption, advanced_fire_control_system |
| `advanced_computing_machine` | 679 | 1942 | модификаторы | advanced_encryption, advanced_decryption |
| `basic_encryption` | 724 | 1938 | модификаторы | — |
| `improved_encryption` | 767 | 1940 | модификаторы | — |
| `advanced_encryption` | 810 | 1942 | модификаторы | — |
| `basic_decryption` | 853 | 1938 | модификаторы | — |
| `improved_decryption` | 892 | 1940 | модификаторы | — |
| `advanced_decryption` | 931 | 1942 | модификаторы | — |
| `basic_fire_control_system` | 970 | — | модулей: 1 | — |
| `improved_fire_control_system` | 1013 | — | модулей: 1 | — |
| `advanced_fire_control_system` | 1054 | — | модулей: 1 | — |
| `basic_fortification_tech` | 1097 | 1936 | модификаторы | coastal_fort_tech_1, land_fort_tech_1 |
| `land_fort_tech_1` | 1141 | 1938 | модулей: 1 | land_fort_tech_2 |
| `land_fort_tech_2` | 1172 | 1940 | модификаторы | — |
| `coastal_fort_tech_1` | 1195 | 1936 | модификаторы | coastal_fort_tech_2 |
| `coastal_fort_tech_2` | 1223 | 1940 | модификаторы | — |
| `experimental_rockets` | 1257 | 1942 | постройки: rocket_site | sp_rockets_improved_guidance, sp_rockets_rocket_bomber, sp_rockets_dual_chamber_rocket_engine_1 |
| `rocket_engines` | 1320 | 1944 | rocket_interceptor_equipment_1; модулей: 1 | — |
| `sp_rockets_improved_guidance` | 1379 | 1943 | модулей: 1 | — |
| `sp_rockets_rocket_bomber` | 1435 | 1944 | модулей: 1 | sp_rockets_improved_rocket_bomber |
| `sp_rockets_improved_rocket_bomber` | 1475 | 1945 | модулей: 1 | — |
| `improved_rocket_engines` | 1507 | 1945 | rocket_interceptor_equipment_2; модулей: 1 | — |
| `advanced_rocket_engines` | 1562 | 1946 | rocket_interceptor_equipment_3; модулей: 2 | — |
| `jet_engines` | 1610 | 1944 | модулей: 6 | — |
| `atomic_research` | 1653 | 1940 | модификаторы | — |
| `nuclear_reactor` | 1752 | 1943 | постройки: nuclear_reactor | — |
| `nuclear_reactor_heavy_water` | 1789 | 1943 | постройки: nuclear_reactor_heavy_water | — |
| `nukes` | 1822 | 1945 | модификаторы | — |
| `lar_decryption_bonus_tech` | 1845 | 1944 | модификаторы | — |
| `sp_rockets_dual_chamber_rocket_engine_1` | 1871 | 1944 | rocket_interceptor_equipment_2; модулей: 1 | sp_rockets_dual_chamber_rocket_engine_2 |
| `sp_rockets_dual_chamber_rocket_engine_2` | 1916 | 1946 | rocket_interceptor_equipment_3; модулей: 1 | — |

Важные условия:

- радары (`radio_detection`:214, `cavity_magnatron`:252) открываются только через особый проект `sp:sp_air_radar`;
- шифрование и дешифровка (724, 853 и далее) доступны только **без** La Resistance;
- управление огнём (970) — только с Man the Guns;
- радио, вычислители, реактивные двигатели открывают модули самолётов, кораблей и старых танков.

### 1.4. Что страны получают на старте

Технологии выдаются только в `history/countries`, без условий по DLC. Из 368 файлов 356 получают одинаковый набор из 8: `artillery1`, `gw_artillery`, `infantry_weapons`, `infantry_weapons1`, `infantry_weapons2`, `interwar_antitank`, `interwar_artillery`, `motorised_infantry`.

Прежние наборы остались и у `WGR`, `DDR`, `CHI` (33, 29 и 29 технологий), хотя девяткой теперь считаются `GER`, `PRE`, `PRC`.

Девять стран (ячейка — старшая технология цепочки и строка в файле страны; предыдущие тоже выданы):

| Линия | СССР | США | ФРГ | ГДР | Брит. | Фр. | Пол. | ЧССР | Кит. |
|---|---|---|---|---|---|---|---|---|---|
| Стрелковое | `infantry_weapons2`:46 | `infantry_weapons2`:32 | `infantry_weapons2`:39 | `infantry_weapons2`:59 | `infantry_weapons2`:26 | `infantry_weapons2`:40 | `infantry_weapons2`:64 | `infantry_weapons2`:32 | `infantry_weapons2`:25 |
| Защита | `protection_2`:59 | `protection_2`:43 | `protection_2`:50 | `protection_2`:70 | `protection_2`:37 | `protection_2`:51 | `protection_2`:75 | `protection_2`:43 | `protection_2`:36 |
| Мотопехота | `motorised_infantry2`:60 | `motorised_infantry2`:46 | `motorised_infantry2`:53 | `motorised_infantry1`:72 | `motorised_infantry2`:40 | `motorised_infantry1`:53 | `motorised_infantry1`:77 | `motorised_infantry1`:45 | `motorised_infantry1`:38 |
| Поддержка | `tech_support2`:57 | `tech_support2`:41 | `tech_support2`:48 | `tech_support2`:68 | `tech_support2`:35 | `tech_support2`:49 | `tech_support2`:73 | `tech_support2`:41 | `tech_support2`:34 |
| Десант | — | — | — | — | — | — | — | — | — |
| Артиллерия | `artillery4`:66 | `artillery4`:52 | `artillery4`:59 | `artillery1`:75 | `artillery4`:46 | `artillery1`:56 | `artillery1`:80 | `artillery1`:48 | `artillery1`:41 |
| РСЗО | `rocket_artillery2`:68 | `rocket_artillery3`:55 | `rocket_artillery2`:61 | `rocket_artillery2`:77 | — | — | `rocket_artillery2`:82 | `rocket_artillery2`:50 | `rocket_artillery2`:43 |
| ПВО | `antiair2`:71 | `antiair4`:60 | `antiair2`:64 | `antiair2`:80 | `antiair4`:51 | `interwar_antiair`:57 | `antiair2`:85 | `antiair2`:53 | `antiair2`:46 |
| ПТРК | `antitank4`:76 | `antitank4`:65 | `antitank4`:69 | `antitank4`:85 | `antitank4`:56 | `antitank4`:62 | `antitank2`:88 | `antitank4`:58 | `antitank4`:51 |
| Электроника | — | — | — | — | — | — | — | — | — |

Файлы: SOV — `history/countries/SOV - Soviet union.txt`; USA — `history/countries/USA - USA.txt`; GER — `history/countries/GER - Germany.txt`; PRE — `history/countries/PRE - Prussia.txt`; ENG — `history/countries/ENG - Britain.txt`; FRA — `history/countries/FRA - France.txt`; POL — `history/countries/POL - Poland.txt`; CZE — `history/countries/CZE - Czechoslovakia.txt`; PRC — `history/countries/PRC - ComChina.txt`.

- Ни одна страна не получает электронику, форты и `paratroopers`. При этом на карте есть 14 построек `anti_air_building` и 5 `radar_station` (`history/states`).
- Наборы совпадают с таблицей поколений `docs/combat-1988.md:40–50`.

## 2. Как это устроено в TDF

| Тема | TDF | WOC |
|---|---|---|
| Шаг поколений | ровно 10 лет: `infantry_weapons` 1965 → 1975 → 1985 → 1995 → … 2035 (`TDF:common/technologies/infantry.txt:34–311`) | 1960/1978/1986/1995/2005/2012 |
| Открытие батальонов | первая стрелковая технология открывает почти все батальоны (там же, 34) | батальоны разнесены по цепочкам |
| Машины пехоты | отдельная цепочка `util_vehicle_0…7` (345–626); бронетехника в `armor.txt`/`NSB_armor.txt` | всё в `motorised_infantry*` |
| Между поколениями | узлы-улучшения без своей техники: `Arty_upgrade_1` 1980 (`TDF:common/technologies/artillery.txt:235`), `AA_upgrade_1` (`anti_air.txt:216`), `AT_upgrade_1` (`anti_tank.txt:88`) | `antiair1`, `antitank1` и т. п. играют ту же роль |
| ПТРК | две параллельные линии, лёгкая и тяжёлая (`anti_tank.txt:20, 52`) | одна |
| ПВО | `Anti_Air_0…4` через 20 лет + улучшения (`anti_air.txt:20–216`) | поколения через 10 лет |
| Инженеры | `combat_eng_equipment` 1965 (`infantry.txt:674`), `cross_river_equipment` (901) | только `tech_support` |
| Ночные приборы, связь, защита | `night_vision_1…4` (705–799), `command_control_equipment*` (934–1151), `body_armor_*` (1627–1784), `camouflage*` (1923–2090) | `protection_*` |
| Электроника | `engineering.txt`: `computing1` 1965 … `computing6`, шифрование на каждом шаге (1056–1733), `radar`/`internet*` (1762–2612) | ветка 1936–1946 |
| Старт | в `TDF:history/countries/SOV - Russia.txt:3` датированный блок 2000.1.1 (гипотеза: мод рассчитан на 2000), поэтому стартовые наборы для 1988 брать нельзя | 1988 |

Из TDF стоит взять шаг в 10 лет, отдельные инженерную и ночную линии. Переносить файлы целиком не стоит: у TDF свои ID подразделений и техники.

## 3. Предлагаемое дерево

### 3.1. Принцип

- **Существующие ID сохранить**, менять годы, названия и связи. Восемь базовых ID прописаны во всех 368 файлах стран (раздел 4.2).
- Одно поколение техники = одна технология с тем же годом (1965, 1975, 1985, 1995). Промежуточные узлы дают только модификаторы.
- Новые ID — с префиксом `woc_`.

В таблицах «связи» — от какой технологии идти.

### 3.2. Пехота

| ID | Год: сейчас → надо | Открывает | Связи (родитель) |
|---|---|---|---|
| `infantry_weapons` | 1960 → 1965 | `infantry_equipment_0`, `infantry`, `militia` | корень |
| `stamped_receivers`, `muzzle_compensator` | 1962 → 1965 | модификаторы | `infantry_weapons` |
| `extended_magazine` | 1965 → 1970 | модификаторы | `infantry_weapons` |
| `infantry_weapons1` | 1978 → 1975 | `infantry_equipment_1` | `extended_magazine` |
| `low_impulse_cartridge` | 1980 → 1975 | модификаторы | `infantry_weapons1` |
| `chrome_plating`, `optics_mount` | 1978 → 1980 | модификаторы | `infantry_weapons1` |
| `infantry_weapons2` | 1986 → 1985 | `infantry_equipment_2` | `low_impulse_cartridge` |
| `adjustable_diopters` | 1990 | модификаторы | `infantry_weapons2` |
| `underbarrel_grenade_launcher`, `muzzle_brake_compensator` | 1988 | модификаторы | `infantry_weapons2` |
| `infantry_weapons3` | 1995 | `infantry_equipment_3` | `adjustable_diopters` |
| `protection_1…4` | 1965/80/90/2000 → 1965/75/85/95 | модификаторы | цепочка как есть |
| `motorised_infantry…3` | 1962/76/89/2001 → 1965/75/85/95 | поколения БТР, БМП, грузовиков; танки и ББМ — пока не появится ветка брони | цепочка как есть |
| `paratroopers`, `2`, `3`, `4`, `5`, `6` | 1960/65/80/80/86/95 → 1965/70/80/80/85/95 | `paratrooper`, `marine`, `mountaineers`, `hq_paratrooper` | как есть |
| `woc_night_vision_1…4` (новые) | 1965/75/85/95 | бонус ночного боя (`land_night_attack`, уже используется в `infantry.txt:754`) | 1 — от `infantry_weapons`, далее цепочкой |

Удалить: `infantry_weapons4/5` и их подузлы, `modular_design`, `polymer_buttstock`, `collimator_sights` (2000/1998), `protection_5/6`, `motorised_infantry4`, `paratroopers7/8`.

Вынос танков из `motorised_infantry*` делать **только вместе** с веткой брони, иначе танки нечем открыть. Ветка брони в эту задачу не входит.

### 3.3. Артиллерия и РСЗО

| ID | Год: сейчас → надо | Открывает | Связи (родитель) |
|---|---|---|---|
| `gw_artillery` | — → 1965 | `artillery_equipment_1`, `field_guns` | корень |
| `interwar_artillery` | 1970 | модули, модификаторы | `gw_artillery` |
| `artillery1` | 1975 | `artillery_equipment_2` | `interwar_artillery` |
| `artillery2`, `artillery3` | 1978, 1982 → 1980, 1982 | модификаторы | цепочка |
| `artillery4` | 1985 | `artillery_equipment_3` | `artillery3` |
| `artillery5` | 1995 | `artillery_equipment_4` | `artillery4` |
| `rocket_artillery` | 1978 → 1965 | `rocket_artillery_equipment_1` | **перенести** с `artillery2` (229) на `gw_artillery` (6) |
| `rocket_artillery2` | 1982 → 1975 | `rocket_artillery_equipment_2` | `rocket_artillery` |
| `rocket_artillery3`, `4` | 1985, 1995 | поколения 3, 4 | цепочка |

### 3.4. ПВО и ПТРК

| ID | Год: сейчас → надо | Открывает | Связи |
|---|---|---|---|
| `interwar_antiair` | 1970 → 1965 | `anti_air_equipment_1`, `anti_air_battery`, `anti_air_building` | `gw_artillery` |
| `antiair1` | 1975 → 1970 | модификаторы | цепочка |
| `antiair2` | 1978 → 1975 | `anti_air_equipment_2` | |
| `antiair3` | 1982 → 1980 | модификаторы | |
| `antiair4`, `antiair5` | 1985, 1995 | поколения 3, 4 | |
| `interwar_antitank` | 1970 → 1965 | `anti_tank_equipment_1`, `anti_tank_battery` | `gw_artillery` |
| `antitank1` | 1975 → 1970 | модификаторы | цепочка |
| `antitank2` | 1978 → 1975 | `anti_tank_equipment_2` | |
| `antitank3` | 1982 → 1980 | модификаторы | |
| `antitank4`, `antitank5` | 1985, 1995 | поколения 3, 4 | |

Зарезервировать для этапа 2 (`docs/combat-1988.md:25`), техники под них пока нет:

| ID | Годы | Что откроет | Связи |
|---|---|---|---|
| `woc_sam_1…4` | 1965/75/85/95 | войсковые ЗРК (отдельно от ПЗРК) | 1 — от `interwar_antiair` |
| `woc_sp_atgm_1…4` | 1965/75/85/95 | самоходные ПТРК | 1 — от `interwar_antitank` |

### 3.5. Инженеры и поддержка

| ID | Год: сейчас → надо | Открывает | Связи |
|---|---|---|---|
| `tech_support` | 1962 → 1965 | `support_equipment_0`, роты поддержки | корень |
| `tech_support1`, `2`, `3` | 1975/87/99 → 1975/85/95 | `support_equipment_1…3` | цепочка |
| `woc_engineers_1…4` (новые) | 1965/75/85/95 | бонусы `engineer`/`hq_engineer`: окапывание, переправы | 1 — от `tech_support` |
| `basic_fortification_tech` | 1936 → 1965 | уровни бункеров | из электроники перенести к инженерам |
| `land_fort_tech_1`, `2` | 1938, 1940 → 1975, 1985 | уровни бункеров | цепочка |
| `coastal_fort_tech_1`, `2` | 1936, 1940 → 1965, 1975 | береговые бункеры | от `basic_fortification_tech` |

Удалить `tech_support4/5` (2008, 2017).

### 3.6. Электроника

| ID | Год: сейчас → надо | Открывает | Связи |
|---|---|---|---|
| `electronic_mechanical_engineering` | 1936 → 1965 | скорость исследований | корень |
| `radio` | — → 1965 | модули, координация | корень ветки |
| `improved_radio`, `advanced_radio` | 1938, 1941 → 1975, 1985 | то же | цепочка |
| `woc_radio_4` (новая) | 1995 | цифровая связь: координация | `advanced_radio` |
| `mechanical_computing` | — → 1965 | модуль, скорость исследований | корень ветки |
| `computing_machine`, `improved_…`, `advanced_…` | 1938, 1940, 1942 → 1970, 1975, 1985 | то же | цепочка |
| `basic_/improved_/advanced_encryption` и `_decryption` | 1938–1942 → 1965, 1975, 1985 | шифрование (без La Resistance) | от вычислителей |

**Не трогать** в этой задаче: радары, управление огнём, ракеты, реактивные двигатели, атом. Они связаны с авиацией, флотом и особыми проектами, которые отложены (`docs/combat-1988.md:30`).

### 3.7. Что знает каждая страна на 1 января 1988

Ячейка — старшая технология; всё ниже по цепочке тоже выдано.

Основания:

- артиллерия, РСЗО, ПЗРК, ПТРК, бронетехника — `docs/combat-1988.md:40–50` и `docs/research/equipment-1988.md`;
- **стрелковое оружие, защита, ночные приборы, инженеры, связь, вычислители, десант — гипотеза по памяти**, исследования в репозитории нет.

| Линия | СССР | США | ФРГ | ГДР | Брит. | Фр. | Пол. | ЧССР | Кит. |
|---|---|---|---|---|---|---|---|---|---|
| `infantry_weapons…` (гип.) | 1 | 2 | базовая | 1 | 2 | 1 | базовая | базовая | 1 |
| `protection_` (гип.) | 2 | 2 | 2 | 2 | 2 | 2 | 1 | 2 | 1 |
| `motorised_infantry…` | 2 | 2 | 2 | 1 | 2 | 1 | 1 | 1 | 1 |
| `tech_support…` | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| `paratroopers…` (гип.) | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| `woc_night_vision_` (гип.) | 2 | 3 | 2 | 2 | 2 | 2 | 1 | 1 | 1 |
| `woc_engineers_` (гип.) | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 2 |
| `…radio` (гип.) | advanced | advanced | advanced | improved | advanced | advanced | improved | improved | radio |
| вычислители (гип.) | improved | advanced | advanced | improved | advanced | advanced | improved | improved | computing_machine |
| форты (гип.) | land_2 | land_1 | land_1 | land_1 | land_1 | land_1 | land_1 | land_1 | land_2 |
| `artillery…` | 4 | 4 | 4 | 1 | 4 | 1 | 1 | 1 | 1 |
| `rocket_artillery…` | 2 | 3 | 2 | 2 | — | — | 2 | 2 | 2 |
| `antiair` (ПЗРК) | **4** | 4 | 2 | 2 | 4 | interwar (заглушка) | 2 | 2 | 2 |
| `antitank…` | 4 | 4 | 4 | 4 | 4 | 4 | 2 | 4 | 4 |

«Базовая» — технология без номера (`infantry_weapons`). Для ПВО `antiair2` = 2-е поколение, `antiair4` = 3-е; так же `artillery1`/`artillery4` и `antitank2`/`antitank4`.

Расхождения с тем, что сейчас в файлах, и спорные места:

- **СССР, ПЗРК.** Сейчас `antiair2`, но «Игла» принята в 1983 (`docs/research/equipment-1988.md:242`), это 3-е поколение → `antiair4`.
- **Франция, ПЗРК.** Mistral — 1989 (там же, 262), на 1988 своего ПЗРК нет; `interwar_antiair` нужна только ради батальона.
- **Китай.** РСЗО Type 81 — 1982 (там же, 145): можно дать `rocket_artillery3` (гипотеза: оставить 2, пока баланс не проверен).
- **Стрелковое оружие.** Сейчас всем выдан `infantry_weapons2`. Разбивка выше ослабит СССР и ОВД относительно США; если баланс важнее образцов, оставить всем `2` (гипотеза).

Для зарезервированных линий этапа 2:

| Линия | СССР | США | ФРГ | ГДР | Брит. | Фр. | Пол. | ЧССР | Кит. |
|---|---|---|---|---|---|---|---|---|---|
| `woc_sam_` (`equipment-1988.md:197–232`) | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | — |
| `woc_sp_atgm_` (326–361) | 3 | 2 | 3 | 3 | 2 | 3 | 3 | 2 | 3 (гип.) |

## 4. Что сломается при удалении старых технологий

### 4.1. Предлагаемые к удалению

В `history`, `ai_strategy`, `common/ideas`, MIO и доктринах **ссылок по ID на эти технологии нет**. Правки нужны только в самих деревьях, значках и локализации.

Пехотная ветка:

| Технология | Файл:строка | Убрать связь у (ID:строка) | `Technologies.gfx` | `research_l_english.yml` | Что пропадёт |
|---|---|---|---|---|---|
| `infantry_weapons4` | infantry:631 | modular_design:522 | 52 | 116 | infantry_equipment_4 |
| `infantry_weapons5` | infantry:788 | improved_magazines:685 | 56 | 117 | infantry_equipment_5 |
| `modular_design` | infantry:522 | infantry_weapons3:468 | 228,229 | 127 | модификаторы |
| `polymer_buttstock` | infantry:559 | infantry_weapons3:468 | 244,245 | 135 | модификаторы |
| `collimator_sights` | infantry:591 | infantry_weapons3:468 | 204,205 | 128 | модификаторы |
| `improved_magazines` | infantry:685 | infantry_weapons4:631 | 216,217 | 129 | модификаторы |
| `standard_picatinny_rails` | infantry:722 | infantry_weapons4:631 | 252,253 | 130 | модификаторы |
| `laser_and_tactical_flashlight` | infantry:754 | infantry_weapons4:631 | 220,221 | 131 | модификаторы |
| `advanced_sight` | infantry:843 | infantry_weapons5:788 | 196,197 | 132 | модификаторы |
| `ergonomics_both_hands` | infantry:877 | infantry_weapons5:788 | 208,209 | 133 | модификаторы |
| `tactical_silencer` | infantry:931 | infantry_weapons5:788 | 256,257 | 134 | модификаторы |
| `protection_5` | infantry:1495 | protection_4:1458 | 183,184 | 149 | модификаторы |
| `protection_6` | infantry:1532 | protection_5:1495 | 187,188 | 150 | модификаторы |
| `motorised_infantry4` | infantry:1296 | motorised_infantry3:1217 | 79 | — | motorized_equipment_4 |
| `tech_support4` | infantry:1758 | tech_support3:1717 | 127 | 142 | support_equipment_4 |
| `tech_support5` | infantry:1799 | tech_support4:1758 | 131 | 143 | support_equipment_5 |
| `paratroopers7` | infantry:2144 | paratroopers6:2103 | — | — | модификаторы |
| `paratroopers8` | infantry:2185 | paratroopers7:2144 | — | — | модификаторы |

Техника, которую станет нечем открыть, и где она ещё названа:

| Техника | Где |
|---|---|
| `infantry_equipment_4`, `_5` | `common/units/equipment/infantry.txt:167, 194, 198`; `common/script_enums.txt:284–285` |
| `motorized_equipment_4` | `common/units/equipment/motorized.txt:178`; `script_enums.txt:320`; `Technologies.gfx:80, 105` |
| `support_equipment_4`, `_5` | `common/units/equipment/support.txt:122, 144, 148`; `script_enums.txt:440–441`; `Technologies.gfx:128, 132, 157, 161` |

Технику можно оставить в файлах: без технологии она просто недоступна (гипотеза).

Артиллерийская ветка (особые проекты и заглушки; `SWE_bofors_antitank_gun` ещё назван в `localisation/equipment_l_english.yml:2818`):

| Технология | Файл:строка | Убрать связь у (ID:строка) | `Technologies.gfx` | `research_l_english.yml` | Что пропадёт |
|---|---|---|---|---|---|
| `mountain_gun` | artillery:458 | — | — | — | модификаторы |
| `SWE_bofors_antitank_gun` | artillery:1529 | — | — | — | модификаторы |
| `sp_artillery_rocket_assisted_projectiles_tech` | artillery:1581 | artillery1:161 | 7767 | — | модификаторы |
| `sp_artillery_purpose_built_gun_motor_carriages_tech` | artillery:1634 | artillery1:161 | 7763 | — | модификаторы |
| `sp_shock_hardening_techniques` | artillery:1687 | antiair2:794 | 8358 | — | модификаторы |
| `sp_variable_time_fuze_shells` | artillery:1725 | sp_shock_hardening_techniques:1687 | 8363 | — | модификаторы |
| `the_thunder_at_our_gates_artillery` | artillery:1769 | — | — | — | модификаторы |
| `sp_land_large_caliber_kinetic_energy_sabot_gd_tech` | artillery:1781 | — | — | — | модификаторы |
| `sp_land_large_caliber_kinetic_energy_sabot_no_gd_tech` | artillery:1836 | — | — | — | модификаторы |
| `sp_advance_sabot_shells` | artillery:1878 | antitank3:1296 | 8378 | — | модификаторы |

Окно исследований: подписи лет в пехотной папке — 1960, 1978, 1986, 1995, 2005, 2012 (`interface/countrytechtreeview.gui:117–178`), в артиллерийской есть 2005 и 2010 (986–1214), в электронной 1936–1946 (3091–3359). Их менять вместе с годами. Позиции узлов после переноса `rocket_artillery` проверить в игре.

### 4.2. Если переименовать или удалить сохраняемые ID

Число файлов `history/countries`, где технология выдана (строки — в приложении):

| ID | Файлов history | Что открывает (пропадёт) |
|---|---|---|
| `infantry_weapons` | 368 | infantry_equipment_0, infantry, militia, irregular_infantry |
| `extended_magazine` | 12 | модификаторы |
| `stamped_receivers` | 12 | модификаторы |
| `muzzle_compensator` | 12 | модификаторы |
| `infantry_weapons1` | 368 | infantry_equipment_1 |
| `low_impulse_cartridge` | 12 | модификаторы |
| `chrome_plating` | 12 | модификаторы |
| `optics_mount` | 12 | модификаторы |
| `infantry_weapons2` | 368 | infantry_equipment_2 |
| `motorised_infantry` | 368 | mechanized_equipment_1, ifv_equipment_1, mbt_equipment_1, mbt_chassis_1, afv_equipment_1, motorized_equipment_0 |
| `motorised_infantry1` | 12 | mechanized_equipment_2, ifv_equipment_2, mbt_equipment_2, mbt_chassis_2, afv_equipment_2, motorized_equipment_1 |
| `motorised_infantry2` | 5 | mechanized_equipment_3, ifv_equipment_3, mbt_equipment_3, mbt_chassis_3, afv_equipment_3, motorized_equipment_2 |
| `protection_1` | 12 | модификаторы |
| `protection_2` | 12 | модификаторы |
| `tech_support` | 12 | support_equipment_0, engineer, recon, mot_recon, armored_car_recon, light_tank_recon |
| `tech_support1` | 12 | support_equipment_1 |
| `tech_support2` | 12 | support_equipment_2 |
| `gw_artillery` | 368 | artillery_equipment_1, field_guns |
| `interwar_artillery` | 368 | модули: 2 |
| `artillery1` | 368 | artillery_equipment_2 |
| `artillery2` | 5 | модификаторы |
| `artillery3` | 5 | модули: 1 |
| `artillery4` | 5 | artillery_equipment_3 |
| `rocket_artillery` | 10 | rocket_artillery_equipment_1 |
| `rocket_artillery2` | 10 | rocket_artillery_equipment_2 |
| `rocket_artillery3` | 1 | rocket_artillery_equipment_3 |
| `interwar_antiair` | 12 | anti_air_equipment_1, anti_air_battery |
| `antiair1` | 11 | модификаторы |
| `antiair2` | 11 | anti_air_equipment_2 |
| `antiair3` | 2 | модули: 1 |
| `antiair4` | 2 | anti_air_equipment_3 |
| `interwar_antitank` | 368 | anti_tank_equipment_1, anti_tank_battery |
| `antitank1` | 12 | модули: 2 |
| `antitank2` | 12 | anti_tank_equipment_2 |
| `antitank3` | 11 | модули: 1 |
| `antitank4` | 11 | anti_tank_equipment_3 |

Остальные ссылки по ID вне самих деревьев:

| Где | Что |
|---|---|
| `common/national_focus/generic.txt:104` | `add_tech_bonus … technology = motorised_infantry` |
| `common/technologies/NSB_armor.txt:82, 89, 180, 187, 566, 573, 1014, 1021` | `has_tech = motorised_infantry` |
| `common/technologies/armor.txt:22, 29, 108, 115, 1600, 1607` | то же |
| `common/on_actions/woc_combat_on_actions.txt:7, 11, 15, 19` | `has_tech = motorised_infantry…3`: выдача проектов танков на старте |
| `electronic_mechanical_engineering.txt:1000, 1041` | `has_tech` на управление огнём |
| `artillery.txt:1590` | `has_tech = experimental_rockets` |
| `interface/countrytechtreeview.gui:205, 212, 219, 225, 246, 1224, 3417, 3433, 3442, 3450, 3458, 3474` | контейнеры корней `<ID>_tree` |
| `interface/Technologies.gfx`, `localisation/english/research_l_english.yml` | значки `GFX_<ID>_medium` и названия |

`ai_strategy`, идеи, MIO и доктрины по ID технологий **не ссылаются**. Совпадения слов там — это другое: роль ИИ `paratroopers` (`common/ai_strategy/default.txt:26`), категория `infantry_weapons`.

Косвенные поломки:

- **Подразделения.** Без `infantry_weapons`, `tech_support`, `paratroopers`, `gw_artillery`, `interwar_antiair`, `interwar_antitank`, `motorised_infantry` пропадут их батальоны и роты.
- **Модули электроники** (если убрать ветку): корабельный модуль из корня `electronic_mechanical_engineering` использован в вариантах `history/countries`, `common/ai_equipment` и `common/units/equipment`; модули реактивных двигателей и вычислителей — в `ai_equipment`.
- **Постройки.** `anti_air_building` открывает `interwar_antiair`, `radar_station` — радарная цепочка, `rocket_site` — `experimental_rockets`, реакторы — атомная ветка.
- **`load_oob`** в `infantry.txt:1007, 1868`, `armor.txt:25, 32, 111, 118, 1603, 1610`, `NSB_armor.txt:85, 92, 183, 190, 569, 576, 1017, 1024` зовёт файлы из `history/units`, которого в репозитории нет (гипотеза: ошибки в `error.log`).

### 4.3. Бонусы по категориям

Категории объявлены в `common/technology_tags`, поэтому бонус не даст ошибки, но перестанет что-то давать, если в категории не останется технологий. При предложенном удалении такого не происходит (гипотеза по составу веток).

| Где | Категория: строки |
|---|---|
| `common/national_focus/generic.txt` | `infantry_weapons`: 79, 157, 243, 2467; `artillery`: 80, 158, 244, 2468; `motorized_equipment`: 182; `electronics`: 2455; `rocketry`: 571; `jet_technology`: 572; `nuclear`: 1798 |
| `common/ideas/zzz_generic.txt` | `infantry_weapons`: 2192; `artillery`: 2259; `electronics`: 2071; `motorized_equipment`: 2134; `nuclear`: 1034, 1060; `naval_equipment`: 1593 |
| `military_industrial_organization/organizations/00_generic_organization.txt` | `infantry_weapons`: 7358, 7642; `support_tech`: 7642; `mio_cat_all_artillery_equipment`: 632 |
| `military_industrial_organization/organizations/mio.txt` | `infantry_weapons`: 4, 250; `naval_equipment`: 224 |
| `common/ai_strategy/default.txt`, `doctrines.txt` | `artillery`: 142, 1038 и 144; `motorized_equipment`: 1787 |
| `common/doctrines/subdoctrines/land/combat_support_subdoctrines.txt` | `rocketry`: 198 |
| `common/factions/goals/` | `para_tech`: medium_term 989; `naval_equipment`: medium_term 195, 1161, 1250; long_term 749 |

Новым технологиям `woc_*` дать те же категории, чтобы бонусы на них действовали.

## 5. Порядок работ (предложение)

1. Годы и связи существующих ID, удаление узлов после 1995, подписи лет. `history` не меняется.
2. Стартовые наборы девяти стран: правки из 3.7, электроника и десант.
3. Новые линии `woc_engineers_*`, `woc_night_vision_*`, `woc_radio_4`: технологии, значки, контейнеры GUI, локализация.
4. `woc_sam_*`, `woc_sp_atgm_*` — вместе с этапом 2.

Не проверено: как окно исследований отрисует переставленные узлы; ванильные файлы игры (их нет в репозитории); баланс.

## Приложение. Блоки `set_technology` в `history/countries`

Тег и строки первой–последней выданной технологии, 368 файлов:

ABK 10–17, ADO 6–13, ADU 7–14, AFA 7–14, AFG 4–11, ALB 14–21, ALG 8–15, ALT 9–16, ANG 5–12, ANU 5–12, AOI 14–21, ARG 26–33, ARM 10–17, AST 8–15, ASY 5–12, AUS 33–40, AZR 15–22, BAH 7–14, BAN 7–14, BAR 5–12, BAS 7–14, BAY 5–12, BEG 5–12, BEL 8–15, BHR 7–14, BHU 7–14, BIA 7–14, BLC 6–13, BLR 28–35, BLZ 7–14, BOL 16–23, BOS 9–16, BOT 7–14, BRA 16–23, BRD 5–12, BRI 8–15, BRM 7–14, BRN 5–12, BSK 9–16, BUK 9–16, BUL 14–21, BYA 9–16, CAM 10–17, CAN 40–47, CAR 5–12, CAT 7–14, CAY 7–14, CBV 8–15, CHA 5–12, CHI 16–44, CHL 23–30, CHM 5–12, CHR 17–24, CHU 9–16, CIN 10–17, CIP 7–14, CKK 9–16, CMR 5–12, COG 7–14, COL 24–31, COR 8–15, COS 7–14, CRC 7–14, CRI 9–16, CRO 11–18, CRT 12–19, CSA 10–17, CUB 7–14, CYP 7–14, CZE 30–58, DAG 9–16, DAH 5–12, DDR 5–33, DEN 48–55, DIP 6–13, DJI 5–12, DNZ 7–14, DOM 7–14, DON 7–14, ECU 7–14, EGY 16–23, ELS 7–14, ENG 24–56, EQG 5–12, ERI 10–17, EST 31–38, ESW 5–12, ETH 5–12, EVE 9–16, EZO 5–12, FER 9–16, FIJ 7–14, FIN 16–23, FOR 5–12, FRA 38–62, FSA 7–14, FSM 7–14, GAB 5–12, GAM 5–12, GAR 17–24, GBA 5–12, GDC 22–29, GDL 7–14, GEN 8–15, GEO 17–24, GER 37–69, GHA 5–12, GIB 10–17, GLC 7–14, GNA 5–12, GNB 5–12, GRE 26–33, GRN 8–15, GSM 10–17, GUA 7–14, GUM 7–14, GXC 18–25, GYA 7–14, HAI 8–15, HAN 5–12, HAR 5–12, HAW 7–14, HBC  10–17, HES 5–12, HOL 29–36, HON 8–15, HRZ 8–15, HUN 57–64, HYD 7–14, IAS 17–24, ICE 8–15, IMO 5–12, INC 17–24, INS 9–16, INU 17–24, IRE 8–15, IRQ 21–28, ISR 55–62, ITA 28–35, ITZ 17–24, IVO 5–12, JAM 7–14, JAN 5–12, JAP 13–20, JOR 6–13, KAL 9–16, KAR 9–16, KAS 8–15, KAT 7–14, KAZ 9–16, KBK 9–16, KEN 6–13, KHA 9–16, KHI 8–15, KHL 6–13, KHM 10–17, KKP 9–16, KLT -Kalat 7–14, KOL 7–14, KOM 9–16, KOR 13–20, KOS 6–13, KPA 16–23, KSH 8–15, KUB 7–14, KUM 6–13, KUR 8–15, KUW 10–17, KYR 7–14, LAO 10–17, LAT 27–34, LBA 5–12, LBV 12–19, LEB 6–13, LES 5–12, LIB 8–15, LIE 10–17, LIT 18–25, LUX 7–14, MAC 10–17, MAD 7–14, MAL 10–17, MAN 6–13, MAY 17–24, MEK 5–12, MEL 9–16, MEN 6–13, MEX 26–33, MIS 17–24, MLD 7–14, MLI 5–12, MLT 9–16, MLW 5–12, MNC 7–14, MNT 8–15, MOL 10–17, MON 7–14, MOR 6–13, MPU 6–13, MRT 5–12, MYS 7–14, MZB 6–13, NAH 17–24, NAV 7–14, NCY 5–12, NEN 9–16, NEP 10–17, NGA 5–12, NGR 6–13, NIC 7–14, NIR 6–13, NMB 5–12, NOA 9–16, NOR 28–35, NWF 7–14, NXM 10–17, NZL 21–28, OCC 8–15, OKN 5–12, OMA 7–14, ORO 5–12, OSY 19–26, OVO 9–16, PAK 7–14, PAL 7–14, PAN 6–13, PAP 11–18, PAR 17–24, PER 55–62, PHI 36–43, PLU 5–12, PNG 7–14, POL 62–88, PON 10–17, POR 23–30, PRC 23–51, PRE 57–85, PRU 23–30, PSH 5–12, PSR 8–15, PUE 7–14, QAT 8–15, QEM 5–12, QUE 23–30, RAA 8–15, RAJ 33–40, RAN 8–15, RAP 8–15, RAR 8–15, RAS 7–14, RCG 5–12, RCO 8–15, RGB 8–15, RHD 8–15, RHI 5–12, RIF 6–13, RIG 17–24, RJP 7–14, RKA 8–15, RKB 8–15, RKC 8–15, RKG 8–15, RKH 8–15, RKI 8–15, RKK 8–15, RKL 8–15, RKM 8–15, RKN 8–15, RKO 8–15, RKT 8–15, RKU 8–15, RKV 8–15, RNA 8–15, RNG 7–14, ROA 8–15, ROM 42–49, RUS 8–15, RWA 5–12, SAB 5–12, SAF 18–25, SAM 7–14, SAR 5–12, SAU 5–12, SAX 5–12, SCO 7–14, SEN 5–12, SER 10–17, SHL 5–12, SHX 9–16, SIA 23–30, SIC 10–17, SID 5–12, SIE 5–12, SIK 6–13, SIL 8–15, SIN 6–13, SKK 7–14, SLO 4–11, SLV 32–39, SMI 7–14, SML 9–16, SND 9–16, SNG 9–16, SNM 9–16, SOK 5–12, SOL 7–14, SOM 10–17, SOM 5–12, SOO 10–17, SOV 44–76, SPM 12–19, SPR 27–34, SRL 7–14, SSD 12–19, SUD 7–14, SUR 7–14, SWE 32–39, SWI 18–25, SYR 20–27, TAH 7–14, TAJ 7–14, TAN 7–14, TAT 9–16, TAY 9–16, THU 5–12, TIB 17–24, TIG 5–12, TML 5–12, TMS 6–13, TOG 5–12, TOS 11–18, TRA 8–15, TRI 7–14, TTS 11–18, TUN 6–13, TUR 17–24, TZN 5–12, UAE 10–17, UBD 5–12, UDM 9–16, UGA 5–12, UKR 77–84, URG 15–22, USA 30–65, USB 10–17, UZB 9–16, VEN 8–15, VGE 9–16, VIN 10–17, VLA 9–16, VOL 5–12, WES 5–12, WGR 5–37, WIS 8–15, WLA 7–14, WLS 7–14, WPG 5–12, WUR 5–12, XIC 10–17, XSM 15–22, YAK 9–16, YAM 9–16, YEM 7–14, YUC 17–24, YUG 31–38, YUN 13–20, ZAM 5–12, ZIM 6–13
