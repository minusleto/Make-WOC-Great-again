# Карта базы WOC

Сгенерировано `tools/base_map.py`, руками не править: `python3 -I tools/base_map.py --write`. Это статический разбор текста, а не проверка в игре. Номера строк не хранятся: ищите по ID через `grep -rn`.

В базе (без служебных файлов репозитория): 21091 файлов, 639.7 МБ, ≈ 191.7M токенов (байты / 3.5, грубо). Целиком читать нельзя: открывайте нужную папку.

## Что где лежит

| Путь | Файлов | Из них пустых | Размер | ≈ токенов | Назначение |
|---|---|---|---|---|---|
| `common/units` | 286 | 2 | 2.7 МБ | 815k | подразделения, техника (equipment), имена дивизий и кораблей |
| `common/ai_equipment` | 22 |  | 806 КБ | 235k | приоритеты техники для ИИ |
| `common/defines` | 3 |  | 485 КБ | 142k | константы игры (defines), в том числе даты старта |
| `common/country_leader` | 3 |  | 379 КБ | 110k | черты лидеров стран |
| `common/factions` | 24 |  | 374 КБ | 109k | фракции: цели, правила, шаблоны |
| `common/technologies` | 12 |  | 364 КБ | 106k | технологии |
| `common/military_industrial_organization` | 12 |  | 274 КБ | 80k | военно-промышленные организации (MIO) |
| `common/portraits` | 3 |  | 272 КБ | 79k | наборы портретов |
| `common/raids` | 8 |  | 186 КБ | 54k | рейды |
| `common/doctrines` | 27 | 1 | 183 КБ | 53k | доктрины |
| `common/scripted_effects` | 6 |  | 178 КБ | 52k |  |
| `common/peace_conference` | 34 | 1 | 136 КБ | 39k | мирная конференция: веса ИИ и стоимости |
| `common/operations` | 6 | 1 | 103 КБ | 30k | операции разведки |
| `common/unit_leader` | 12 |  | 95 КБ | 27k | черты и навыки командиров |
| `common/ai_templates` | 14 |  | 90 КБ | 26k | шаблоны дивизий ИИ |
| `common/ideas` | 5 |  | 71 КБ | 20k | идеи и национальные духи |
| `common/scripted_triggers` | 7 |  | 57 КБ | 16k | скриптовые триггеры |
| `common/ai_strategy` | 48 | 45 | 42 КБ | 12k | стратегии ИИ |
| `common/special_projects` | 17 | 11 | 40 КБ | 11k | особые проекты |
| `common/countries` | 19 |  | 33 КБ | 9k | цвета, косметика и графическая культура стран |
| `common/autonomous_states` | 20 |  | 26 КБ | 7k | степени автономии |
| `common/collections` | 3 |  | 20 КБ | 5k | динамические коллекции |
| `common` | 2 | 1 | 17 КБ | 4k | файлы прямо в папке: achievements.txt, script_enums.txt |
| `common/abilities` | 6 | 5 | 5 КБ | 1k |  |
| `common/ai_strategy_plans` | 122 | 122 | 0 | 0 | планы ИИ |
| `history/countries` | 368 |  | 536 КБ | 156k | страны: политика, технологии, лидеры, исследования |
| `history/states` | 1048 |  | 418 КБ | 122k | штаты: владелец, ядра, здания, ресурсы |
| `interface` | 623 | 1 | 12.1 МБ | 3.6M | GUI и спрайты (.gui, .gfx) |
| `localisation/english` | 16 |  | 1.0 МБ | 313k | локализация, язык english |
| `localisation` | 1 |  | 234 КБ | 68k | файлы прямо в папке: equipment_l_english.yml |
| `localisation/russian` | 1 |  | 66 КБ | 19k | локализация, язык russian |
| `portraits` | 3 |  | 272 КБ | 79k | определения портретов |
| `gfx` | 18279 |  | 617.6 МБ | 185.0M |  |
| `events` | 1 |  | 1 КБ | 142 |  |
| `brief_1988_v0_1.txt` | 1 |  | 112 КБ | 32k |  |
| `descriptor.mod` | 1 |  | 1 КБ | 381 | описание мода и replace_path |

Мелкие папки `common/` (до 2 файлов): ai_faction_theaters, bookmarks, buildings, continuous_focus, country_tags, dynamic_modifiers, equipment_graphic_database, ideologies, intelligence_agencies, names, national_focus, occupation_laws, on_actions, resistance_activity, resistance_compliance_modifiers, scientist_traits, scripted_guis, scripted_localisation, technology_tags, unit_medals, unit_tags.

## Что вычищено и чего нет

Папки из `replace_path` в `descriptor.mod` перекрывают ванильные: если в базе в них нет файлов, ванильного содержимого нет совсем, и своё нужно написать.

| Путь | Файлов в базе | Замечание |
|---|---|---|
| `common/ai_strategy_plan` | нет файлов | возможно опечатка: в базе есть `common/ai_strategy_plans` |
| `common/bop` | нет файлов |  |
| `common/characters` | нет файлов |  |
| `common/decisions` | нет файлов |  |
| `common/decisions/categories` | нет файлов | внутри `common/decisions` |
| `common/focus_inlay_windows` | нет файлов |  |
| `common/technology_sharing` | нет файлов |  |
| `history/general` | нет файлов |  |
| `history/units` | нет файлов |  |
| `map/strategicregions` | нет файлов | каталога `map` нет в репозитории |
| `common/ai_strategy_plans` | 122 | все файлы пустые (0 байт) |
| `common/ai_strategy` | 48 | из них пустых 45; указан 2 раза |
| `common/autonomous_states` | 20 |  |
| `common/defines` | 3 |  |
| `common/doctrines` | 27 | из них пустых 1 |
| `common/dynamic_modifiers` | 2 |  |
| `common/ideas` | 5 |  |
| `common/military_industrial_organization/organizations` | 5 |  |
| `common/national_focus` | 2 |  |
| `common/on_actions` | 1 |  |
| `common/peace_conference` | 34 | из них пустых 1 |
| `common/raids` | 8 |  |
| `common/scripted_effects` | 6 |  |
| `common/scripted_localisation` | 1 |  |
| `common/scripted_triggers` | 7 |  |
| `common/technologies` | 12 |  |
| `events` | 1 |  |
| `gfx/interface/technologies` | 41 |  |
| `history/countries` | 368 |  |
| `history/states` | 1048 |  |
| `portraits` | 3 |  |

Нет в репозитории (каталоги верхнего уровня): map, music, sound.

Файлов-заглушек (0 байт) во всей базе: 191; больше всего: common/ai_strategy_plans 122, common/ai_strategy 45, common/special_projects 11, common/abilities 5, common/units 2, common 1, common/doctrines 1, common/equipment_graphic_database 1.

## Старт и закладки

Даты в `common/defines`: `START_DATE` = 1988.1.1.12; `END_DATE` = 2008.1.1.1; `TENSION_TIME_SCALE_START_DATE` = 1936.1.1.12 (старше старта).

| Файл | name | date | default_country | picture | Стран в списке |
|---|---|---|---|---|---|
| `blitzkrieg.txt` | `BLITZKRIEG_NAME` | 1988.8.14.12 | GER | `GFX_select_date_1939` | 0 |
| `the_gathering_storm.txt` | `GATHERING_STORM_NAME` | 1988.1.1.12 | SOV | `GFX_select_date_1936` | 9 |

## Следы 1936

Счётчики того, что осталось от ванильного старта. Цель после переработки под 1988 — нули там, где это ошибка; пересобирайте карту после правок.

- Строк с датами 1930–1949 в скриптах: 799 (больше всего: common/technologies 340, history/countries 337, common/ai_templates 57, common/factions 18, common/ai_strategy 14, common/raids 9, common/ideas 8, common/scripted_triggers 4).
- Технологии, `start_year`: всего 443: до 1946 — 388; 1947–1987 — 27; с 1988 — 28.
- Техника, записи `year`: всего 318: до 1946 — 275; 1947–1987 — 30; с 1988 — 13.
- OOB в `history/countries`: активных `set_*oob` — 0, закомментированных — 201.
- Закладки с ванильными ключами или картинками 1936/1939: 2 из 2.

## Страны и штаты

- Файлов истории стран: 368; тегов в `common/country_tags`: 367.
- Дубли тегов в `history/countries`: SOM.
- Теги в списке без файла истории: нет; файлы истории без тега в списке: нет.
- Штатов: 1048; тегов-владельцев: 161; крупнейшие: SOV 193, PRC 62, USA 57, FRA 31, ENG 29, RAJ 28, CAN 25, TUR 24.
- Дубли номеров штатов: нет.

## Формат файлов

- Окончания строк: CRLF в 3 из 2814 текстовых файлов, остальные LF. Правя файл, сохраняйте его окончания.
- UTF-8 BOM: у yml 18 из 18 (HOI4 требует его у всех yml), у txt 537 из 2149.
- yml в `localisation/` без заголовка `l_<язык>:` первой строкой: нет.

## Локализация

Языки: english, russian. Файлов: 18, ключей: 19837.

| Файл | Ключей | Размер |
|---|---|---|
| `english/focus_l_english.yml` | 2203 | 267 КБ |
| `equipment_l_english.yml` | 4275 | 234 КБ |
| `english/countries_l_english.yml` | 5642 | 211 КБ |
| `english/wtt_events_l_english.yml` | 1103 | 159 КБ |
| `english/factions_l_english.yml` | 1070 | 103 КБ |
| `english/wtt_focus_l_english.yml` | 735 | 90 КБ |
| `russian/woc_economy_l_russian.yml` | 258 | 66 КБ |
| `english/parties_l_english.yml` | 993 | 48 КБ |
| `english/woc_economy_l_english.yml` | 258 | 47 КБ |
| `english/victory_points_l_english.yml` | 1027 | 34 КБ |
| `english/state_names_l_english.yml` | 1245 | 32 КБ |
| `english/bookmarks_l_english.yml` | 66 | 30 КБ |
| `english/tmodern_l_english.yml` | 267 | 18 КБ |
| `english/WOC_countries_l_english.yml` | 301 | 11 КБ |
| `english/research_l_english.yml` | 146 | 9 КБ |
| `english/countries_cosmetic_l_english.yml` | 146 | 6 КБ |
| `english/autonomy_l_english.yml` | 77 | 6 КБ |
| `english/tmodern_events_l_english.yml` | 25 | 5 КБ |
