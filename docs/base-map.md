# Карта базы WOC

Сгенерировано `tools/base_map.py`, руками не править: `python3 -I tools/base_map.py --write`. Это статический разбор текста, а не проверка в игре. Номера строк не хранятся: ищите по ID через `grep -rn`.

В базе (без служебных файлов репозитория): 23468 файлов, 2163.4 МБ, ≈ 648.1M токенов (байты / 3.5, грубо). Целиком читать нельзя: открывайте нужную папку.

## Что где лежит

| Путь | Файлов | Из них пустых | Размер | ≈ токенов | Назначение |
|---|---|---|---|---|---|
| `common/units` | 291 | 2 | 2.8 МБ | 830k | подразделения, техника (equipment), имена дивизий и кораблей |
| `common/ai_equipment` | 22 |  | 806 КБ | 235k | приоритеты техники для ИИ |
| `common/defines` | 3 |  | 488 КБ | 142k | константы игры (defines), в том числе даты старта |
| `common/portraits` | 3 |  | 448 КБ | 131k | наборы портретов |
| `common/country_leader` | 3 |  | 379 КБ | 110k | черты лидеров стран |
| `common/factions` | 24 |  | 374 КБ | 109k | фракции: цели, правила, шаблоны |
| `common/technologies` | 12 |  | 354 КБ | 103k | технологии |
| `common/military_industrial_organization` | 12 |  | 274 КБ | 80k | военно-промышленные организации (MIO) |
| `common/raids` | 8 |  | 186 КБ | 54k | рейды |
| `common/doctrines` | 27 | 1 | 183 КБ | 53k | доктрины |
| `common/peace_conference` | 34 | 1 | 136 КБ | 39k | мирная конференция: веса ИИ и стоимости |
| `common/operations` | 6 | 1 | 102 КБ | 29k | операции разведки |
| `common/unit_leader` | 12 |  | 95 КБ | 27k | черты и навыки командиров |
| `common/ai_templates` | 14 |  | 90 КБ | 26k | шаблоны дивизий ИИ |
| `common/ideas` | 11 |  | 85 КБ | 24k | идеи и национальные духи |
| `common/scripted_triggers` | 7 |  | 57 КБ | 16k | скриптовые триггеры |
| `common/ai_strategy` | 48 | 45 | 42 КБ | 12k | стратегии ИИ |
| `common/special_projects` | 17 | 11 | 40 КБ | 11k | особые проекты |
| `common/countries` | 19 |  | 33 КБ | 9k | цвета, косметика и графическая культура стран |
| `common/autonomous_states` | 20 |  | 26 КБ | 7k | степени автономии |
| `common/collections` | 3 |  | 20 КБ | 5k | динамические коллекции |
| `common` | 2 | 1 | 18 КБ | 5k | файлы прямо в папке: achievements.txt, script_enums.txt |
| `common/abilities` | 6 | 5 | 5 КБ | 1k |  |
| `common/ai_strategy_plans` | 122 | 122 | 0 | 0 | планы ИИ |
| `history/countries` | 368 |  | 660 КБ | 193k | страны: политика, технологии, лидеры, исследования |
| `history/states` | 1048 |  | 418 КБ | 122k | штаты: владелец, ядра, здания, ресурсы |
| `history/units` | 24 |  | 395 КБ | 115k | расстановка войск (OOB) |
| `interface` | 629 | 1 | 12.2 МБ | 3.6M | GUI и спрайты (.gui, .gfx) |
| `localisation/english` | 22 | 1 | 1.2 МБ | 355k | локализация, язык english |
| `localisation` | 1 |  | 241 КБ | 70k | файлы прямо в папке: equipment_l_english.yml |
| `localisation/replace` | 2 |  | 21 КБ | 6k | локализация, язык replace |
| `portraits` | 3 |  | 448 КБ | 131k | определения портретов |
| `map` | 318 |  | 86.2 МБ | 25.8M |  |
| `gfx` | 19221 |  | 816.0 МБ | 244.5M |  |
| `sound` | 1008 |  | 859.4 МБ | 257.5M |  |
| `music` | 69 |  | 379.0 МБ | 113.5M |  |
| `brief_1988_v0_1.txt` | 1 |  | 112 КБ | 32k |  |
| `descriptor.mod` | 1 |  | 1 КБ | 382 | описание мода и replace_path |

Мелкие папки `common/` (до 2 файлов): ai_faction_theaters, bookmarks, buildings, continuous_focus, country_tags, dynamic_modifiers, equipment_graphic_database, idea_tags, ideologies, intelligence_agencies, names, national_focus, occupation_laws, on_actions, resistance_activity, resistance_compliance_modifiers, scientist_traits, scripted_effects, technology_tags, unit_medals, unit_tags.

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
| `common/scripted_localisation` | нет файлов |  |
| `common/technology_sharing` | нет файлов |  |
| `events` | нет файлов | каталога `events` нет в репозитории |
| `history/general` | нет файлов |  |
| `common/ai_strategy_plans` | 122 | все файлы пустые (0 байт) |
| `common/ai_strategy` | 48 | из них пустых 45; указан 2 раза |
| `common/autonomous_states` | 20 |  |
| `common/defines` | 3 |  |
| `common/doctrines` | 27 | из них пустых 1 |
| `common/dynamic_modifiers` | 1 |  |
| `common/ideas` | 11 |  |
| `common/military_industrial_organization/organizations` | 5 |  |
| `common/national_focus` | 2 |  |
| `common/on_actions` | 1 |  |
| `common/peace_conference` | 34 | из них пустых 1 |
| `common/raids` | 8 |  |
| `common/scripted_effects` | 1 |  |
| `common/scripted_triggers` | 7 |  |
| `common/technologies` | 12 |  |
| `gfx/interface/technologies` | 528 |  |
| `history/countries` | 368 |  |
| `history/states` | 1048 |  |
| `history/units` | 24 |  |
| `map/strategicregions` | 279 |  |
| `portraits` | 3 |  |

Нет в репозитории (каталоги верхнего уровня): events.

Файлов-заглушек (0 байт) во всей базе: 192; больше всего: common/ai_strategy_plans 122, common/ai_strategy 45, common/special_projects 11, common/abilities 5, common/units 2, common 1, common/doctrines 1, common/equipment_graphic_database 1.

## Старт и закладки

Даты в `common/defines`: `START_DATE` = 1988.1.1.12; `END_DATE` = 2025.1.1.1; `TENSION_TIME_SCALE_START_DATE` = 1936.1.1.12 (старше старта).

| Файл | name | date | default_country | picture | Стран в списке |
|---|---|---|---|---|---|
| `blitzkrieg.txt` | `BLITZKRIEG_NAME` | 1988.8.14.12 | GER | `GFX_select_date_1939` | 0 |
| `the_gathering_storm.txt` | `GATHERING_STORM_NAME` | 1988.1.1.12 | SOV | `GFX_select_date_1936` | 9 |

## Следы 1936

Счётчики того, что осталось от ванильного старта. Цель после переработки под 1988 — нули там, где это ошибка; пересобирайте карту после правок.

- Строк с датами 1930–1949 в скриптах: 669 (больше всего: common/technologies 338, history/countries 211, common/ai_templates 57, common/factions 16, common/ai_strategy 14, common/raids 9, common/ideas 8, common/scripted_triggers 4).
- Технологии, `start_year`: всего 430: до 1946 — 338; 1947–1987 — 76; с 1988 — 16.
- Техника, записи `year`: всего 351: до 1946 — 260; 1947–1987 — 69; с 1988 — 22.
- OOB в `history/countries`: активных `set_*oob` — 12, закомментированных — 201.
- Закладки с ванильными ключами или картинками 1936/1939: 2 из 2.

## Страны и штаты

- Файлов истории стран: 368; тегов в `common/country_tags`: 367.
- Дубли тегов в `history/countries`: SOM.
- Теги в списке без файла истории: нет; файлы истории без тега в списке: нет.
- Штатов: 1048; тегов-владельцев: 161; крупнейшие: SOV 193, PRC 62, USA 57, FRA 31, ENG 29, RAJ 28, CAN 25, TUR 24.
- Дубли номеров штатов: нет.

## Формат файлов

- Окончания строк: CRLF в 3 из 3219 текстовых файлов, остальные LF. Правя файл, сохраняйте его окончания.
- UTF-8 BOM: у yml 24 из 25 (HOI4 требует его у всех yml), у txt 562 из 2468.
- yml в `localisation/` без заголовка `l_<язык>:` первой строкой: localisation/english/laws_ideas_l_english.yml.

## Локализация

Языки: english, replace. Файлов: 25, ключей: 23365.

| Файл | Ключей | Размер |
|---|---|---|
| `english/focus_l_english.yml` | 2203 | 267 КБ |
| `equipment_l_english.yml` | 4440 | 241 КБ |
| `english/countries_l_english.yml` | 5638 | 210 КБ |
| `english/wtt_events_l_english.yml` | 1103 | 159 КБ |
| `english/ideas_l_english.yml` | 2717 | 137 КБ |
| `english/factions_l_english.yml` | 1071 | 103 КБ |
| `english/wtt_focus_l_english.yml` | 735 | 90 КБ |
| `english/parties_l_english.yml` | 993 | 48 КБ |
| `english/victory_points_l_english.yml` | 1030 | 34 КБ |
| `english/woc_armor_designer_l_english.yml` | 252 | 32 КБ |
| `english/state_names_l_english.yml` | 1245 | 32 КБ |
| `english/bookmarks_l_english.yml` | 66 | 30 КБ |
| `replace/woc_units_guns_l_english.yml` | 388 | 19 КБ |
| `english/tmodern_l_english.yml` | 267 | 18 КБ |
| `english/WOC_countries_l_english.yml` | 301 | 11 КБ |
| `english/woc_tech_tree_l_english.yml` | 199 | 10 КБ |
| `english/research_l_english.yml` | 144 | 9 КБ |
| `english/woc_units_l_english.yml` | 216 | 9 КБ |
| `english/countries_cosmetic_l_english.yml` | 146 | 6 КБ |
| `english/autonomy_l_english.yml` | 77 | 6 КБ |

Ещё файлов: 5.
