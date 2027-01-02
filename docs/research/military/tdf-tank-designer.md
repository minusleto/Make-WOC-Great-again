# Танковый конструктор TDF: разбор для переноса в WOC

> Тип: исследование · статус: активный · срез: по коду · ведёт: Claude · главный по теме: этот документ · проверено 1.01.2027: место и ссылки (факты не перепроверялись)

Источник: `minusleto/Make-TDF-Great-Again`, коммит `992b572`. Пути без префикса — от `mdredux/` TDF; пути с `WOC:` — от корня WOC (ветка `combat/1988`, `a50964ec`).

**Всё получено чтением файлов и скриптами. В игре ничего не проверялось.** Поведение движка, не видное из файлов, помечено словом «гипотеза».

Сокращения: `tank:N` — `common/units/equipment/modules/MD_tank_modules.txt`, строка N; `arty:N` — `.../MD_arty_modules.txt`.

## 1. Как устроено

### 1.1. Шасси

| Что | Где |
|---|---|
| Архетип ОБТ `medium_tank_chassis`: `type = armor`, 14 слотов, лимиты, модули по умолчанию, улучшения, базовые статы | `common/units/equipment/MD_tank_chassis.txt:580–802` |
| Пять корпусов `medium_tank_chassis_0…4`, все с `module_slots = inherit` | там же: 805, 822, 848, 872, 898 |
| У всех корпусов `year = 1922`; реальные годы задают только технологии | там же: 809, 826, 852, 876, 902 |
| `heavy_tank_chassis` отдан под вертолёты, это не тяжёлый танк | там же: 2; `common/units/MD_land_units.txt:1937` |
| Роли строятся копиями архетипа через `duplicate_archetypes` | `common/units/equipment/MD_x_tank_chassis.txt:1–63` |
| `tank_chassis.txt` и `modules/00_tank_modules.txt` пустые: вытесняют ванильные файлы (гипотеза: по совпадению имени) | оба файла, 0 строк |

Копии архетипа:

| Роль | Архетип | `type` | `MD_x_tank_chassis.txt` |
|---|---|---|---|
| ЗСУ / ЗРК | `medium_tank_aa_chassis` | armor anti_air | 11–18 |
| САУ | `medium_tank_artillery_chassis` | armor artillery | 20–27 |
| Лёгкий танк / разведка | `medium_tank_destroyer_chassis` | armor anti_tank | 29–35 |
| БТР | `medium_tank_amphibious_chassis` | armor amphibious | 37–44 |
| БМП | `medium_tank_flame_chassis` | armor flame | 46–53 |
| РСЗО | `medium_tank_rocket_chassis` | armor rocket | 55–62 |
| Транспортный вертолёт | `heavy_tank_amphibious_chassis` | armor amphibious | 3–9 |

Имена `destroyer`, `flame`, `amphibious` — движковые ярлыки, а не назначение машины.

### 1.2. Слоты

Все строки — `common/units/equipment/MD_tank_chassis.txt`.

| Слот | Обяз. | Категории на шасси | Строки | Что добавляют модули |
|---|---|---|---|---|
| `main_armament_slot` | да | ракетные, арт., ЗА, танковые пушки, автопушки, штурмовые, лёгкое вооружение БМП/БТР | 593–608 | особые танковые орудия (из башни) |
| `secondary_armament_slot` | нет | пусто | 609–613 | спаренные пулемёт/пушка, ПТУР, ЗРК ближнего действия |
| `turret_type_slot` | да | `tank_turret_type` | 614–619 | то же из модулей заряжания |
| `suspension_type_slot` | да | колёсная и три гусеничных | 620–628 | — |
| `armor_type_slot` | нет | алюминий, сталь, композиты, стелс | 629–638 | NERA (из башни) |
| `engine_type_slot` | да | дизель, турбина, электро, бензин | 639–647 | — |
| `reload_type_slot` | да | заряжание, пусковые | 648–654 | то же из орудия |
| `special_type_slot_1…3` | нет | спец., защита, дым, зенитный, ДЗ, разнесённая, дроны | 655–690 | ПТУР, доп. двигатель, удлинённый ствол, боеприпасы арт. |
| `special_type_slot_4` | нет | `tank_battlestation_module` | 691–696 | радар и оптика ЗСУ |
| `special_type_slot_5` | нет | `tank_special_module` | 697–702 | переделки арт. орудий |
| `special_type_slot_6` | нет | ДЗ и разнесённая броня | 703–709 | — |
| `ammunition_load_slot` | да | пусто | 710–714 | боеприпасы по типу орудия |

- Лимиты `module_count_limit`: 717–772. Модули по умолчанию: 774–781. Улучшения: 783–787.
- Модули расширяют слоты своим блоком `allowed_module_categories`, поэтому часть слотов на шасси пуста.
- `tank_defense_module` разрешён в слотах (659, 671, 683), но ни одного модуля этой категории нет.

### 1.3. Категории модулей

| Категория | Модулей | Где (tank/arty:строки) | `forbid_equipment_type*` |
|---|---|---|---|
| `art_gun_module` | 5 | arty:4–242 | amphibious, armor, flame |
| `art_rocket_module` | 5 | arty:303–536 | amphibious, armor, flame |
| `artillery_light_ammo` | 5 | arty:594–717 | — |
| `artillery_medium_ammo` | 5 | arty:749–872 | — |
| `artillery_heavy_ammo` | 5 | arty:904–1027 | — |
| `medium_gun_conversion_type` | 3 | arty:1061–1099 | — |
| `medium_rocket_conversion_type` | 2 | arty:1119–1136 | — |
| `artillery_special_ammo` | 21 | arty:1154–1559 | — |
| `medium_gun_feature_module` | 6 | arty:1580–1684 | — |
| `missile_launcher_systems` | 1 | arty:1704–1704 | amphibious, armor, flame |
| `spaa_missile_systems` | 5 | arty:1755–1870 | — |
| `spaa_short_range_missile_systems` | 5 | arty:1898–2002 | — |
| `spaa_long_range_missile_systems` | 5 | arty:2027–2130 | — |
| `spaa_autocannon_systems` | 10 | arty:2156–2777 | armor |
| `spaa_light_autocannon_systems` | 5 | arty:2380–2545 | — |
| `autocannon_ammo` | 20 | arty:2825–5469 | у части: armor |
| `spaa_radar_systems` | 5 | arty:2937–3024 | — |
| `spaa_optical_guidance_systems` | 5 | arty:3047–3134 | — |
| `tank_diesel_engine_type` | 7 | tank:4–213 | — |
| `tank_turbine_engine_type` | 6 | tank:249–425 | — |
| `tank_electric_engine_type` | 2 | tank:461–491 | — |
| `afv_gasoline_engine_type` | 3 | tank:522–601 | — |
| `tank_small_main_armament` | 4 | tank:642–782 | amphibious, armor |
| `tank_small_medium_main_armament` | 8 | tank:830–1196 | amphibious, flame |
| `tank_large_main_armament` | 3 | tank:1252–1353 | amphibious, flame |
| `assault_gun` | 4 | tank:1404–1570 | amphibious, armor |
| `autocannon_vehicle` | 8 | tank:1626–1994 | armor |
| `tank_turret_type` | 6 | tank:2048–2266 | у части: amphibious, anti_air, anti_tank, artillery, flame, rocket |
| `ifv_turret_type` | 4 | tank:2073–2140 | — |
| `tank_suspension_type_light` | 2 | tank:2308–2331 | armor |
| `tank_suspension_type_wheeled` | 2 | tank:2359–2432 | armor |
| `tank_suspension_type_med` | 2 | tank:2387–2408 | — |
| `tank_suspension_type_heavy` | 2 | tank:2456–2483 | amphibious, anti_tank |
| `tank_armor_type` | 3 | tank:2517–2552 | — |
| `tank_heavy_armor_type` | 4 | tank:2570–2653 | amphibious, anti_air, anti_tank, artillery, rocket |
| `light_afv_armor_type` | 3 | tank:2681–2725 | armor |
| `light_afv_heavy_armor_type` | 4 | tank:2748–2833 | — |
| `tank_stealth_armor` | 4 | tank:2862–2925 | — |
| `tank_battlestation_module` | 6 | tank:2949–3058 | — |
| `tank_smoke_module` | 7 | tank:3081–5598 | — |
| `tank_additional_armor_era` | 4 | tank:3191–3274 | — |
| `tank_additional_armor_spaced` | 4 | tank:3302–3483 | — |
| `tank_nera_armor_type` | 3 | tank:3392–3452 | amphibious, anti_air, anti_tank, artillery, rocket |
| `light_afv_apc_main_armament` | 5 | tank:3515–3696 | у части: armor |
| `tank_special_module` | 7 | tank:3739–5626 | у части: anti_air, anti_tank, armor, artillery, rocket |
| `tank_reload_module` | 3 | tank:3752–3799 | — |
| `tank_reload_external_module` | 5 | tank:3827–3991 | amphibious, anti_tank, armor, artillery, flame |
| `tank_atgm_module` | 5 | tank:4030–4117 | — |
| `tank_aa_module` | 1 | tank:4140–4140 | — |
| `tank_longer_gun_category` | 3 | tank:4159–4191 | — |
| `tank_auxiliary_electric_engine_module` | 2 | tank:4210–4225 | — |
| `tank_support_drone_module` | 2 | tank:4241–4256 | — |
| `afv_atgm_module` | 5 | tank:4273–4364 | — |
| `light_afv_coax_mg` | 4 | tank:4476–4553 | — |
| `light_afv_coax_gun` | 4 | tank:4579–4659 | — |
| `tank_large_special_main_armament` | 4 | tank:4686–4807 | — |
| `main_gun_ammo` | 15 | tank:4865–5171 | — |
| `special_ammo` | 1 | tank:4969–4969 | — |
| `machine_gun_ammo` | 5 | tank:5489–5576 | — |

Ограничения по типу машины задаются на модуле. Запреты на `armor` везде записаны как `forbid_equipment_type_exact_match` (пример: `autocannon_vehicle`, tank:1631), поэтому копии с типом `armor flame` и `armor anti_tank` они не должны задевать (гипотеза по семантике движка). Точная семантика `allow_equipment_type` (ограничение или добавление типа) из файлов не следует — гипотеза, проверять в игре.

### 1.4. Открытие технологиями

- Две папки: `armour_folder` без No Step Back и `nsb_armour_folder` с ним (`common/technology_tags/00_technology.txt:235–246`).
- С DLC: `common/technologies/NSB_armor.txt`. Корни: `mbt_tech_ops`:51, `tank_components_tech`:387, `armor_tech`:681, `early_cold_war_ammo`:1070, `diesel_engine_tech`:1235, `small_medium_gun_tech`:1749, `small_autocannon_tech`:2098.
- `mbt_tech_ops` открывает танковые, мех-, САУ- и вертолётные подразделения (56–78). `mbt_tech`:101 открывает все корпуса поколения 0 (114–122) и стартовые модули (123 и далее).
- `mbt_tech` требует особый проект `sp:sp_armoured_vehicle_project` (108–112), а проект сам требует DLC (`common/special_projects/projects/tank_module_projects.txt:3–4`).
- Часть модулей открывают только особые проекты из того же файла (стелс-броня, дроны, рельсотроны, лазеры).
- Модули артиллерии и ПВО лежат в тех же категориях, открываются также `NSB_artillery.txt` и `NSB_anti_air.txt`.
- Без DLC: `common/technologies/armor.txt` открывает готовые `MBT_*` (93–298), `APC_*` (333–573), `IFV_*` (610–851), `Rec_tank_*` (885–1132).
- Готовая техника определена в `MD_x_tank_chassis.txt` под теми же архетипами: `APC_1`:82, `IFV_1`:371, `SP_Anti_Air_0`:710, `SP_arty_0`:897, `SP_R_arty_0`:1153, `MBT_1`:1408, `Rec_tank_0`:1675. Поэтому один батальон принимает и проект из конструктора, и готовую машину.

### 1.5. Подразделения

Все требуют архетип в `need` (`common/units/MD_land_units.txt`): `armor_Bat`:2245, `L_arm_Bat`:2342, `armor_Comp`:2441, `Mech_Inf_Bat`:601, `Arm_Inf_Bat`:706, `SP_Arty_Bat`:3302, `SP_R_Arty_Bat`:3448, `SP_AA_Bat`:3596. Штабные роты — `MD_hq_support_companies.txt:1148–1955`.

### 1.6. Окна, значки, локализация

| Часть | Где | Замечание |
|---|---|---|
| Общее окно | `interface/tank_designer_view.gui`, `.gfx` | 14 позиций `pos_custom_module_slot_window_0…13` (121–191). В WOC 9: `WOC:interface/tank_designer_view.gui:136–180`. Гипотеза: без расширения часть слотов шасси TDF не поместится |
| Окна по архетипам и странам | `interface/equipmentdesigner/tanks/tank_chassis_medium_tank*.gui` | суффиксы `bra chi eng fra gah ger isr ita pol sov usa`; имена базовых файлов совпадают с WOC |
| Значки модулей | `interface/tank_modules_icons.gfx`, `artillery_modules_icons.gfx` | имя `GFX_EMI_<модуль>`, пример — `tank_modules_icons.gfx:439` |
| Чертежи | `interface/tank_modules_blueprint_overlay.gfx` (+ `_shared`) | `GFX_TM_<шасси>_<слот>` |
| Профили | `interface/tank_profiles.gfx` | |
| Категории/фильтры | `interface/tank_equipment_categories.gfx`; `common/units/equipment/tank_filters.txt:1–18` | фильтры TDF раскладывают роли по «лёгким/средним/тяжёлым» непоследовательно (3, 8, 13, 18) |
| Значки готовой техники по странам | `gfx/interface/equipmentdesigner/graphic_db/00_tank_icons.txt` (и `00_afv_`, `00_art_`, `00_mlrs_`) | лежат в `gfx/` в корне репозитория |
| Дерево технологий | `interface/countrytechtreeview.gui`: папка 537, корневые контейнеры 730–814 | имя контейнера `<корневая технология>_tree` |
| Локализация | `localisation/english/tank_modules_l_english.yml` (модули, корпуса 618–626); `equipment_l_english.yml:181, 187, 208–212` (архетипы, `mbt_equipment_N`); `MD_techs_l_english.yml` | у технологий `NSB_armor.txt` ключи и значки есть |

## 2. Минимальный согласованный набор для ОБТ

Здесь только машины с конструктором (No Step Back). Игроки без DLC получают готовую технику — см. `woc-tank-refs.md`, раздел 4. План этапа 1 (`WOC:docs/design/combat-1988.md:24`) кроме танков включает ББМ и БМП: для них к этому набору добавляются строки «ББМ» и «БМП» из раздела 3; копии корпуса для них в WOC уже есть (`WOC:common/units/equipment/x_tank_chassis.txt:75, 92`).

### 2.1. Что перенести

| № | Из TDF | В WOC | Правки при переносе |
|---|---|---|---|
| 1 | `MD_tank_chassis.txt:580–921` | вместо блоков `medium_tank_chassis*` в `WOC:common/units/equipment/tank_chassis.txt:240–469` | переименовать `derived_variant_name = mbt_equipment_N` (807, 824, 850, 874, 900): в WOC это ID техники (`WOC:common/units/equipment/mbt.txt:40–108`). Убрать `year = 1922` в пользу 1965/1975/1995; `_3`, `_4` не брать |
| 2 | `MD_x_tank_chassis.txt:1–63` | **не переносить** | в WOC копии `medium_tank_*` уже объявлены (`WOC:common/units/equipment/x_tank_chassis.txt:4`), повтор даст дубли |
| 3 | модули из списка 2.2 | новый файл `WOC:common/units/equipment/modules/` | ID и категории, совпадающие с WOC, развести (см. 2.3) |
| 4 | `upgrades/MD_land_upgrades.txt:335–407` (три `tank_nsb_*`) | вместо `WOC:common/units/equipment/upgrades/land_upgrades.txt:3–84` | брать только эти блоки: `tank_gun_upgrade` и др. уже есть (`WOC:...land_upgrades.txt:85–128`). Затронет и старые шасси WOC |
| 5 | из `NSB_armor.txt`: `mbt_tech`…`_2`, `tank_components_tech`…`_3`, `era_tech`, `_2`, `armor_tech`, `_2`, `nera_armor_tech_1`, `defensive_systems`…`_3`, `*_ammo` (2), двигатели и орудия до 2000 | `WOC:common/technologies/NSB_armor.txt` | убрать `allow` (108–112), `enable_subunits` (56–78), копии ролей этапа 2 и БТР (116–118, 121; ББМ и БМП в 119–120 оставить), несуществующие ID (раздел 5); заменить `CAT_*`; перенести `@`-переменные позиций из начала файла |
| 6 | `interface/tank_designer_view.gui`, `equipmentdesigner/tanks/tank_chassis_medium_tank.gui` | те же пути | сверить с версией игры 1.19.2: окно WOC расположено иначе (гипотеза: версия TDF старее) |
| 7 | `interface/tank_modules_icons.gfx`, `tank_modules_blueprint_overlay*.gfx`, `tank_profiles.gfx`, `tank_equipment_categories.gfx` | **отдельными файлами с префиксом**, не поверх WOC | замена файлов уберёт значки ванильных модулей, нужных старым шасси |
| 8 | текстуры из `gfx/`, на которые ссылаются п. 6–7 | `WOC:gfx/` | брать по списку `textureFile`, не каталогом |
| 9 | `countrytechtreeview.gui:730–814` | `WOC:interface/countrytechtreeview.gui:854–870` заменить | иначе новые корни дерева не отрисуются (гипотеза) |
| 10 | ключи локализации из п. 1, 3, 5 | `WOC:localisation/replace/` | |
| 11 | по желанию `common/defines/MD_defines.lua:234–236` | `WOC:common/defines/` | стоимость опыта за замену модулей |

Не нужно для первого шага: `history/`, `common/ai_equipment/` TDF (страны и ID другие), MIO, особые проекты, вертолёты.

### 2.2. Модули ОБТ до 2000 года (71 штук)

Отобраны скриптом: категория не артиллерийская, не зенитная и не ракетная; модуль не запрещён для `armor`; открывается технологией со `start_year` ≤ 2000. Это кандидаты, окончательный состав зависит от того, как движок читает `allow_equipment_type` (гипотеза).

- `tank_diesel_engine_type`: `tank_diesel_engine_gen1` (tank:4, 1965), `tank_diesel_engine_gen2` (tank:38, 1975), `tank_diesel_engine_gen3` (tank:73, 1985), `tank_diesel_engine_gen4` (tank:108, 1995)
- `tank_turbine_engine_type`: `tank_gas_turbine_engine_gen1` (tank:249, 1975), `tank_gas_turbine_engine_gen2` (tank:285, 1985), `tank_gas_turbine_engine_gen3` (tank:320, 1995)
- `afv_gasoline_engine_type`: `afv_gasoline_engine_gen1` (tank:522, 1965), `afv_gasoline_engine_gen2` (tank:561, 1975), `afv_gasoline_engine_gen3` (tank:601, 1985)
- `tank_small_medium_main_armament`: `tank_small_medium_cannon` (tank:830, 1945), `tank_small_medium_cannon_2` (tank:877, 1985), `tank_medium_cannon` (tank:1033, 1965), `tank_medium_cannon_2` (tank:1086, 1985)
- `tank_large_main_armament`: `tank_large_cannon` (tank:1252, 1995)
- `tank_turret_type`: `tank_base_tank_turret` (tank:2048, 1965), `tank_soviet_turret` (tank:2162, 1965), `tank_no_turret` (tank:2183, 1965), `tank_oscillating_turret` (tank:2211, 1965), `tank_unmanned_turret` (tank:2234, 1995)
- `tank_suspension_type_med`: `tank_torsion_bar_suspension_medium` (tank:2387, 1965), `tank_pneumatic_suspension_medium` (tank:2408, 1965)
- `tank_suspension_type_heavy`: `tank_torsion_bar_suspension_heavy` (tank:2456, 1965), `tank_pneumatic_suspension_heavy` (tank:2483, 1965)
- `tank_armor_type`: `tank_steel_armor_gen1` (tank:2517, 1965), `tank_steel_armor_gen2` (tank:2534, 1995)
- `tank_heavy_armor_type`: `tank_composite_armor_gen1` (tank:2570, 1965), `tank_composite_armor_gen2` (tank:2597, 1985)
- `light_afv_heavy_armor_type`: `afv_composite_armor_gen1` (tank:2748, 1965), `afv_composite_armor_gen2` (tank:2775, 1985)
- `tank_battlestation_module`: `tank_battlestation_1` (tank:2949, 1965), `tank_battlestation_2` (tank:2970, 1975), `tank_battlestation_2_thermal` (tank:2992, 1975), `tank_battlestation_3` (tank:3014, 1995)
- `tank_smoke_module`: `smoke_launchers` (tank:3081, 1970), `smoke_launchers_2` (tank:3098, 1980), `smoke_launchers_3` (tank:3115, 1995)
- `tank_additional_armor_era`: `reactive_armor_gen1` (tank:3191, 1975), `reactive_armor_gen2` (tank:3218, 1985)
- `tank_additional_armor_spaced`: `spaced_armor_gen1` (tank:3302, 1965), `spaced_armor_gen2` (tank:3331, 1985)
- `tank_nera_armor_type`: `nera_armor_gen1` (tank:3392, 1985)
- `light_afv_apc_main_armament`: `bush_tank_mg` (tank:3696, 1965)
- `tank_special_module`: `wet_ammo_storage` (tank:3739, 1980), `afv_gun_ports` (tank:4388, 1965), `afv_mine_protection` (tank:4404, 1965), `afv_reverse_doors` (tank:4419, 1965), `front_mounted_engine` (tank:5611, 1975), `tank_dozer_blades` (tank:5626, 1965)
- `tank_reload_module`: `manual_loading` (tank:3752, 1965), `automatic_loading` (tank:3773, 1965), `revolver_magazine` (tank:3799, 1965)
- `tank_atgm_module`: `smoothbore_atgm_gen1` (tank:4030, 1965), `smoothbore_atgm_gen2` (tank:4051, 1985)
- `tank_longer_gun_category`: `tank_longer_gun` (tank:4159, 1965), `additional_mg` (tank:4178, 1965), `crows_mg` (tank:4191, 1995)
- `tank_auxiliary_electric_engine_module`: `tank_aux_engine` (tank:4210, 1975), `tank_aux_engine_2` (tank:4225, 1995)
- `afv_atgm_module`: `afv_atgm_gen1` (tank:4273, 1965), `afv_atgm_gen2` (tank:4295, 1985)
- `light_afv_coax_gun`: `afv_coax_autocannon` (tank:4579, 1945), `afv_coax_autocannon_2` (tank:4605, 1975)
- `main_gun_ammo`: `mixed_main_ammo_1` (tank:4865, 1970), `mixed_main_ammo_2` (tank:4885, 1985), `anti_infantry_main_ammo_1` (tank:4984, 1970), `anti_infantry_main_ammo_2` (tank:5004, 1985), `anti_armor_main_ammo_1` (tank:5088, 1970), `anti_armor_main_ammo_2` (tank:5108, 1985)
- `machine_gun_ammo`: `machine_gun_ammo_1` (tank:5489, 1970), `machine_gun_ammo_2` (tank:5510, 1985)

### 2.3. Зависимости

| Зависимость | Что есть | Что сделать |
|---|---|---|
| Характеристики | только обычные статы техники; `dlc`, триггеров и `country_modifiers` в `MD_tank_modules.txt` нет; есть `parent`, `xp_cost`, `sfx`, `manpower` | модификаторы переносить не нужно |
| Ресурсы | ванильный набор (`common/resources/`: oil, aluminium, rubber, tungsten, steel, chromium) | ничего |
| Теги технологий | `CAT_armor`, `CAT_tanks`, `CAT_mbt` и др. (`NSB_armor.txt:95–97`; `technology_tags/00_technology.txt:12–26`) | в WOC их нет: заменить на `armor`, `cat_medium_armor`, `mio_cat_tech_*` (образец — `WOC:common/technologies/armor.txt:80–85`), иначе пропадут бонусы фокусов и MIO |
| Триггеры | только `is_special_project_completed` (`NSB_armor.txt:110`) | убрать |
| DLC | No Step Back: папка дерева и конструктор | без DLC нужна готовая техника |
| Совпадающие ID модулей | `smoke_launchers` (tank:3081 / `WOC:…/00_tank_modules.txt:1454`), `tank_medium_cannon` (1033/923), `_2` (1086/951), `tank_small_cannon` (642/857), `_2` (688/878), `wet_ammo_storage` (3739/1483) | переименовать в одном из наборов |
| Совпадающие категории | `tank_armor_type`, `tank_small_main_armament`, `tank_special_module` | переименовать в наборе TDF, иначе в слоты ОБТ попадут модули 1930-х, а в старые шасси — новые |
| Совпадающие технологии | `armor_tech_2…4`: `NSB_armor.txt:883–956` и `WOC:common/technologies/NSB_armor.txt:1399–1520` | удалить ванильную ветку брони или переименовать |
| Масштаб цифр | `MBT_1`: броня 30, `ap_attack` 50, цена 2.25 (`MD_x_tank_chassis.txt:1408–1452`); в WOC `mbt_equipment_1`: 80, 100, 18 (`WOC:…/mbt.txt:51–62`), поколение IV — 190 и 215 (120, 123) | **пересчитать статы модулей и корпусов**, иначе проекты из конструктора будут намного слабее готовой техники WOC (сравнение исходных цифр; броня новых танков WOC 80–190 названа и в `WOC:docs/design/combat-1988.md:67`; итог в игре — гипотеза) |

## 3. Что добавляется потом

| Класс | Архетип (копия) | Подразделения `MD_land_units.txt` | Модули | Технологии и окна |
|---|---|---|---|---|
| БМП | `medium_tank_flame_chassis` | `Arm_Inf_Bat`:706, `Arm_Recce_Comp`:2766 | `light_afv_apc_main_armament` (tank:3515–3696), `autocannon_vehicle` (1626–1994), алюминий (2681–2725), `afv_atgm_module` (4273–4364), бензиновые (522–601), колёсная подвеска, десант и амбразуры (4388–4438). Башни `ifv_*` (2073–2140) не работают | `big_autocannon_tech`:2217, `small_autocannon_tech`:2098; `tank_chassis_medium_tank_flame*.gui` |
| БТР | `medium_tank_amphibious_chassis` | `Mech_Inf_Bat`:601, `Mech_Recce_Comp`:2680 | то же, в основном пулемёты | `*_amphibious*.gui` |
| ББМ / лёгкие танки | `medium_tank_destroyer_chassis` | `L_arm_Bat`:2342, `armor_Recce_Comp`:2852 | `assault_gun` (1404–1570), `tank_small_main_armament` (642–782) | `assault_gun_tech`:2327; `*_destroyer*.gui` |
| САУ | `medium_tank_artillery_chassis` | `SP_Arty_Bat`:3302, `SP_Arty_Battery`:3400 | `art_gun_module` (arty:4–242), боеприпасы (594–1559), переделки (1061–1099), особенности (1580–1684) | `NSB_artillery.txt`; `artillery_modules_icons.gfx`; `*_artillery*.gui` |
| РСЗО | `medium_tank_rocket_chassis` — **в WOC копии нет, добавить** (`MD_x_tank_chassis.txt:55–62`) | `SP_R_Arty_Bat`:3448, `_Battery`:3548 | `art_rocket_module` (arty:303–536), `tank_reload_external_module` (tank:3827–3991), переделки (arty:1119–1136) | `NSB_artillery.txt`; `*_rocket*.gui` |
| ЗСУ / ЗРК | `medium_tank_aa_chassis` | `SP_AA_Bat`:3596, `_Battery`:3690 | `spaa_*` (arty:1755–3134), `missile_launcher_systems` (1704), боеприпасы автопушек (2825–5469) | `NSB_anti_air.txt`; `*_aa*.gui` |

Башни БМП, ББМ и БТР — обычные танковые (`tank_turret_type`, tank:2048–2266): в дизайнах `TDF:history/countries` и `common/ai_equipment` корпуса `flame`, `destroyer`, `amphibious` берут `tank_base_tank_turret` и другие из этой категории. Запрет по типу есть только у `tank_heavy_tank_turrets` (tank:2266).

Для каждого класса нужны также: батальон в WOC с `need` на этот архетип (сейчас `ifv_equipment`, `mechanized_equipment`, `afv_equipment`), корни дерева в GUI, локализация, дизайны ИИ.

## 4. Что вне 1965–2000

**Раньше 1965.** Технологии `mbt_tech_ops`:51, `small_medium_gun_tech`:1749, `small_autocannon_tech`:2098 имеют `start_year = 1945`, но открывают стартовые вещи: `tank_small_cannon`, `tank_small_medium_cannon`, `small_autocannon`, `afv_coax_autocannon`, `spaa_naval_cannon_1`. Их стоит не выбрасывать, а выдать изученными на 1988. То же `Early_APC` (`armor.txt:24`, 1945).

**Позже 2000.** Технологии: `mbt_tech_3`:284 (2020), `_4`:343 (2035); `tank_components_tech_4`:511, `_5`:543; `era_tech_3`:628, `_4`:657; `armor_tech_3`:925, `_4`:956; `nera_armor_tech_2`:1017, `_3`:1046; `defensive_systems_4`:807, `_5`:851; `modern_ammo`:1138 и новее; `diesel_engine_tech_5…7`:1362–1420; `turbine_engine_tech_4…6`:1532–1590; `electric_engine_tech_3…4`:1680–1717; орудийные и автопушечные ступени 2005–2035. Готовые: `MBT_5`:219 (2015), `MBT_7`, `_8` и аналоги `APC`/`IFV` 2005+.

Модули с годом открытия позже 2000:

- **2005** (38): `art_med_gun_gen3` (arty:122), `art_med_rocket_gen3` (arty:420), `artillery_light_ammo_3` (arty:655), `artillery_medium_ammo_3` (arty:810), `artillery_heavy_ammo_3` (arty:965), `smoke_ammo_2` (arty:1174), `fire_ammo_2` (arty:1235), `cluster_ammo_2` (arty:1296), `laser_guided_ammo_2` (arty:1356), `rocket_assisted_ammo_2` (arty:1415), `mine_ammo_2` (arty:1476), `heat_ammo_2` (arty:1539), `burst_fire_gun_medium_gen2` (arty:1601), `spaa_missiles_3` (arty:1812), `spaa_short_range_missiles_3` (arty:1950), `spaa_long_range_missiles_3` (arty:2078), `spaa_autocannon_3` (arty:2245), `spaa_light_autocannon3` (arty:2463), `proximity_fuze_autocannon_ammo_3` (arty:2868), `spaa_radar_gen3` (arty:2980), `tank_diesel_engine_gen5` (tank:143), `tank_gas_turbine_engine_gen4` (tank:355), `tank_small_cannon_3` (tank:735), `tank_small_medium_cannon_3` (tank:926), `tank_composite_armor_gen3` (tank:2625), `afv_composite_armor_gen3` (tank:2804), `reactive_armor_gen3` (tank:3246), `spaced_armor_gen3` (tank:3361), `nera_armor_gen2` (tank:3421), `smoothbore_atgm_gen3` (tank:4073), `afv_atgm_gen3` (tank:4318), `mixed_main_ammo_3` (tank:4906), `anti_infantry_main_ammo_3` (tank:5025), `anti_armor_main_ammo_3` (tank:5129), `mixed_autocannon_ammo_3` (tank:5231), `anti_armor_autocannon_ammo_3` (tank:5330), `anti_infantry_autocannon_ammo_3` (tank:5429), `machine_gun_ammo_3` (tank:5532)
- **2015** (12): `spaa_optical_guidance_gen4` (arty:3112), `tank_diesel_engine_gen6` (tank:178), `tank_gas_turbine_engine_gen5` (tank:390), `tank_medium_cannon_3` (tank:1141), `tank_large_cannon_2` (tank:1302), `afv_assault_gun_3` (tank:1514), `small_autocannon_3` (tank:1731), `big_autocannon_3` (tank:1940), `tank_battlestation_4` (tank:3036), `hardkill_system_gen1` (tank:3134), `afv_coax_autocannon_3` (tank:4632), `defensive_jammers` (tank:5598)
- **2020** (4): `multiple_rounds_medium_gen2` (arty:1664), `tank_steel_armor_gen3` (tank:2552), `afv_alum_armor_gen3` (tank:2725), `afv_machine_gun_4` (tank:3650)
- **2025** (39): `art_med_gun_gen4` (arty:182), `art_med_rocket_gen4` (arty:479), `artillery_light_ammo_4` (arty:686), `artillery_medium_ammo_4` (arty:841), `artillery_heavy_ammo_4` (arty:996), `smoke_ammo_3` (arty:1195), `fire_ammo_3` (arty:1255), `cluster_ammo_3` (arty:1317), `laser_guided_ammo_3` (arty:1376), `rocket_assisted_ammo_3` (arty:1435), `mine_ammo_3` (arty:1498), `heat_ammo_3` (arty:1559), `burst_fire_gun_medium_gen3` (arty:1623), `spaa_missiles_4` (arty:1841), `spaa_short_range_missiles_4` (arty:1976), `spaa_long_range_missiles_4` (arty:2104), `spaa_autocannon_4` (arty:2290), `spaa_light_autocannon4` (arty:2504), `spaa_naval_cannon_4` (arty:2729), `proximity_fuze_autocannon_ammo_4` (arty:2890), `spaa_radar_gen4` (arty:3002), `tank_gas_turbine_engine_gen6` (tank:425), `tank_electric_engine_gen1` (tank:461), `tank_small_cannon_4` (tank:782), `tank_small_medium_cannon_4` (tank:979), `afv_assault_gun_4` (tank:1570), `small_autocannon_4` (tank:1783), `big_autocannon_4` (tank:1994), `reactive_armor_gen4` (tank:3274), `smoothbore_atgm_gen4` (tank:4095), `afv_atgm_gen4` (tank:4341), `afv_coax_autocannon_4` (tank:4659), `mixed_main_ammo_4` (tank:4927), `anti_infantry_main_ammo_4` (tank:5046), `anti_armor_main_ammo_4` (tank:5150), `mixed_autocannon_ammo_4` (tank:5251), `anti_armor_autocannon_ammo_4` (tank:5350), `anti_infantry_autocannon_ammo_4` (tank:5449), `machine_gun_ammo_4` (tank:5554)
- **2030** (1): `multiple_rounds_medium_gen3` (arty:1684)
- **2035** (31): `art_med_gun_gen5` (arty:242), `art_med_rocket_gen5` (arty:536), `artillery_light_ammo_5` (arty:717), `artillery_medium_ammo_5` (arty:872), `artillery_heavy_ammo_5` (arty:1027), `spaa_missiles_5` (arty:1870), `spaa_short_range_missiles_5` (arty:2002), `spaa_long_range_missiles_5` (arty:2130), `spaa_autocannon_5` (arty:2335), `spaa_light_autocannon5` (arty:2545), `proximity_fuze_autocannon_ammo_5` (arty:2912), `spaa_radar_gen5` (arty:3024), `spaa_optical_guidance_gen5` (arty:3134), `tank_diesel_engine_gen7` (tank:213), `tank_electric_engine_gen2` (tank:491), `tank_medium_cannon_4` (tank:1196), `tank_large_cannon_3` (tank:1353), `tank_composite_armor_gen4` (tank:2653), `afv_composite_armor_gen4` (tank:2833), `tank_battlestation_5` (tank:3058), `hardkill_system_gen2` (tank:3162), `nera_armor_gen3` (tank:3452), `smoothbore_atgm_gen5` (tank:4117), `afv_atgm_gen5` (tank:4364), `mixed_main_ammo_5` (tank:4948), `anti_infantry_main_ammo_5` (tank:5067), `anti_armor_main_ammo_5` (tank:5171), `mixed_autocannon_ammo_5` (tank:5271), `anti_armor_autocannon_ammo_5` (tank:5370), `anti_infantry_autocannon_ammo_5` (tank:5469), `machine_gun_ammo_5` (tank:5576)
- **2045** (1): `spaa_naval_cannon_5` (arty:2777)

Модули только из особых проектов (стелс, дроны, рельсотроны, лазеры, КАЗ-пуски) тоже не нужны. КАЗ `hardkill_system_gen1` (tank:3134, 2015) — позже периода.

## 5. Сломано или ссылается на отсутствующее

| Проблема | Где |
|---|---|
| Открываются несуществующие `additional_machine_guns`, `coax_machine_gun`, `_2…4` | `NSB_armor.txt:126–127, 203, 258, 317` |
| Настоящие `afv_coax_machine_gun*` не открываются ни одной технологией, хотя используются | tank:4476–4553; `history/countries/SWE - Sweden.txt:723`, `TML - Tamil Eelam.txt:54`, `common/ai_equipment/generic_afv.txt:492`, `FRA_tank.txt:418` |
| Лимит на несуществующий `additional_machine_guns` | `MD_tank_chassis.txt:753–756` |
| Не определены `art_battlestation_gen1…5`, `spaa_battlestation_gen1…5` | `NSB_armor.txt:390–547` |
| Не определён `afv_small_medium_cannon` | `NSB_armor.txt:1753` |
| Не определены `light_tank_low_velocity_gun_3`, `_4` | `NSB_armor.txt:1825, 1856` |
| `direct_fire_conversion_medium` не открывается, но есть у Израиля | arty:1061; `history/countries/ISR - Israel.txt:938` |
| Башни `ifv_*_turret`: категория не входит ни в один слот, нет открытия, локализации и значков | tank:2073–2140 |
| `tank_stealth_armor_gen2` без открытия и локализации; `nera_armor_gen4` ещё и без значка | tank:2883, 3483 |
| Пустая категория `tank_defense_module` | `MD_tank_chassis.txt:659, 671, 683` |
| Нет текстур профилей `medium_tank_chassis_0_a…j`, `_1_e…j` ни в TDF, ни в WOC (гипотеза: возможно, есть в ваниле) | `interface/tank_profiles.gfx:4–65` |
| Нет текстуры `SPG3.dds` (Швеция) | `interface/Tank_Technologies.gfx:228` |
| `type` задан дважды у архетипа | `MD_tank_chassis.txt:584, 587` |
| `year = 1922` у всех корпусов | `MD_tank_chassis.txt:809–902` |
| В репозитории нет `descriptor.mod`, поэтому набор `replace_path` неизвестен | дерево коммита `992b572` |

Проверено и исправно: у всех слотов в танковых вариантах `history/countries` и танковых файлах `ai_equipment` TDF модули определены; значки модулей, кроме перечисленных, есть вместе с текстурами.

## 6. Не проверено

- Ничего не запускалось; `error.log` не смотрели.
- Не сверялись ванильные файлы игры (их нет в репозиториях): `equipment_groups`, ванильные `.gfx`/`.gui`, семантика `allow_equipment_type`.
- Локализация кроме английской и все ~670 ключей модулей по отдельности не разбирались.
