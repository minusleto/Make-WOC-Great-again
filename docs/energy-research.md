# Энергетика: что есть сейчас (ваниль в WOC и TDF)

Исследование к проекту [`energy-system.md`](energy-system.md). Статический разбор на 25 декабря 2026, игра не запускалась.

Срезы: WOC `main` `5876b81`, `economy-skeleton` `0b822f2`, `tech/tdf-economy-skeleton` `47a76b4`; TDF (`minusleto/Make-TDF-Great-Again`) `main` `fdd14f2`. Всё про TDF это класс **Внешнее**: идеи для проверки, не подтверждение механик WOC.

## 1. Ваниль в WOC

### Как она устроена

Уголь, который страна не продала, даёт энергию; энергию тратят гражданские, военные заводы и верфи. Чем больше заводов, тем дороже каждый. При нехватке выпуск падает от «запитанного» значения к базовому. Плотины и гражданские реакторы снижают спрос в своём штате ([dev corner](https://admin-forum.paradoxplaza.com/forum/developer-diary/dev-corner-thermodynamics.1803015), [вики: Patch 1.17.X](https://hoi4.paradoxwikis.com/Patch_1.17.X), **Ваниль**; dev corner описывает версию до релиза). Триггер `energy_ratio` (0..1) появился в 1.17.4.

### Следы в репозитории (**WOC**)

| Где | Что |
|---|---|
| `common/defines/00_defines.lua` | `ENERGY_RESOURCE = "coal"`, `RESOURCE_TO_ENERGY_COEFFICIENT = 9.0`, `BASE_COUNTRY_ENERGY_PRODUCTION = 10.0`, `ENERGY_SCALING_COST_BY_FACTORY_COUNT = 0.0225`, `BASE_ENERGY_COST = 0.25`, `ENERGY_COST_CAP = 6.6`, `ENERGY_SCALE_PER_TRADE_FACTORY_EXPORT = 0.25` |
| `history/states` | 1317 единиц угля в 137 штатах; нефть 1469 в 88 штатах; 3 плотины `dam` |
| `common/buildings/00_buildings.txt` | `affects_energy` у `infrastructure`, `commercial_nuclear_reactor`, `dam`, `dam_mountain`, `cataract_dam_mountain`, `energy_infrastructure` |
| там же | реакторы `nuclear_reactor`, `nuclear_reactor_heavy_water`, `commercial_nuclear_reactor` (группа `reactors`, 1 на штат) |
| `common/ideas/_economic.txt` | `factory_energy_consumption` в 9 идеях |
| `common/country_leader/00_traits.txt` | `factory_energy_consumption` (2), `production_speed_energy_infrastructure_factor` (3), `out_of_power_impact_factor` (1), бонусы углю |
| `common/technologies/industry.txt` | `energy_gain_factor` (2 технологии), `local_resources_coal_factor` (`excavation1`–`excavation5`), веса ИИ по углю и `energy_ratio` |
| прочее | `sabotaged_coal`, `sabotage_coal`, цели фракций на уголь |
| `interface/` | блок энергии в `countrystateview.gui`, `energy_ratio_anim` в `countryproductionlineview.gui`, уголь в `countrytradeview.gui` |

Старт по истории (**WOC**, подсчёт по `history/states`): всего 957 гражданских, 385 военных заводов и 167 верфей. Распределение угля и нефти по странам не соответствует 1988 году: уголь США 363, Великобритания 220, СССР 145, КНР 79; нефть США 687, СССР 158.

### Соседние ветки WOC

- `economy-skeleton` (энергетика от неё не зависит): расчёт раз в месяц, без циклов по штатам; `woc_econ_gdp` (старт по 1988 году, меняется от числа фабрик), казна `woc_econ_modify_treasury`, один динамический модификатор. Энергетики в ней нет.
- `tech/tdf-economy-skeleton`: перенесены ID, годы и иконки, включая `reactor1`–`reactor10`, `energy_efficiency` и `energy_efficiency2`–`9`, `fuel_efficiency` и `fuel_efficiency2`–`6`, `electrification_1`–`10`, ветку ВИЭ и батареи. Модификаторов нет.

## 2. TDF (**Внешнее**)

Пути от `mdredux/`.

### Где лежит

| Файл | Содержимое |
|---|---|
| `common/scripted_effects/!_energy_effects.txt` | спрос, выработка, топливо, штрафы, стартовые ТЭС, стройка |
| `common/scripted_guis/01_energy_gui.txt`, `interface/MD_energy_scripted.gui` | своё окно (1590 и 956 строк), в том числе продажа энергии и ядерного топлива |
| `common/modifier_definitions/energy_modifier_definitions.txt` | свои модификаторы `energy_*`, `fossil_*`, `nuclear_*` и т. д. |
| `common/dynamic_modifiers/!_energy_dynamic_modifiers.txt` | штраф за дефицит, ГЭС и геотермия штатов |
| `common/buildings/00_buildings.txt` | здания станций |
| `common/ideas/AA_law_nuclear_ideas.txt` | политика по атому: `non_nuclear_power`, `nuclear_energy`, `nuclear_power_def` и др. |
| `common/scripted_effects/00_money_system.txt` | подсчёт зданий по штатам внутри общего пересчёта |

### Как работает

- **Выключение ванили:** `ENERGY_RESOURCE = "oil"`, `RESOURCE_TO_ENERGY_COEFFICIENT = 200`, `BASE_COUNTRY_ENERGY_PRODUCTION = 100`, стоимость 0.01 и 0.0001. Угля в `common/resources` нет. Каждой стране в `on_startup` и помесячно выдаётся идея-костыль `coal_costilb_idea` (`on_actions/00_costili.txt`).
- **Единица:** ГВт. ТЭС (`fossil_powerplant`) 1 ГВт и 20 топлива в час; АЭС (`nuclear_reactor`) 3 ГВт и 20 ядерного топлива в неделю; ВИЭ (переделанный `synthetic_refinery`) 0,5 ГВт × случайный коэффициент; аккумуляторный парк 100 ГВт·ч.
- **Спрос:** население × ВВП на душу, плюс здания (гражданские 0,4; офисы 0,25; агрорайоны 0,1; военные и верфи 0,4; резиновые 0,8), всё × 1,25.
- **Штраф:** до −50% к стройке, исследованиям, выпуску заводов и верфей; стабильность зависит от ВВП на душу; налоги до −30%.
- **Топливо ТЭС и населения** вычитается из военного топлива через `base_fuel_gain`; при пустых запасах отдельная идея: −50% стабильности и налогов.
- **Ядерное топливо:** заводы обогащения (200 топлива в неделю на единицу), запас на старте 2500 на реактор, торговля между странами.
- **Такты:** `energy_on_daily` каждый день у каждой страны; `ingame_update_setup` (включает расчёт энергии и обход контролируемых штатов) раз в неделю.

Эти числа прочитаны в скриптах; как они складываются в игре, не проверялось.

Обогатительные мощности в TDF это не здание, а переменная `enrichment_facilities`, которую растит кнопка в окне. Выработка АЭС режется только при пустом запасе: в отношении производства топлива к расходу. Урановой руды в `main` нет; прототип ресурса `uranium` лежит в ветке `feature/uranium-resource` (`cd5c1d3`).

### ВИЭ, гидро и геотермия

- **Здание ВИЭ** `synthetic_refinery`: `base_cost = 35000`, 0,5 ГВт на уровень, до 20 на штат.
- **Коэффициент штата:** `state_renewable_capacity_factor_modifier_var` в `history/states` (задан в 435 штатах, 0,05..0,6, медиана 0,3), выдаётся модификатором `renewable_capacity_factor_dyn_mod`.
- **Случайная выработка:** `random_renewable_variable_calculation` на старте и в `on_monthly` берёт для контролируемых штатов число от коэффициента до 1.
- **Сумма** считается обходом штатов в `00_money_system.txt`: уровни × 0,5 × случайное число, плюс минимум и максимум для окна.
- **Технологии:** `early_renewables` (1990) и следующие дают по `renewable_energy_gain_multiplier = 0.3`; первые две ещё `production_speed_synthetic_refinery_factor = 0.60`.
- **Гидро и геотермия:** переменные штата (`hydroelectric_energy_production_var`, 237 штатов; `geothermal_energy_production_var`, 35) и динамические модификаторы, без здания. Расширение эффектом `add_hydroelectric_energy_production_effect`.
- **Накопление:** аккумуляторные парки и ёмкость ГЭС, суточный баланс запасённой энергии.

### Перенос коэффициентов на штаты WOC

Номера и состав штатов в модах разные. Номера провинций общие: 10246 из 10254 провинций WOC есть и в TDF. Если брать коэффициент по большинству провинций штата, его получают 427 из 1048 штатов WOC. Есть и расхождения (часть провинций штата Moscow Area в TDF лежит в африканских штатах), поэтому перенос нужно выборочно проверить по карте.

### Что берём и что нет

| Приём TDF | Решение | Почему |
|---|---|---|
| Обход штатов для подсчёта зданий и ВИЭ | берём, раз в месяц | без него не учесть коэффициент штата |
| Здание даёт свой `country_modifiers` | нет | при обходе штатов хватает `building_level@` |
| Кап штрафа и отдельный динамический модификатор | берём, кап ниже | привычный масштаб ванили около −20..25% |
| Технологии КПД и эффективности | берём, передатировать | готовые ID и иконки в ветке технологий |
| Идея политики по атому | берём, 3 положения | важно для 1988 |
| `ENERGY_RESOURCE = "oil"` | нет | уголь теряет смысл |
| Расход военного топлива | нет | гражданская энергетика ломает военную логистику |
| ВИЭ: коэффициент штата, случайная выработка, технологии | берём (решение владельца) | своё здание: в WOC `synthetic_refinery` это производство резины (`local_resources_rubber = 1`, **WOC**) |
| Гидро и геотермия числом на штат | берём | то же решение |
| Ежедневный и еженедельный пересчёт | нет | лишняя нагрузка |
| Обогащение и запас топлива АЭС | берём (решение владельца) | заводы зданием, без торговли, расчёт раз в месяц |
| Контракты на энергию и топливо, батареи | нет | микроменеджмент; накопление не имеет смысла при месячном балансе |
| Старт 2000 года в данных и технологиях | нет | у WOC 1988 |

## 3. Чего не знаем

- Как движок считает спрос при нулевых дефайнах (формула не опубликована в найденных источниках).
- Читается ли `modifier@` для ванильных энергетических модификаторов.
- Уменьшается ли `building_level@` у повреждённого здания.
- Совпадают ли места у провинций с одним номером в WOC и TDF (`map/` в репозиториях WOC нет).
- Мировую выработку 1988 года по углю, нефти и газу и данные по странам, кроме США (по атому есть только итог МАГАТЭ; таблица по странам при извлечении из PDF читается с ошибками).
