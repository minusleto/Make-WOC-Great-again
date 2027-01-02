# Дерево технологий 1965–1995: пехота, артиллерия, ПВО, ПТРК, инженеры, электроника

> Тип: исследование · статус: активный · срез: 1965–1995 · ведёт: Claude Б · главный по теме: этот документ · проверено 1.01.2027: место и ссылки (факты не перепроверялись)

WOC: ветка `combat/1988`, HEAD `5aa2ef8c1aa05dacc9aebaf91697274ea138defd`; обновлено 30.12.2026. Сравнение со снимком `ea0b31c2`: 51 коммит. `TDF` используется только как внешний пример, не как источник механик WOC. Задача B2-R к issue #17; игровые файлы не менялись.

**Теги стран.** В задании названы WGR, DDR и CHI, но эти теги не владеют нужными регионами: на карте ФРГ — `GER`, ГДР — `PRE`, КНР — `PRC`, а `CHI` — Тайвань (`docs/design/combat-1988.md:69`, `history/states`). Ниже «ФРГ», «ГДР», «Кит.» — это `GER`, `PRE`, `PRC`.

**Мод не запускался.** Ссылки и строки получены разбором файлов. Всё о поведении игры и всё, что взято не из файлов, помечено словом «гипотеза».

## 1. Что сейчас в WOC

**Срез репозитория:** ветка `combat/1988`, HEAD `5aa2ef8c1aa05dacc9aebaf91697274ea138defd` (30 декабря 2026). Старый аудит был привязан к `ea0b31c2`; сравнение Git показывает **51 коммит вперёд**. Ниже приведено текущее состояние файлов, а не первоначальный замысел дерева.

**Граница проверки:** изучены три целевых технологических файла, стартовые `set_technology` в 12 целевых историях стран, внешние ссылки на затронутые ID, корни GUI, спрайты и локализация. Это статический анализ текстов репозитория WOC. Базовые файлы HOI4 и запуск игры не проверялись.

`common/technologies` в WOC заменяется целиком через `replace_path`. В каталоге 12 технологических файлов; в сравнении с прежним снимком изменились три боевые ветки. Числа для остальных девяти файлов сохранены из старого аудита, поскольку Git не показывает их изменений между `ea0b31c2` и текущим HEAD.

| Файл | Технологий | Годы по `start_year` | Папка |
|---|---:|---|---|
| `MTG_naval.txt` | 54 | 1922–1944 | `mtgnavalfolder` |
| `MTG_naval_Support.txt` | 43 | 1922–1944 | `mtgnavalsupportfolder` |
| `NSB_armor.txt` | 29 | 1918–1945 | `nsb_armour_folder` |
| `air_techs.txt` | 42 | 1933–1950 | `air_techs_folder` |
| `armor.txt` | 50 | 1918–1945 | `armour_folder` |
| `artillery.txt` | **23** | **1965–1995** | `artillery_folder` |
| `bba_air_techs.txt` | 43 | 1922–1950 | `bba_air_techs_folder` |
| `electronic_mechanical_engineering.txt` | **43** | **1940–1995**; у 4 узлов год не задан | `electronics_folder` |
| `industry.txt` | 43 | 1936–1943 | `industry_folder` |
| `infantry.txt` | **39** | **1965–1995** | `infantry_folder` |
| `naval.txt` | 33 | 1922–1944 | `naval_folder` |
| `special_projects_tech.txt` | 6 | 1936–1950 | — |
| **Всего** | **448** | | |

Таким образом, старое число 467 больше не актуально: в трёх изменённых файлах сейчас 105 узлов (39 + 23 + 43), а не 124.

### 1.1. Пехота (`common/technologies/infantry.txt`)

В файле 39 технологий. Основные последовательности идут по годам 1965, 1975, 1985 и 1995; отдельные промежуточные улучшения имеют 1970, 1980, 1988 и 1990 годы.

| ID | Строка | Год | Открывает / назначение | Следующая связь |
|---|---:|---:|---|---|
| `infantry_weapons` | 11 | 1965 | `infantry_equipment_0`; `infantry`, `militia`, `irregular_infantry`; 3 пулемётных модуля | `extended_magazine`, `stamped_receivers`, `muzzle_compensator` |
| `extended_magazine` | 59 | 1970 | модификатор | `infantry_weapons1` |
| `stamped_receivers` | 95 | 1965 | модификатор | — |
| `muzzle_compensator` | 127 | 1965 | модификатор | — |
| `infantry_weapons1` | 159 | 1975 | `infantry_equipment_1` | `low_impulse_cartridge`, `chrome_plating`, `optics_mount` |
| `low_impulse_cartridge` | 204 | 1975 | модификатор | `infantry_weapons2` |
| `chrome_plating` | 241 | 1980 | модификатор | — |
| `optics_mount` | 273 | 1980 | модификатор | — |
| `infantry_weapons2` | 307 | 1985 | `infantry_equipment_2` | `adjustable_diopters`, `underbarrel_grenade_launcher`, `muzzle_brake_compensator` |
| `adjustable_diopters` | 362 | 1990 | модификатор | `infantry_weapons3` |
| `underbarrel_grenade_launcher` | 399 | 1988 | модификатор | — |
| `muzzle_brake_compensator` | 430 | 1988 | модификатор | — |
| `infantry_weapons3` | 462 | 1995 | `infantry_equipment_3` | — |
| `motorised_infantry` | 507 | 1965 | поколения 1 БТР/БМП/ББМ/танковых chassis и грузовиков; шесть типов линейных батальонов; 14 модулей конструктора; `load_oob = "unlock_motorized"` после исследования | `motorised_infantry1` |
| `motorised_infantry1` | 599 | 1975 | поколение 2 mechanized/IFV/MBT/AFV и грузовиков; 10 модулей конструктора | `motorised_infantry2` |
| `motorised_infantry2` | 684 | 1985 | поколение 3 mechanized/IFV/MBT/AFV и грузовиков; 7 модулей конструктора | `motorised_infantry3` |
| `motorised_infantry3` | 761 | 1995 | поколение 4 mechanized/IFV/MBT/AFV и грузовиков; 8 модулей конструктора | — |
| `protection_1` | 836 | 1965 | модификатор защиты | `protection_2` |
| `protection_2` | 873 | 1975 | модификатор защиты | `protection_3` |
| `protection_3` | 910 | 1985 | модификатор защиты | `protection_4` |
| `protection_4` | 947 | 1995 | модификатор защиты | — |
| `tech_support` | 980 | 1965 | `support_equipment_0`; инженерная, разведывательная, медицинская, логистическая, военная полиция, связь и ремонт; 10 типов рот | `woc_engineers_1`, `tech_support1` |
| `tech_support1` | 1054 | 1975 | `support_equipment_1` | `tech_support2` |
| `tech_support2` | 1095 | 1985 | `support_equipment_2` | `tech_support3` |
| `tech_support3` | 1136 | 1995 | `support_equipment_3` | — |
| `paratroopers` | 1175 | 1965 | `paratrooper`, `marine`, `mountaineers`; `load_oob = "unlock_paratroopers"` после исследования | `paratroopers2` |
| `paratroopers2` | 1265 | 1970 | улучшение десантной ветки | `paratroopers3`, `paratroopers4` |
| `paratroopers3` | 1318 | 1980 | улучшение десантной ветки | `paratroopers5` |
| `paratroopers4` | 1360 | 1980 | альтернативная ветвь улучшения | `paratroopers5` |
| `paratroopers5` | 1401 | 1985 | улучшение десантной ветки | `paratroopers6` |
| `paratroopers6` | 1442 | 1995 | последнее узловое улучшение | — |
| `woc_engineers_1` | 1482 | 1965 | отдельная цепочка инженерного оснащения; категория `support_tech` | `woc_engineers_2` |
| `woc_engineers_2` | 1515 | 1975 | улучшение инженерного оснащения | `woc_engineers_3` |
| `woc_engineers_3` | 1548 | 1985 | улучшение инженерного оснащения | `woc_engineers_4` |
| `woc_engineers_4` | 1581 | 1995 | последнее узловое улучшение | — |
| `woc_night_vision_1` | 1610 | 1965 | отдельная цепочка ночных приборов; категория `infantry_weapons` | `woc_night_vision_2` |
| `woc_night_vision_2` | 1630 | 1975 | улучшение ночных приборов | `woc_night_vision_3` |
| `woc_night_vision_3` | 1650 | 1985 | улучшение ночных приборов | `woc_night_vision_4` |
| `woc_night_vision_4` | 1670 | 1995 | последнее узловое улучшение | — |

**Что изменилось относительно старого снимка:**

- Стрелковая ветка теперь заканчивается на `infantry_weapons3` (1995); узлов 4–5 и поздних обвесов больше нет в активном дереве.
- Мотопехотная ветка теперь заканчивается на `motorised_infantry3` (1995), а не продолжается до `motorised_infantry4` (2011).
- Защита заканчивается на `protection_4`; поддержка — на `tech_support3`; десант — на `paratroopers6`.
- Инженерное оснащение и ночные приборы вынесены в отдельные цепочки. Раньше исследование ошибочно описывало инженеров только как один из типов рот, сразу выдаваемых через `tech_support`.
- Дата 1988 у `underbarrel_grenade_launcher` — это год узла в файле, а не доказательство массового наличия соответствующего оружия у всех стран на 1.01.1988.

### 1.2. Артиллерия, РСЗО, ПВО, ПТРК (`common/technologies/artillery.txt`)

Сейчас 23 технологии. Все четыре семейства наземных систем имеют цепочки до 1995 года; артиллерийский ствол включает промежуточный узел 1982 года.

| ID | Строка | Год | Открывает / назначение | Следующая связь |
|---|---:|---:|---|---|
| `gw_artillery` | 6 | 1965 | `artillery_equipment_1`, `field_guns`, базовые орудийные модули | `rocket_artillery`, `interwar_artillery`, `interwar_antitank`, `interwar_antiair` |
| `interwar_artillery` | 93 | 1970 | модули малокалиберной пушки и орудия непосредственной поддержки | `artillery1` |
| `artillery1` | 166 | 1975 | `artillery_equipment_2`, модули средних танковых орудий/гаубиц | `artillery2` |
| `artillery2` | 224 | 1980 | модификаторы артиллерии | `artillery3` |
| `artillery3` | 280 | 1982 | модификатор и модуль гаубицы | `artillery4` |
| `artillery4` | 334 | 1985 | `artillery_equipment_3`, модуль танковой пушки | `artillery5` |
| `artillery5` | 389 | 1995 | `artillery_equipment_4`, авто-заполнение и тяжёлая гаубица | — |
| `rocket_artillery` | 449 | 1965 | `rocket_artillery_equipment_1`, `tank_rocket_launcher`, `rocket_rails` | `rocket_artillery2` |
| `rocket_artillery2` | 501 | 1975 | `rocket_artillery_equipment_2` | `rocket_artillery3` |
| `rocket_artillery3` | 544 | 1985 | `rocket_artillery_equipment_3` | `rocket_artillery4` |
| `rocket_artillery4` | 586 | 1995 | `rocket_artillery_equipment_4`, модуль `tank_rocket_launcher_2` | — |
| `interwar_antiair` | 622 | 1965 | `anti_air_equipment_1`, `anti_air_battery`, несколько танковых/корабельных модулей | `antiair1` |
| `antiair1` | 703 | 1970 | модификатор ПВО | `antiair2` |
| `antiair2` | 761 | 1975 | `anti_air_equipment_2`, модули ПВО | `antiair3` |
| `antiair3` | 817 | 1980 | модификаторы и тяжёлый танковый модуль | `antiair4` |
| `antiair4` | 879 | 1985 | `anti_air_equipment_3` | `antiair5` |
| `antiair5` | 941 | 1995 | `anti_air_equipment_4`, поздние танковые/корабельные модули | — |
| `interwar_antitank` | 993 | 1965 | `anti_tank_equipment_1`, `anti_tank_battery`, базовые противотанковые модули | `antitank1` |
| `antitank1` | 1105 | 1970 | модификатор и модули танковых пушек | `antitank2` |
| `antitank2` | 1177 | 1975 | `anti_tank_equipment_2`, противотанковые танковые модули | `antitank3` |
| `antitank3` | 1258 | 1980 | модификатор/модуль средней танковой пушки | `antitank4` |
| `antitank4` | 1340 | 1985 | `anti_tank_equipment_3`, улучшенная скорострельная пушка | `antitank5` |
| `antitank5` | 1415 | 1995 | `anti_tank_equipment_4`, поздние танковые модули | — |

Старое исследование считало 33 технологии. Из активного дерева удалены десять прежних артиллерийских/специально-проектных узлов (список в разделе 4.1); одновременно в текущей ветке присутствуют отдельные конечные узлы `rocket_artillery4`, `antiair5` и `antitank5`. Поэтому прежняя таблица оборудования и её нумерация не должны использоваться как описание текущей ветки.

### 1.3. Электроника (`common/technologies/electronic_mechanical_engineering.txt`)

В файле 43 технологии. Это не только послевоенное дерево: в нём сохранены ядерные, ракетные и реактивные узлы 1940-х годов, а также новые ветки связи, вычислителей, РЛС, шифрования и укреплений.

| ID | Строка | Год | Назначение / открывает | Следующая связь |
|---|---:|---:|---|---|
| `electronic_mechanical_engineering` | 16 | 1965 | корень электроники; корабельная система управления огнём 0 | `radio`, `mechanical_computing`, `cavity_magnatron` |
| `radio` | 74 | 1965 | радио и танковая радиостанция 1 | `improved_radio` |
| `improved_radio` | 123 | 1975 | радио/навигационные модули 2-го поколения | `advanced_radio` |
| `advanced_radio` | 171 | 1985 | танковая радиостанция 3 | `woc_radio_4` |
| `radio_detection` | 219 | — | узел обнаружения; разрешение связано с проектом `sp_air_radar` | `cavity_magnatron` |
| `cavity_magnatron` | 257 | 1965 | корабельный радар 2 | `centimetric_radar` |
| `centimetric_radar` | 374 | 1975 | воздушные радары 1 | `phased_array` |
| `phased_array` | 430 | 1985 | воздушный радар 2 и корабельный радар 3 | `monopulse_radar` |
| `monopulse_radar` | 486 | 1995 | корабельный радар 4 и воздушный радар 2 | — |
| `mechanical_computing` | 533 | 1965 | прицеливание/бомбовый прицел 1 | `computing_machine`, `basic_fire_control_system` |
| `computing_machine` | 571 | 1970 | следующий вычислитель, базовые шифрование/дешифрование, улучшенное управление огнём | `improved_computing_machine`, `basic_encryption`, `basic_decryption`, `improved_fire_control_system` |
| `improved_computing_machine` | 623 | 1975 | вычислитель 3-го поколения, шифрование/дешифрование 2, продвинутое управление огнём; стабилизатор | `advanced_computing_machine`, `improved_encryption`, `improved_decryption`, `advanced_fire_control_system` |
| `advanced_computing_machine` | 685 | 1985 | шифрование/дешифрование 3 | `advanced_encryption`, `advanced_decryption` |
| `basic_encryption` | 730 | 1970 | базовое шифрование | — |
| `improved_encryption` | 773 | 1975 | улучшенное шифрование | — |
| `advanced_encryption` | 816 | 1985 | продвинутое шифрование | — |
| `basic_decryption` | 859 | 1970 | базовая дешифровка | — |
| `improved_decryption` | 898 | 1975 | улучшенная дешифровка | — |
| `advanced_decryption` | 937 | 1985 | продвинутая дешифровка | — |
| `basic_fire_control_system` | 976 | — | корабельная система управления огнём 1 | — |
| `improved_fire_control_system` | 1019 | — | корабельная система управления огнём 2 | — |
| `advanced_fire_control_system` | 1060 | — | корабельная система управления огнём 3 | — |
| `basic_fortification_tech` | 1103 | 1965 | начало веток береговых и сухопутных укреплений | `coastal_fort_tech_1`, `land_fort_tech_1` |
| `land_fort_tech_1` | 1147 | 1975 | улучшение сухопутных укреплений | `land_fort_tech_2` |
| `land_fort_tech_2` | 1178 | 1985 | следующее улучшение сухопутных укреплений | — |
| `coastal_fort_tech_1` | 1201 | 1965 | улучшение береговых укреплений | `coastal_fort_tech_2` |
| `coastal_fort_tech_2` | 1229 | 1975 | следующее улучшение береговых укреплений | — |
| `experimental_rockets` | 1263 | 1942 | специальные ракетные проекты | `sp_rockets_improved_guidance`, `sp_rockets_rocket_bomber`, `sp_rockets_dual_chamber_rocket_engine_1` |
| `rocket_engines` | 1326 | 1944 | ракетный двигатель 1 | `improved_rocket_engines`, `jet_engines` |
| `sp_rockets_improved_guidance` | 1385 | 1943 | улучшенное наведение ракет | — |
| `sp_rockets_rocket_bomber` | 1441 | 1944 | ракетный бомбардировщик | `sp_rockets_improved_rocket_bomber` |
| `sp_rockets_improved_rocket_bomber` | 1481 | 1945 | улучшенный ракетный бомбардировщик | — |
| `improved_rocket_engines` | 1513 | 1945 | улучшенный ракетный двигатель | `advanced_rocket_engines` |
| `advanced_rocket_engines` | 1568 | 1946 | продвинутый ракетный двигатель | — |
| `jet_engines` | 1616 | 1944 | реактивные двигатели, включая танковую газовую турбину | — |
| `atomic_research` | 1659 | 1940 | ядерные исследования | `nuclear_reactor` |
| `nuclear_reactor` | 1758 | 1943 | ядерный реактор | `nukes` |
| `nuclear_reactor_heavy_water` | 1795 | 1943 | тяжеловодный реактор | `nukes` |
| `nukes` | 1828 | 1945 | ядерное оружие | — |
| `lar_decryption_bonus_tech` | 1851 | 1944 | бонус дешифровки La Résistance | — |
| `sp_rockets_dual_chamber_rocket_engine_1` | 1877 | 1944 | двухкамерный ракетный двигатель 1 | `sp_rockets_dual_chamber_rocket_engine_2` |
| `sp_rockets_dual_chamber_rocket_engine_2` | 1922 | 1946 | двухкамерный ракетный двигатель 2 | — |
| `woc_radio_4` | 1962 | 1995 | дополнительный узел радиосвязи WOC | — |

Четыре технологии не имеют `start_year`: `radio_detection` и три технологии управления огнём. Это не нулевой год и не доказательство отсутствия технологии; год в скрипте не задан.

**Условия DLC и особых проектов по текущему файлу:**

- РЛС-ветка связана с завершением особого проекта `sp_air_radar`; это условие видно в `allow` у `radio_detection` и в соответствующих радарных узлах.
- Ветка шифрования/дешифрования имеет `allow_branch = { NOT = { has_dlc = "La Resistance" } }`.
- Три узла управления огнём связаны с `has_dlc = "Man the Guns"`.
- Условия выше — статическое чтение скрипта WOC. Реальное отображение и доступность в конкретной сборке игры не проверялись.

### 1.4. Стартовые технологии в 12 целевых странах

Ниже — фактические ID из основного стартового блока `set_technology` в текущих файлах `history/countries`. Номер строки указывает начало блока; число — количество строк-ID внутри него. Отдельные условные блоки по DLC не суммировались. Это **состояние скриптов WOC**, а не историческая ведомость физического оснащения.

| Страна / тег | Файл, строка блока | ID в основном блоке | Стрелковое оружие | Мотопехота | Артиллерия | РСЗО | ПВО | ПТРК |
|---|---|---:|---|---|---|---|---|---|
| СССР `SOV` | `SOV - Soviet union.txt:43` | 52 | `infantry_weapons2` | `motorised_infantry2` | `artillery4` | `rocket_artillery2` | `antiair4` | `antitank4` |
| США `USA` | `USA - USA.txt:29` | 54 | `infantry_weapons2` | `motorised_infantry2` | `artillery4` | `rocket_artillery3` | `antiair4` | `antitank4` |
| ФРГ `GER` | `GER - Germany.txt:36` | 50 | `infantry_weapons2` | `motorised_infantry2` | `artillery4` | `rocket_artillery2` | `antiair2` | `antitank4` |
| ГДР `PRE` | `PRE - Prussia.txt:56` | 44 | `infantry_weapons2` | `motorised_infantry1` | `artillery1` | `rocket_artillery2` | `antiair2` | `antitank4` |
| Великобритания `ENG` | `ENG - Britain.txt:23` | 51 | `infantry_weapons2` | `motorised_infantry2` | `artillery4` | — | `antiair4` | `antitank4` |
| Франция `FRA` | `FRA - France.txt:37` | 42 | `infantry_weapons2` | `motorised_infantry1` | `artillery1` | — | `interwar_antiair` | `antitank4` |
| Польша `POL` | `POL - Poland.txt:61` | 39 | `infantry_weapons2` | `motorised_infantry1` | `artillery1` | `rocket_artillery2` | `antiair2` | `antitank2` |
| ЧССР `CZE` | `CZE - Czechoslovakia.txt:29` | 42 | `infantry_weapons2` | `motorised_infantry1` | `artillery1` | `rocket_artillery2` | `antiair2` | `antitank4` |
| КНР `PRC` | `PRC - ComChina.txt:22` | 36 | `infantry_weapons1` | `motorised_infantry1` | `artillery1` | `rocket_artillery2` | `antiair2` | `antitank4` |
| Ирак `IRQ` | `IRQ - Iraq.txt:20` | 8 | `infantry_weapons2` | `motorised_infantry` | `artillery1` | — | — | `interwar_antitank` |
| Иран `PER` | `PER - Persia.txt:54` | 9 | `infantry_weapons2` | `motorised_infantry` | `artillery1` | — | — | `interwar_antitank` |
| Югославия `YUG` | `YUG - Yugoslavia.txt:30` | 9 | `infantry_weapons2` | `motorised_infantry` | `artillery1` | — | — | `interwar_antitank` |

Дополнительные стартовые цепочки:

| Страна | Защита | Роты поддержки | Десант | Инженеры WOC | Ночное видение WOC | Электроника | Радио | Вычислители | Сухопутные форты |
|---|---|---|---|---|---|---|---|---|---|
| SOV | `protection_2` | `tech_support2` | `paratroopers2` | `woc_engineers_3` | `woc_night_vision_2` | есть | `advanced_radio` | `improved_computing_machine` | `land_fort_tech_2` |
| USA | `protection_2` | `tech_support2` | `paratroopers2` | `woc_engineers_3` | `woc_night_vision_3` | есть | `advanced_radio` | `advanced_computing_machine` | `land_fort_tech_1` |
| GER | `protection_2` | `tech_support2` | `paratroopers2` | `woc_engineers_3` | `woc_night_vision_2` | есть | `advanced_radio` | `advanced_computing_machine` | `land_fort_tech_1` |
| PRE | `protection_2` | `tech_support2` | `paratroopers2` | `woc_engineers_3` | `woc_night_vision_2` | есть | `improved_radio` | `improved_computing_machine` | `land_fort_tech_1` |
| ENG | `protection_2` | `tech_support2` | `paratroopers2` | `woc_engineers_3` | `woc_night_vision_3` | есть | `advanced_radio` | `advanced_computing_machine` | `land_fort_tech_1` |
| FRA | `protection_2` | `tech_support2` | `paratroopers2` | `woc_engineers_3` | `woc_night_vision_2` | есть | `advanced_radio` | `advanced_computing_machine` | `land_fort_tech_1` |
| POL | `protection_1` | `tech_support2` | `paratroopers2` | `woc_engineers_2` | `woc_night_vision_1` | есть | `improved_radio` | `improved_computing_machine` | `land_fort_tech_1` |
| CZE | `protection_2` | `tech_support2` | `paratroopers2` | `woc_engineers_2` | `woc_night_vision_1` | есть | `improved_radio` | `improved_computing_machine` | `land_fort_tech_1` |
| PRC | `protection_1` | `tech_support2` | `paratroopers2` | `woc_engineers_2` | `woc_night_vision_1` | есть | `radio` | `computing_machine` | `land_fort_tech_2` |
| IRQ | — | — | — | — | — | — | — | — | — |
| PER | — | — | `paratroopers` | — | — | — | — | — | — |
| YUG | — | — | `paratroopers` | — | — | — | — | — | — |

Итог по стартовой выдаче: девять стран SOV/USA/GER/PRE/ENG/FRA/POL/CZE/PRC получают электронику, укрепления, цепочку поддержки до `tech_support2` и десант до `paratroopers2`. У Ирана и Югославии есть только базовая `paratroopers`; Ирак не получает десантную технологию. У трёх стран IRQ/PER/YUG нет электроники, поддержки, инженерной и NV-цепочек. Старое утверждение «ни одна страна не получает электронику, форты и paratroopers» неверно для текущего HEAD.

**Важно:** стартовая технология в history-файле не доказывает, что в реальных вооружённых силах страны в 1988 году имелось соответствующее оборудование или подразделение. Историческая распространённость рассматривается в отдельных исследованиях; таблица выше описывает только WOC.

## 2. Как это устроено в TDF

> Сравнение ниже оставлено как внешний исторический материал исходного исследования. Его колонка WOC не заменяет актуальный снимок: текущее состояние WOC приведено в §1; TDF используется только как внешний пример, не как источник механик WOC.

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

Зарезервировать для этапа 2 (`docs/design/combat-1988.md:25`), техники под них пока нет:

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

**Не трогать** в этой задаче: радары, управление огнём, ракеты, реактивные двигатели, атом. Они связаны с авиацией, флотом и особыми проектами, которые отложены (`docs/design/combat-1988.md:30`).

### 3.7. Что знает каждая страна на 1 января 1988

> Это первоначальная проектная оценка для предлагаемого дерева, а не текущая выдача технологий. Фактические WOC-блоки `set_technology` после обновлений перечислены в §1.4; гипотезы в таблице ниже нельзя считать историческими фактами.

Ячейка — старшая технология; всё ниже по цепочке тоже выдано.

Основания:

- артиллерия, РСЗО, ПЗРК, ПТРК, бронетехника — `docs/design/combat-1988.md:40–50` и `docs/research/military/equipment-1988.md`;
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

- **СССР, ПЗРК.** Сейчас `antiair2`, но «Игла» принята в 1983 (`docs/research/military/equipment-1988.md:242`), это 3-е поколение → `antiair4`.
- **Франция, ПЗРК.** Mistral — 1989 (там же, 262), на 1988 своего ПЗРК нет; `interwar_antiair` нужна только ради батальона.
- **Китай.** РСЗО Type 81 — 1982 (там же, 145): можно дать `rocket_artillery3` (гипотеза: оставить 2, пока баланс не проверен).
- **Стрелковое оружие.** Сейчас всем выдан `infantry_weapons2`. Разбивка выше ослабит СССР и ОВД относительно США; если баланс важнее образцов, оставить всем `2` (гипотеза).

Для зарезервированных линий этапа 2:

| Линия | СССР | США | ФРГ | ГДР | Брит. | Фр. | Пол. | ЧССР | Кит. |
|---|---|---|---|---|---|---|---|---|---|
| `woc_sam_` (`equipment-1988.md:197–232`) | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | — |
| `woc_sp_atgm_` (326–361) | 3 | 2 | 3 | 3 | 2 | 3 | 3 | 2 | 3 (гип.) |

## 4. Актуальные зависимости и остатки прежнего дерева

Этот раздел заменяет старый аудит зависимостей, основанный на `ea0b31c2`. В текущем HEAD проверены три изменённых технологических файла и ссылки в затронутых системах WOC. Ссылки ниже — статические; запуск игры не выполнялся.

### 4.1. Узлы, удалённые из активного дерева

Следующие ID из предыдущего снимка больше не являются активными узлами в текущем дереве пехоты:

| Удалённый ID | Прежнее назначение |
|---|---|
| `infantry_weapons4`, `infantry_weapons5` | поколения стрелкового оружия после `infantry_weapons3` |
| `modular_design`, `polymer_buttstock`, `collimator_sights` | поздние модификаторы стрелкового оружия |
| `improved_magazines`, `standard_picatinny_rails`, `laser_and_tactical_flashlight` | поздние аксессуары/модификаторы |
| `advanced_sight`, `ergonomics_both_hands`, `tactical_silencer` | поздние модификаторы |
| `protection_5`, `protection_6` | поколения защиты после `protection_4` |
| `motorised_infantry4` | поколение техники после нынешнего `motorised_infantry3` |
| `tech_support4`, `tech_support5` | уровни снабжения после нынешнего `tech_support3` |
| `paratroopers7`, `paratroopers8` | поздние узлы десантной ветки |

Удалённые артиллерийские и проектные узлы из старого дерева, которых в текущем `artillery.txt` больше нет: `mountain_gun`, `SWE_bofors_antitank_gun`, `sp_artillery_rocket_assisted_projectiles_tech`, `sp_artillery_purpose_built_gun_motor_carriages_tech`, `sp_shock_hardening_techniques`, `sp_variable_time_fuze_shells`, `the_thunder_at_our_gates_artillery`, `sp_land_large_caliber_kinetic_energy_sabot_gd_tech`, `sp_land_large_caliber_kinetic_energy_sabot_no_gd_tech`, `sp_advance_sabot_shells`. Поиск этих ID в текущем `artillery.txt` не обнаружил даже оставшихся упоминаний.

**Остаточные спрайты:** в `interface/Technologies.gfx` всё ещё объявлены спрайты для части уже удалённых пехотных ID: `infantry_weapons4/5`, `motorised_infantry4`, `tech_support4/5`, `protection_5/6`, а также для удалённых аксессуаров из таблицы выше. Это остаточные определения графики, а не доказательство активной технологии или ошибки загрузки. Удалять их в рамках исследовательской задачи нельзя.

В текущем дереве, напротив, присутствуют конечные узлы `rocket_artillery4`, `antiair5` и `antitank5` (все 1995 года). Их нельзя путать с удалёнными узлами предыдущего снимка.

### 4.2. Прямые ссылки на технологические ID вне самих деревьев

| Где | Текущие ссылки | Зачем нужны / замечание |
|---|---|---|
| `history/countries/*.txt` | `set_technology` в 12 целевых странах; основной блоки и значения приведены в §1.4 | Стартовая выдача. Не смешивать с отдельными условными блоками DLC. |
| `common/national_focus/generic.txt:104` | `technology = motorised_infantry` | Технологический бонус фокуса привязан непосредственно к первому уровню мотопехоты. |
| `common/on_actions/woc_combat_on_actions.txt:7,11,15,19` | `has_tech = motorised_infantry`, `motorised_infantry1`, `motorised_infantry2`, `motorised_infantry3` | При запуске выдаёт соответствующие проекты конструктора `woc_mbt_design_1…4`. |
| `common/technologies/NSB_armor.txt:82,89,180,187,566,573,1014,1021` | `has_tech = motorised_infantry` | Проверки доступности в танковой ветке NSB. |
| `common/technologies/armor.txt:22,29,108,115,1600,1607` | `has_tech = motorised_infantry` | Проверки доступности в обычной танковой ветке. |
| `common/technologies/infantry.txt:551,1207` | `load_oob = "unlock_motorized"`, `load_oob = "unlock_paratroopers"` | Скрытые эффекты при завершении исследований мотопехоты и десанта; фактическая загрузка шаблонов не проверена в игре. |
| `interface/countrytechtreeview.gui` | корни дерева: строки 167, 183, 190, 197, 203, 210, 217, 225, 232, 239, 246, 253, 1169, 3327 | Соответственно поддержка, защита, стрелковое оружие, мотопехота, роты поддержки, ночное видение, укрепления, специальные войска, артиллерия и электроника. Инженеры и `woc_radio_4` находятся в связанных цепочках, а не имеют отдельного корневого контейнера. |
| `interface/Technologies.gfx` | спрайты `GFX_<ID>_medium` для актуальных технологических узлов и остаточные спрайты удалённых ID | Наличие спрайта не подтверждает наличие технологии в активном дереве. |
| `localisation/english/research_l_english.yml` | названия/описания пехотных узлов, поддержки, защиты и модификаторов | Часть основной локализации. |
| `localisation/english/woc_tech_tree_l_english.yml` | мотопехота, десант, инженеры, ночное видение, артиллерия, ПВО, ПТРК, радио, вычислители и форты | Основная локализация добавленных WOC-узлов. |

**Проверка ложных совпадений:** в проверенных `common/ai_strategy/default.txt`, `common/ideas/zzz_generic.txt`, MIO и сухопутных доктринах не обнаружены новые прямые ссылки на перечисленные технологические ID. Найденные слова `paratroopers`, `infantry_weapons` и `rocket_artillery` там обозначают соответственно роль/шаблон ИИ, категорию исследований или тип техники. Не считать их ссылками на одноимённую технологию без проверки контекста.

Файлы `common/units/equipment/infantry.txt`, `motorized.txt` и `support.txt`, а также `common/scripted_effects/woc_armor_designs.txt` не содержат прямых вхождений ID этих трёх технологических деревьев в текущем HEAD. Это не исключает связи через категории, модули, эффекты или ванильные определения.

### 4.3. Категории исследований и бонусы

Категория — не то же самое, что ID технологии. Найденные связи категорий в текущих технологических узлах:

| Текущие узлы | Категории |
|---|---|
| `infantry_weapons` | `infantry_weapons` |
| `motorised_infantry` | `motorized_equipment`, `mio_cat_tech_all_motorized_mechanized`, `infantry_tech` |
| `tech_support`, `woc_engineers_1` | `support_tech` |
| `woc_night_vision_1` | `infantry_weapons` |
| `gw_artillery`, `artillery1` | `artillery`, `mio_cat_all_artillery_equipment` |
| `rocket_artillery` | `rocketry`, `mio_cat_all_artillery_equipment` |
| `interwar_antiair` | `artillery`, `cat_anti_air`, `mio_cat_all_artillery_equipment` |
| `interwar_antitank` | `artillery`, `cat_anti_tank`, `mio_cat_all_artillery_equipment` |
| `electronic_mechanical_engineering`, `radio`, `woc_radio_4` | `electronics` |

Бонусы в фокусах, идеях, MIO, AI и доктринах используют категории `infantry_weapons`, `artillery`, `motorized_equipment`, `electronics`, `rocketry`, `support_tech` и другие. Это широкие группы исследований, поэтому они могут действовать сразу на несколько технологий и не обязаны ссылаться на каждый ID отдельно. Прежде чем переименовывать категорию или убирать её из узла, нужно повторно проверить все потребители категории.

## 5. Порядок работ (предложение)

1. Годы и связи существующих ID, удаление узлов после 1995, подписи лет. `history` не меняется.
2. Стартовые наборы девяти стран: правки из 3.7, электроника и десант.
3. Новые линии `woc_engineers_*`, `woc_night_vision_*`, `woc_radio_4`: технологии, значки, контейнеры GUI, локализация.
4. `woc_sam_*`, `woc_sp_atgm_*` — вместе с этапом 2.

Не проверено: как окно исследований отрисует переставленные узлы; ванильные файлы игры (их нет в репозитории); баланс.

### 5.1. Состояние на 31.12.2026

Шаги 1 и 2 в основном сделаны ещё 28–29.12 (коммиты `180c5f21`, `c254023d`, `3e512aef`). 31.12 они сверены с таблицами 3.2–3.7 и исправлены два расхождения (WOC, не проверено в игре):

- `muzzle_brake_compensator`: год 1990 → 1988, как в 3.2;
- Польша: убрана `protection_2`, остаётся `protection_1`, как в 3.7.

ID технологий и техники не переименовывались. Связи проверены разбором файлов: ссылок на несуществующие технологии и путей «потомок раньше родителя» не найдено.

Отличия от плана, оставленные сознательно:

- `basic_encryption` и `basic_decryption` стоят на 1970, а не на 1965: их родитель `computing_machine` тоже 1970;
- `woc_night_vision_1` — отдельный корень, а не потомок `infantry_weapons`;
- у Британии `woc_night_vision_3`, а не 2 (решение по `infantry-tech-1988.md`).

Ждёт решения владельца:

- **Стрелковое оружие.** По таблице 3.7 у СССР должен быть `infantry_weapons1`, у США 2, у ГДР, Франции 1, у ФРГ, Польши, ЧССР только `infantry_weapons`, у Британии 2, у КНР 1. Сейчас у всех `infantry_weapons2`, у КНР `infantry_weapons1`. Понижение ослабит СССР и ОВД и изменит запасы и производство, после него Claude А должен перезапустить генератор.
- **Ирак, Иран, Югославия:** есть `infantry_weapons1` и `2`, но нет стоящих перед ними `extended_magazine` и `low_impulse_cartridge`. Их технологии запланированы на волну 3.

## Приложение. Объём текущей проверки стартовых наборов

Сверены 12 целевых файлов: `SOV`, `USA`, `GER`, `PRE`, `ENG`, `FRA`, `POL`, `CZE`, `PRC`, `IRQ`, `PER`, `YUG`. Тег ГДР в этой ветке — `PRE`, а тег КНР — `PRC`; `CHI` не является тегом КНР.

Число ID основного блока и строка его начала приведены в §1.4. В проверку не включены все 368 историй стран: этот документ ограничен 12 странами исследования боёвки 1988 года. Условные блоки с DLC не объединялись с основным стартовым блоком.

**Не проверено:** фактическое состояние технологий при старте игры после всех on-action и событий; наличие соответствующих ванильных OOB и DLC-функций; корректность визуального положения всех узлов в окне исследований; влияние удалённых узлов на сохранения; баланс и работоспособность при запуске игры. Для этого нужны локальные файлы целевой версии HOI4 и игровой тест.

