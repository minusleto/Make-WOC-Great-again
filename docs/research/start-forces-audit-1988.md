# Аудит уже созданного OOB: 1 января 1988 года

> Тип: исследование · статус: активный · срез: по коду df67268a · ведёт: исследователь · главный по теме: этот документ · проверено 1.01.2027: место и ссылки (факты не перепроверялись)

**Репозиторий:** `minusleto/Make-WOC-Great-again`  
**Ветка:** `combat/1988`  
**Проверенный HEAD:** `df67268ad5ac8c45c84cd2ec5ecd6f8c92d99b74` (30.12.2026)  
**Тип работы:** статический аудит; игровые файлы не менялись.

## 1. Результат в цифрах

Подсчёт записей в обычных OOB-файлах:

| Страна | Тег | Записей |
|---|---:|---:|
| СССР | SOV | 211 |
| США | USA | 22 |
| ФРГ | GER | 12 |
| ГДР | PRE | 6 |
| Британия | ENG | 6 |
| Франция | FRA | 14 |
| **Всего** | 12 стран | **271** |

Важно: блок `division = { ... }` — формат HOI4 для одной игровой дивизии. Он может представлять историческую бригаду, полк или дивизию. Поэтому 585 — число игровых записей WOC, а не утверждение о наличии 585 исторических дивизий.

## 2. Подключение OOB в истории стран

**WOC — подтверждено статическим чтением 12 файлов `history/countries`:**

| Тег | Обычная ссылка | NSB-ссылка | Проверка |
|---|---|---|---|
| SOV | `SOV_1988` | `SOV_1988_nsb` | обе записи найдены |
| USA | `USA_1988` | `USA_1988_nsb` | обе записи найдены |
| GER | `GER_1988` | `GER_1988_nsb` | обе записи найдены |
| PRE | `PRE_1988` | `PRE_1988_nsb` | обе записи найдены |
| ENG | `ENG_1988` | `ENG_1988_nsb` | обе записи найдены |
| FRA | `FRA_1988` | `FRA_1988_nsb` | обе записи найдены |
| POL | `POL_1988` | `POL_1988_nsb` | обе записи найдены |
| CZE | `CZE_1988` | `CZE_1988_nsb` | обе записи найдены |
| PRC | `PRC_1988` | `PRC_1988_nsb` | обе записи найдены |
| IRQ | `IRQ_1988` | `IRQ_1988_nsb` | обе записи найдены |
| PER | `PER_1988` | `PER_1988_nsb` | обе записи найдены |
| YUG | `YUG_1988` | `YUG_1988_nsb` | обе записи найдены |

Все 24 целевых файла существуют в `history/units/`. В каждом из 12 файлов истории страны обычный `oob` задаёт базовый вариант, а `set_oob` для NSB находится в условии `has_dlc = "No Step Back"`. Это доказывает наличие связей в тексте WOC, но не доказывает загрузку обоих вариантов игрой.

## 3. Сравнение обычного и NSB-варианта

Сверены 12 пар файлов по записям дивизий и шаблонам.

- Во всех 12 парах совпадают количество записей, имена соединений, `location`, `division_template`, `start_experience_factor` и `start_equipment_factor`.
- Блоки шаблонов `division_template` в обычной и NSB-версии совпадают по количеству и структуре.
- Отличие сосредоточено в записях техники конструктора: обычный вариант использует `mbt_equipment_N`, NSB — `mbt_chassis_N` с `version_name` конкретного образца.
- В обоих вариантах присутствуют стартовые склады и линии производства; их количество записей совпадает внутри каждой пары.

**Вывод:** генератор поддерживает две версии одного OOB, а не две разные расстановки войск. Фактическое поведение при загрузке без NSB и с NSB не проверено в игре.

## 4. Генератор и происхождение локаций

**WOC:** исходные данные шаблонов и соединений находятся в `tools/oob1988/armies.py` и `tools/oob1988/armies_extra.py`; запись обычной и NSB-версий выполняет `tools/oob1988/generate.py`. Сгенерированные файлы вручную менять нельзя.

Механизм выбора локаций в `armies.py`:

1. Скрипт читает локализацию victory points и историю штатов.
2. Собирает доступные для владельца провинции с victory points, исключая занятые провинции.
3. Сопоставляет введённые в списке армии названия городов с названиями victory points.
4. Расставляет последовательные записи по найденным провинциям циклически.

Это **не** индивидуальная историческая привязка каждой части. Если название города не распознано, скрипт печатает `not found`; если не найдено ни одной провинции для данного запроса, он использует все доступные VP-провинции владельца (`fallback: all cities of <TAG>`). Даже успешное совпадение подтверждает лишь выбранную игровую провинцию, а не документальную дислокацию части на 1.01.1988.

По 585 записям найдено **215 уникальных Province ID**. В `victory_points_l_english.yml` есть локализованное название для **192** из них; для 23 ID название не найдено. State ID ниже указан только там, где удалось прямо связать Province ID с блоком `provinces = { ... }` в найденном файле `history/states`. Остальные не угадывались.

### Проверенные примеры Province → State

| Province ID | Название из локализации | State ID | Файл штата |
|---:|---|---:|---|
| 11202 | Pskov | 209 | `209-Smolensk.txt` |
| 306 | Smolensk | 242 | `242-Smolensk.txt` |
| 418 | Kharkov | 221 | `221-Kharkov.txt` |
| 476 | Vinnytsia | 198 | `198-Vinnytsia.txt` |
| 525 | Kiev | 202 | `202-Western Kiev.txt` |
| 957 | Vladivostok | 408 | `408-Vladivostok.txt` |
| 1150 | Dalian | 745 | `745-Dalian.txt` |
| 2089 | Basrah | 1011 | `1011-Al Basrah.txt` |
| 3134 | Murmansk | 213 | `213-Murmansk.txt` |
| 3151 | Leningrad | 195 | `195-Leningrad Area.txt` |
| 3152 | Tallinn | 812 | `812-Tallinn.txt` |
| 3578 | Saratov | 239 | `239-Saratov.txt` |
| 3580 | Kursk | 220 | `220-Kursk Area.txt` |
| 6262 | Tula | 223 | `223-tula.txt` |
| 6296 | Kaunas | 11 | `11-Kaunas.txt` |
| 6377 | Hannover | 59 | `59-Ost - Hannover.txt` |
| 6380 | Moscow | 219 | `219-Moscow Area.txt` |
| 6464 | Katowice | 762 | `762-Katowice.txt` |
| 6593 | Zhytomyr | 201 | `201-Zhytomyr.txt` |
| 7101 | Changde | 750 | `750-Changde.txt` |
| 7137 | Nanning | 594 | `594-Nanning.txt` |
| 7294 | Liangshan | 751 | `751-Liangshan.txt` |
| 7418 | Xi'an | 744 | `744-Xian.txt` |
| 7661 | Baku | 229 | `229-baku.txt` |
| 7965 | Dali | 747 | `747-Dali Bai.txt` |
| 8001 | Najaf | 1011 | `1011-Al Basrah.txt` |
| 9340 | Riga | 808 | `808-Riga.txt` |
| 9417 | Rostov | 218 | `218-Rostov Area.txt` |
| 9508 | Łódź | 87 | `87-Lodz.txt` |
| 9627 | Ljubljana | 853 | `853-Ljubljana.txt` |
| 9843 | Beijing | 608 | `608-Beijing.txt` |
| 10000 | Qingdao | 743 | `743-Qingdao.txt` |
| 10068 | Tianjin | 608 | `608-Beijing.txt` |
| 10106 | Mosul | 676 | `676-Mosul.txt` |
| 11248 | Ryazan | 254 | `254-Ryazan.txt` |
| 11370 | Minsk | 206 | `206-Minsk.txt` |
| 11399 | Lublin | 92 | `92-Lublin.txt` |
| 11516 | Nancy | 947 | `947-Nancy.txt` |
| 11670 | Odessa | 192 | `192-Odessa.txt` |
| 12019 | Huangshan | 749 | `749-Huangshan.txt` |
| 12189 | Khabarovsk | 409 | `409-Khabarovsk.txt` |
| 13395 | Berlin | 1046 | `1046-West Berlin.txt` |

Для Province ID без локализованного названия город показан как «не найдено». Среди них есть ID, для которых state-файл удалось определить отдельно (например, 538 → state 60, 6298 → state 59). Таблицы ниже показывают каждую запись OOB, но не превращают неизвестное название/местоположение в догадку.

## 5. AI-шаблоны

**Ванильная документация:** `common/ai_templates/_documentation.md` описывает AI templates как целевые шаблоны для ролей. Они задают, к какому составу ИИ стремится при обновлении дивизии; это не автоматическая копия каждого стартового OOB.

**WOC — текущая структура каталога:** 14 файлов, включая `generic.txt` и страновые шаблоны для SOV, USA, GER, ENG и PRC. Специальных файлов `templates_PRE/FRA/POL/CZE/IRQ/PER/YUG.txt` нет; эти страны не имеют отдельного странового файла в каталоге.

Сверка выявила следующие зоны несовпадения:

| Элемент стартового OOB | Что видно в AI-шаблонах | Вывод |
|---|---|---|
| `armored_infantry` (БМП-батальон WOC) | Не найден в просмотренных generic и страновых шаблонах | AI не имеет явного целевого состава с этим батальоном |
| `mot_anti_air_brigade` | Встречается только в отдельных национальных шаблонах | Нет общего охвата для всех стран с этим батальоном |
| `anti_air_brigade` | В целевых шаблонах чаще используется `anti_air` (рота), а не линейная бригада WOC | Различие линейной ПВО и роты поддержки не отражено единообразно |
| `mot_anti_tank_brigade` / `anti_tank_brigade` | Есть в некоторых национальных шаблонах, отсутствует в ряде других | Национальное покрытие неполное |
| `paratrooper`, `mountaineers` | Есть в generic и ряде страновых файлов | Базовая поддержка этих ролей присутствует; составы WOC всё равно надо сверять по ролям |
| `artillery_brigade`, `mot_artillery_brigade` | Встречаются в generic и национальных шаблонах | Покрытие лучше, но не доказывает, что AI выберет исторические шаблоны WOC |

Особенно заметно, что `templates_PRC.txt` содержит только роль `militias`, тогда как китайский OOB включает танковые, пехотные, гарнизонные и воздушно-десантные записи. Наличие generic role не подтверждает, что PRC будет корректно формировать все эти шаблоны.

## 6. Ограничения и следующий шаг

**Подтверждено (WOC):** 585 записей, 12 пар файлов, ссылки из историй стран, равенство состава обычных/NSB вариантов, формат генератора, province IDs в OOB и перечисленные прямые соответствия province/state.

**Не подтверждено:** историческая дислокация каждого соединения; state ID для многих Province ID; загрузка OOB и NSB, корректность фактического расположения на карте, доступность всех equipment variants, снабжение и поведение AI. Не запускались игра и генератор (последний записывает файлы мода).

**Что нужно закрыть отдельно:** полный machine-readable crosswalk для оставшихся Province ID и историческая проверка каждой локации по национальным источникам. Для игровой части нужен запуск целевой сборки HOI4 1.19.2 с/без No Step Back и просмотр `error.log`.

---

## Приложение. Все записи OOB по странам

### SOV — 211 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Guards Tank Division | `Tank Division` | Magdeburg | не найдено | 3522 |
| 2nd Guards Tank Division | `Tank Division` | Dresden | не найдено | 514 |
| 3rd Guards Tank Division | `Tank Division` | Leipzig | не найдено | 3535 |
| 4th Guards Tank Division | `Tank Division` | Erfurt | 60 | 3561 |
| 5th Guards Tank Division | `Tank Division` | Weimar | 60 | 425 |
| 6th Guards Tank Division | `Tank Division` | не найдено | 60 | 538 |
| 7th Guards Tank Division | `Tank Division` | не найдено | не найдено | 3258 |
| 8th Guards Tank Division | `Tank Division` | Stralsund | не найдено | 9388 |
| 9th Guards Tank Division | `Tank Division` | не найдено | не найдено | 9471 |
| 10th Guards Tank Division | `Tank Division` | Rostock | не найдено | 321 |
| 1st Guards Motor Rifle Division | `Motor Rifle Division` | Magdeburg | не найдено | 3522 |
| 2nd Guards Motor Rifle Division | `Motor Rifle Division` | Dresden | не найдено | 514 |
| 3rd Guards Motor Rifle Division | `Motor Rifle Division` | Leipzig | не найдено | 3535 |
| 4th Guards Motor Rifle Division | `Motor Rifle Division` | Erfurt | 60 | 3561 |
| 5th Guards Motor Rifle Division | `Motor Rifle Division` | Weimar | 60 | 425 |
| 6th Guards Motor Rifle Division | `Motor Rifle Division` | не найдено | 60 | 538 |
| 7th Guards Motor Rifle Division | `Motor Rifle Division` | не найдено | не найдено | 3258 |
| 8th Guards Motor Rifle Division | `Motor Rifle Division` | Stralsund | не найдено | 9388 |
| 9th Guards Motor Rifle Division | `Motor Rifle Division` | не найдено | не найдено | 9471 |
| 1st Tank Division | `Tank Division` | Warsaw | не найдено | 3544 |
| 1st Motor Rifle Division | `Motor Rifle Division` | Łódź | 87 | 9508 |
| 2nd Tank Division | `Tank Division` | Olomouc | не найдено | 6562 |
| 3rd Tank Division | `Tank Division` | Liberec | не найдено | 11401 |
| 2nd Motor Rifle Division | `Motor Rifle Division` | Olomouc | не найдено | 6562 |
| 3rd Motor Rifle Division | `Motor Rifle Division` | Liberec | не найдено | 11401 |
| 4th Motor Rifle Division | `Motor Rifle Division` | Aussig | не найдено | 11432 |
| 4th Tank Division | `Tank Division` | Budapest | не найдено | 9660 |
| 5th Tank Division | `Tank Division` | Debrecen | не найдено | 11659 |
| 5th Motor Rifle Division | `Motor Rifle Division` | Budapest | не найдено | 9660 |
| 6th Motor Rifle Division | `Motor Rifle Division` | Debrecen | не найдено | 11659 |
| 6th Tank Division | `Tank Division` | Minsk | 206 | 11370 |
| 7th Tank Division | `Tank Division` | Brest | не найдено | 3392 |
| 8th Tank Division | `Tank Division` | Gomel | не найдено | 9288 |
| 9th Tank Division | `Tank Division` | Mogilev | 206 | 9289 |
| 10th Tank Division | `Tank Division` | Vitebsk | не найдено | 11241 |
| 11th Tank Division | `Tank Division` | Kiev | 202 | 525 |
| 12th Tank Division | `Tank Division` | Lviv | не найдено | 11479 |
| 13th Tank Division | `Tank Division` | Lutsk | не найдено | 572 |
| 14th Tank Division | `Tank Division` | Zhytomyr | 201 | 6593 |
| 15th Tank Division | `Tank Division` | Vinnytsia | 198 | 476 |
| 16th Tank Division | `Tank Division` | Ternopil | не найдено | 3483 |
| 17th Tank Division | `Tank Division` | Kharkov | 221 | 418 |
| 18th Tank Division | `Tank Division` | Dnipropetrovsk | не найдено | 11437 |
| 19th Tank Division | `Tank Division` | Odessa | 192 | 11670 |
| 20th Tank Division | `Tank Division` | Minsk | 206 | 11370 |
| 21st Tank Division | `Tank Division` | Brest | не найдено | 3392 |
| 22nd Tank Division | `Tank Division` | Gomel | не найдено | 9288 |
| 23rd Tank Division | `Tank Division` | Leningrad | 195 | 3151 |
| 24th Tank Division | `Tank Division` | Riga | 808 | 9340 |
| 25th Tank Division | `Tank Division` | Tallinn | 812 | 3152 |
| 26th Tank Division | `Tank Division` | Moscow | 219 | 6380 |
| 27th Tank Division | `Tank Division` | Smolensk | 242 | 306 |
| 28th Tank Division | `Tank Division` | Kalinin | не найдено | 6245 |
| 29th Tank Division | `Tank Division` | Tula | 223 | 6262 |
| 30th Tank Division | `Tank Division` | Ryazan | 254 | 11248 |
| 31st Tank Division | `Tank Division` | Gorki | не найдено | 11375 |
| 32nd Tank Division | `Tank Division` | Kazan | 249 | 6338 |
| 33rd Tank Division | `Tank Division` | Sverdlovsk | не найдено | 1821 |
| 34th Tank Division | `Tank Division` | Chelyabinsk | не найдено | 9292 |
| 35th Tank Division | `Tank Division` | Ufa | не найдено | 1278 |
| 36th Tank Division | `Tank Division` | Irkutsk | не найдено | 4797 |
| 37th Tank Division | `Tank Division` | Khabarovsk | 409 | 12189 |
| 38th Tank Division | `Tank Division` | Vladivostok | 408 | 957 |
| 39th Tank Division | `Tank Division` | Irkutsk | не найдено | 4797 |
| 40th Tank Division | `Tank Division` | Khabarovsk | 409 | 12189 |
| 41st Tank Division | `Tank Division` | Vladivostok | 408 | 957 |
| 42nd Tank Division | `Tank Division` | Irkutsk | не найдено | 4797 |
| 7th Motor Rifle Division | `Motor Rifle Division` | Minsk | 206 | 11370 |
| 8th Motor Rifle Division | `Motor Rifle Division` | Brest | не найдено | 3392 |
| 9th Motor Rifle Division | `Motor Rifle Division` | Gomel | не найдено | 9288 |
| 10th Motor Rifle Division | `Motor Rifle Division` | Mogilev | 206 | 9289 |
| 11th Motor Rifle Division | `Motor Rifle Division` | Vitebsk | не найдено | 11241 |
| 12th Motor Rifle Division | `Motor Rifle Division` | Kiev | 202 | 525 |
| 13th Motor Rifle Division | `Motor Rifle Division` | Lviv | не найдено | 11479 |
| 14th Motor Rifle Division | `Motor Rifle Division` | Lutsk | не найдено | 572 |
| 15th Motor Rifle Division | `Motor Rifle Division` | Zhytomyr | 201 | 6593 |
| 16th Motor Rifle Division | `Motor Rifle Division` | Vinnytsia | 198 | 476 |
| 17th Motor Rifle Division | `Motor Rifle Division` | Ternopil | не найдено | 3483 |
| 18th Motor Rifle Division | `Motor Rifle Division` | Kharkov | 221 | 418 |
| 19th Motor Rifle Division | `Motor Rifle Division` | Dnipropetrovsk | не найдено | 11437 |
| 20th Motor Rifle Division | `Motor Rifle Division` | Odessa | 192 | 11670 |
| 21st Motor Rifle Division | `Motor Rifle Division` | Minsk | 206 | 11370 |
| 22nd Motor Rifle Division | `Motor Rifle Division` | Brest | не найдено | 3392 |
| 23rd Motor Rifle Division | `Motor Rifle Division` | Gomel | не найдено | 9288 |
| 24th Motor Rifle Division | `Motor Rifle Division` | Mogilev | 206 | 9289 |
| 25th Motor Rifle Division | `Motor Rifle Division` | Vitebsk | не найдено | 11241 |
| 26th Motor Rifle Division | `Motor Rifle Division` | Kiev | 202 | 525 |
| 27th Motor Rifle Division | `Motor Rifle Division` | Minsk | 206 | 11370 |
| 28th Motor Rifle Division | `Motor Rifle Division` | Brest | не найдено | 3392 |
| 29th Motor Rifle Division | `Motor Rifle Division` | Gomel | не найдено | 9288 |
| 30th Motor Rifle Division | `Motor Rifle Division` | Mogilev | 206 | 9289 |
| 31st Motor Rifle Division | `Motor Rifle Division` | Vitebsk | не найдено | 11241 |
| 32nd Motor Rifle Division | `Motor Rifle Division` | Kiev | 202 | 525 |
| 33rd Motor Rifle Division | `Motor Rifle Division` | Lviv | не найдено | 11479 |
| 34th Motor Rifle Division | `Motor Rifle Division` | Lutsk | не найдено | 572 |
| 35th Motor Rifle Division | `Motor Rifle Division` | Zhytomyr | 201 | 6593 |
| 36th Motor Rifle Division | `Motor Rifle Division` | Vinnytsia | 198 | 476 |
| 37th Motor Rifle Division | `Motor Rifle Division` | Ternopil | не найдено | 3483 |
| 38th Motor Rifle Division | `Motor Rifle Division` | Kharkov | 221 | 418 |
| 39th Motor Rifle Division | `Motor Rifle Division` | Dnipropetrovsk | не найдено | 11437 |
| 40th Motor Rifle Division | `Motor Rifle Division` | Odessa | 192 | 11670 |
| 41st Motor Rifle Division | `Motor Rifle Division` | Minsk | 206 | 11370 |
| 42nd Motor Rifle Division | `Motor Rifle Division` | Brest | не найдено | 3392 |
| 43rd Motor Rifle Division | `Motor Rifle Division` | Gomel | не найдено | 9288 |
| 44th Motor Rifle Division | `Motor Rifle Division` | Mogilev | 206 | 9289 |
| 45th Motor Rifle Division | `Motor Rifle Division` | Vitebsk | не найдено | 11241 |
| 46th Motor Rifle Division | `Motor Rifle Division` | Kiev | 202 | 525 |
| 47th Motor Rifle Division | `Motor Rifle Division` | Leningrad | 195 | 3151 |
| 48th Motor Rifle Division | `Motor Rifle Division` | Riga | 808 | 9340 |
| 49th Motor Rifle Division | `Motor Rifle Division` | Tallinn | 812 | 3152 |
| 50th Motor Rifle Division | `Motor Rifle Division` | Wilno | не найдено | 3320 |
| 51st Motor Rifle Division | `Motor Rifle Division` | Kaunas | 11 | 6296 |
| 52nd Motor Rifle Division | `Motor Rifle Division` | Pskov | 209 | 11202 |
| 53rd Motor Rifle Division | `Motor Rifle Division` | Novgorod | не найдено | 117 |
| 54th Motor Rifle Division | `Motor Rifle Division` | Leningrad | 195 | 3151 |
| 55th Motor Rifle Division | `Motor Rifle Division` | Riga | 808 | 9340 |
| 56th Motor Rifle Division | `Motor Rifle Division` | Tallinn | 812 | 3152 |
| 57th Motor Rifle Division | `Motor Rifle Division` | Wilno | не найдено | 3320 |
| 58th Motor Rifle Division | `Motor Rifle Division` | Kaunas | 11 | 6296 |
| 59th Motor Rifle Division | `Motor Rifle Division` | Moscow | 219 | 6380 |
| 60th Motor Rifle Division | `Motor Rifle Division` | Smolensk | 242 | 306 |
| 61st Motor Rifle Division | `Motor Rifle Division` | Kalinin | не найдено | 6245 |
| 62nd Motor Rifle Division | `Motor Rifle Division` | Tula | 223 | 6262 |
| 63rd Motor Rifle Division | `Motor Rifle Division` | Ryazan | 254 | 11248 |
| 64th Motor Rifle Division | `Motor Rifle Division` | Gorki | не найдено | 11375 |
| 65th Motor Rifle Division | `Motor Rifle Division` | Kazan | 249 | 6338 |
| 66th Motor Rifle Division | `Motor Rifle Division` | Kursk | 220 | 3580 |
| 67th Motor Rifle Division | `Motor Rifle Division` | Voronezh | не найдено | 413 |
| 68th Motor Rifle Division | `Motor Rifle Division` | Saratov | 239 | 3578 |
| 69th Motor Rifle Division | `Motor Rifle Division` | Moscow | 219 | 6380 |
| 70th Motor Rifle Division | `Motor Rifle Division` | Smolensk | 242 | 306 |
| 71st Motor Rifle Division | `Motor Rifle Division` | Kalinin | не найдено | 6245 |
| 72nd Motor Rifle Division | `Motor Rifle Division` | Tula | 223 | 6262 |
| 73rd Motor Rifle Division | `Motor Rifle Division` | Ryazan | 254 | 11248 |
| 74th Motor Rifle Division | `Motor Rifle Division` | Gorki | не найдено | 11375 |
| 75th Motor Rifle Division | `Motor Rifle Division` | Kazan | 249 | 6338 |
| 76th Motor Rifle Division | `Motor Rifle Division` | Kursk | 220 | 3580 |
| 77th Motor Rifle Division | `Motor Rifle Division` | Voronezh | не найдено | 413 |
| 78th Motor Rifle Division | `Motor Rifle Division` | Saratov | 239 | 3578 |
| 79th Motor Rifle Division | `Motor Rifle Division` | Tbilisi | не найдено | 1599 |
| 80th Motor Rifle Division | `Motor Rifle Division` | Yerevan | не найдено | 12320 |
| 81st Motor Rifle Division | `Motor Rifle Division` | Baku | 229 | 7661 |
| 82nd Motor Rifle Division | `Motor Rifle Division` | Grozny | не найдено | 3672 |
| 83rd Motor Rifle Division | `Motor Rifle Division` | Krasnodar | не найдено | 3734 |
| 84th Motor Rifle Division | `Motor Rifle Division` | Rostov | 218 | 9417 |
| 85th Motor Rifle Division | `Motor Rifle Division` | Stavropol | не найдено | 11696 |
| 86th Motor Rifle Division | `Motor Rifle Division` | Chisinău | не найдено | 3707 |
| 87th Motor Rifle Division | `Motor Rifle Division` | Tbilisi | не найдено | 1599 |
| 88th Motor Rifle Division | `Motor Rifle Division` | Yerevan | не найдено | 12320 |
| 89th Motor Rifle Division | `Motor Rifle Division` | Baku | 229 | 7661 |
| 90th Motor Rifle Division | `Motor Rifle Division` | Grozny | не найдено | 3672 |
| 91st Motor Rifle Division | `Motor Rifle Division` | Krasnodar | не найдено | 3734 |
| 92nd Motor Rifle Division | `Motor Rifle Division` | Rostov | 218 | 9417 |
| 93rd Motor Rifle Division | `Motor Rifle Division` | Stavropol | не найдено | 11696 |
| 94th Motor Rifle Division | `Motor Rifle Division` | Chisinău | не найдено | 3707 |
| 95th Motor Rifle Division | `Motor Rifle Division` | Tbilisi | не найдено | 1599 |
| 96th Motor Rifle Division | `Motor Rifle Division` | Yerevan | не найдено | 12320 |
| 97th Motor Rifle Division | `Motor Rifle Division` | Baku | 229 | 7661 |
| 98th Motor Rifle Division | `Motor Rifle Division` | Grozny | не найдено | 3672 |
| 99th Motor Rifle Division | `Motor Rifle Division` | Tashkent | не найдено | 1459 |
| 100th Motor Rifle Division | `Motor Rifle Division` | Alma-Ata | не найдено | 1591 |
| 101st Motor Rifle Division | `Motor Rifle Division` | Tashkent | не найдено | 1459 |
| 102nd Motor Rifle Division | `Motor Rifle Division` | Alma-Ata | не найдено | 1591 |
| 103rd Motor Rifle Division | `Motor Rifle Division` | Tashkent | не найдено | 1459 |
| 104th Motor Rifle Division | `Motor Rifle Division` | Alma-Ata | не найдено | 1591 |
| 105th Motor Rifle Division | `Motor Rifle Division` | Tashkent | не найдено | 1459 |
| 106th Motor Rifle Division | `Motor Rifle Division` | Alma-Ata | не найдено | 1591 |
| 107th Motor Rifle Division | `Motor Rifle Division` | Tashkent | не найдено | 1459 |
| 108th Motor Rifle Division | `Motor Rifle Division` | Alma-Ata | не найдено | 1591 |
| 109th Motor Rifle Division | `Motor Rifle Division` | Sverdlovsk | не найдено | 1821 |
| 110th Motor Rifle Division | `Motor Rifle Division` | Chelyabinsk | не найдено | 9292 |
| 111th Motor Rifle Division | `Motor Rifle Division` | Ufa | не найдено | 1278 |
| 112th Motor Rifle Division | `Motor Rifle Division` | Novosibirsk | не найдено | 7274 |
| 113th Motor Rifle Division | `Motor Rifle Division` | Omsk | не найдено | 10696 |
| 114th Motor Rifle Division | `Motor Rifle Division` | Krasnoyarsk | не найдено | 4724 |
| 115th Motor Rifle Division | `Motor Rifle Division` | Sverdlovsk | не найдено | 1821 |
| 116th Motor Rifle Division | `Motor Rifle Division` | Chelyabinsk | не найдено | 9292 |
| 117th Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 118th Motor Rifle Division | `Motor Rifle Division` | Khabarovsk | 409 | 12189 |
| 119th Motor Rifle Division | `Motor Rifle Division` | Vladivostok | 408 | 957 |
| 120th Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 121st Motor Rifle Division | `Motor Rifle Division` | Khabarovsk | 409 | 12189 |
| 122nd Motor Rifle Division | `Motor Rifle Division` | Vladivostok | 408 | 957 |
| 123rd Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 124th Motor Rifle Division | `Motor Rifle Division` | Khabarovsk | 409 | 12189 |
| 125th Motor Rifle Division | `Motor Rifle Division` | Vladivostok | 408 | 957 |
| 126th Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 127th Motor Rifle Division | `Motor Rifle Division` | Khabarovsk | 409 | 12189 |
| 128th Motor Rifle Division | `Motor Rifle Division` | Vladivostok | 408 | 957 |
| 129th Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 130th Motor Rifle Division | `Motor Rifle Division` | Khabarovsk | 409 | 12189 |
| 131st Motor Rifle Division | `Motor Rifle Division` | Vladivostok | 408 | 957 |
| 132nd Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 133rd Motor Rifle Division | `Motor Rifle Division` | Khabarovsk | 409 | 12189 |
| 134th Motor Rifle Division | `Motor Rifle Division` | Vladivostok | 408 | 957 |
| 135th Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 136th Motor Rifle Division | `Motor Rifle Division` | Khabarovsk | 409 | 12189 |
| 137th Motor Rifle Division | `Motor Rifle Division` | Vladivostok | 408 | 957 |
| 138th Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 139th Motor Rifle Division | `Motor Rifle Division` | Khabarovsk | 409 | 12189 |
| 140th Motor Rifle Division | `Motor Rifle Division` | Vladivostok | 408 | 957 |
| 141st Motor Rifle Division | `Motor Rifle Division` | Irkutsk | не найдено | 4797 |
| 1st Guards Airborne Division | `Airborne Division` | Pskov | 209 | 11202 |
| 2nd Guards Airborne Division | `Airborne Division` | Tula | 223 | 6262 |
| 3rd Guards Airborne Division | `Airborne Division` | Kaunas | 11 | 6296 |
| 4th Guards Airborne Division | `Airborne Division` | Vitebsk | не найдено | 11241 |
| 5th Guards Airborne Division | `Airborne Division` | Ryazan | 254 | 11248 |
| 6th Guards Airborne Division | `Airborne Division` | Chisinău | не найдено | 3707 |
| 7th Guards Airborne Division | `Airborne Division` | Baku | 229 | 7661 |
| 1st Defence Division | `Defence Division` | Murmansk | 213 | 3134 |
| 2nd Defence Division | `Defence Division` | Vladivostok | 408 | 957 |

### USA — 22 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Armored Division | `Armored Division` | Frankfurt | не найдено | 6488 |
| 3rd Armored Division | `Armored Division` | не найдено | не найдено | 9557 |
| 3rd Infantry Division | `Mechanized Division` | не найдено | не найдено | 6444 |
| 8th Infantry Division | `Mechanized Division` | не найдено | не найдено | 11560 |
| 2nd Armored Division | `Armored Division` | не найдено | не найдено | 788 |
| 1st Cavalry Division | `Armored Division` | не найдено | не найдено | 1690 |
| 1st Infantry Division | `Mechanized Division` | не найдено | не найдено | 1843 |
| 4th Infantry Division | `Mechanized Division` | не найдено | не найдено | 3960 |
| 5th Infantry Division | `Mechanized Division` | Wichita | не найдено | 4740 |
| 24th Infantry Division | `Mechanized Division` | не найдено | не найдено | 6710 |
| 2nd Infantry Division | `Motorized Infantry Division` | не найдено | не найдено | 4865 |
| 9th Infantry Division | `Motorized Infantry Division` | не найдено | не найдено | 6845 |
| 6th Light Infantry Division | `Light Infantry Division` | не найдено | не найдено | 6890 |
| 7th Light Infantry Division | `Light Infantry Division` | не найдено | не найдено | 7480 |
| 10th Mountain Division | `Light Infantry Division` | не найдено | не найдено | 9450 |
| 25th Light Infantry Division | `Light Infantry Division` | Providence | не найдено | 9832 |
| 101st Airborne Division | `Air Assault Division` | не найдено | не найдено | 9450 |
| 82nd Airborne Division | `US Airborne Division` | не найдено | не найдено | 10337 |
| 1st Marine Division | `Marine Division` | не найдено | не найдено | 12021 |
| 2nd Marine Division | `Marine Division` | не найдено | не найдено | 12489 |
| 3rd Marine Division | `Marine Division` | не найдено | не найдено | 13047 |
| Berlin Brigade | `Allied Berlin Brigade` | Berlin | 1046 | 13395 |

### GER — 12 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1. Panzerdivision | `Panzer Division` | Hannover | 59 | 6377 |
| 3. Panzerdivision | `Panzer Division` | Münster | не найдено | 11388 |
| 5. Panzerdivision | `Panzer Division` | Koblenz | не найдено | 3423 |
| 12. Panzerdivision | `Panzer Division` | Regensburg | не найдено | 9515 |
| 10. Panzerdivision | `Panzer Division` | Ulm | не найдено | 11499 |
| 7. Panzerdivision | `Panzer Division` | Hamm | не найдено | 9509 |
| 2. Panzergrenadierdivision | `Panzergrenadier Division` | не найдено | 59 | 6298 |
| 4. Panzergrenadierdivision | `Panzergrenadier Division` | Augsburg | не найдено | 708 |
| 6. Panzergrenadierdivision | `Panzergrenadier Division` | Kiel | не найдено | 6389 |
| 11. Panzergrenadierdivision | `Panzergrenadier Division` | Kassel | не найдено | 564 |
| 1. Gebirgsdivision | `Mountain Division` | Munich | не найдено | 692 |
| 1. Luftlandedivision | `Parachute Division` | Stuttgart | не найдено | 9517 |

### PRE — 6 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Panzerdivision | `Tank Division` | не найдено | не найдено | 3258 |
| 2nd Panzerdivision | `Tank Division` | Dresden | не найдено | 514 |
| 1st Motorised Rifle Division | `Motor Rifle Division` | Erfurt | 60 | 3561 |
| 2nd Motorised Rifle Division | `Motor Rifle Division` | Leipzig | не найдено | 3535 |
| 3rd Motorised Rifle Division | `Motor Rifle Division` | Stralsund | не найдено | 9388 |
| 4th Motorised Rifle Division | `Motor Rifle Division` | Magdeburg | не найдено | 3522 |

### ENG — 6 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Armoured Division | `Armoured Division` | Hannover | 59 | 6377 |
| 3rd Armoured Division | `Armoured Division` | Münster | не найдено | 11388 |
| 4th Armoured Division | `Armoured Division` | Hamm | не найдено | 9509 |
| 2nd Infantry Division | `Motorized Infantry Division` | Leeds | не найдено | 9379 |
| 5th Airborne Brigade | `Parachute Brigade` | Portsmouth | не найдено | 9458 |
| Berlin Infantry Brigade | `Allied Berlin Brigade` | Berlin | 1046 | 13395 |

### FRA — 14 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1re Division Blindee | `Division Blindee` | Trier | не найдено | 9575 |
| 3e Division Blindee | `Division Blindee` | Saarbrücken | не найдено | 11531 |
| 5e Division Blindee | `Division Blindee` | Freiburg | не найдено | 6712 |
| 2e Division Blindee | `Division Blindee` | Metz | не найдено | 9559 |
| 7e Division Blindee | `Division Blindee` | Nancy | 947 | 11516 |
| 10e Division Blindee | `Division Blindee` | Besancon | не найдено | 9642 |
| 8e Division d'Infanterie | `Division d'Infanterie` | Amiens | не найдено | 11420 |
| 15e Division d'Infanterie | `Division d'Infanterie` | Limoges | не найдено | 620 |
| 11e Division Parachutiste | `Parachute Division` | Toulouse | не найдено | 6766 |
| 27e Division Alpine | `Mountain Division` | Lyon | не найдено | 6613 |
| 9e Division d'Infanterie de Marine | `Motorized Infantry Division` | Nantes | не найдено | 11465 |
| 6e Division Legere Blindee | `Division Legere Blindee` | Marseille | не найдено | 11834 |
| 4e Division Aeromobile | `Division Aeromobile` | Nancy | 947 | 11516 |
| Forces Francaises a Berlin | `Allied Berlin Brigade` | Berlin | 1046 | 13395 |


### Продолжение таблиц: оставшиеся 6 стран

### POL — 15 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Armoured Division | `Tank Division` | Warsaw | не найдено | 3544 |
| 2nd Armoured Division | `Tank Division` | Łódź | 87 | 9508 |
| 3rd Armoured Division | `Tank Division` | Katowice | 762 | 6464 |
| 4th Armoured Division | `Tank Division` | Lublin | 92 | 11399 |
| 5th Armoured Division | `Tank Division` | Białystok | не найдено | 11301 |
| 1st Mechanised Division | `Motor Rifle Division` | Krakow | 88 | 9427 |
| 2nd Mechanised Division | `Motor Rifle Division` | Warsaw | не найдено | 3544 |
| 3rd Mechanised Division | `Motor Rifle Division` | Radom | не найдено | 3458 |
| 4th Mechanised Division | `Motor Rifle Division` | Płock | не найдено | 3230 |
| 5th Mechanised Division | `Motor Rifle Division` | Kielce | не найдено | 11430 |
| 6th Mechanised Division | `Motor Rifle Division` | Tarnów | 88 | 442 |
| 7th Mechanised Division | `Motor Rifle Division` | Siedlce | не найдено | 402 |
| 8th Mechanised Division | `Motor Rifle Division` | Suwałki | не найдено | 3254 |
| 6th Airborne Brigade | `Airborne Brigade` | Krakow | 88 | 9427 |
| 7th Coastal Assault Brigade | `Airborne Brigade` | Lublin | 92 | 11399 |

### CZE — 11 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Tank Division | `Tank Division` | Plzen | не найдено | 6418 |
| 2nd Tank Division | `Tank Division` | Tábor | не найдено | 9569 |
| 3rd Tank Division | `Tank Division` | Budweis | не найдено | 9541 |
| 4th Tank Division | `Tank Division` | Brno | не найдено | 3569 |
| 5th Tank Division | `Tank Division` | Prague | не найдено | 11542 |
| 1st Motor Rifle Division | `Motor Rifle Division` | Carlsbad | не найдено | 3585 |
| 2nd Motor Rifle Division | `Motor Rifle Division` | Plzen | не найдено | 6418 |
| 3rd Motor Rifle Division | `Motor Rifle Division` | Bratislava | не найдено | 9692 |
| 4th Motor Rifle Division | `Motor Rifle Division` | Žilina | не найдено | 11539 |
| 5th Motor Rifle Division | `Motor Rifle Division` | Kosice | не найдено | 6573 |
| 22nd Airborne Regiment | `Airborne Brigade` | Prague | не найдено | 11542 |

### PRC — 169 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Tank Division | `Army Tank Division` | Beijing | 608 | 9843 |
| 2nd Tank Division | `Army Tank Division` | Chamdo | не найдено | 10856 |
| 3rd Tank Division | `Army Tank Division` | Changde | 750 | 7101 |
| 4th Tank Division | `Army Tank Division` | Changsha | не найдено | 7097 |
| 5th Tank Division | `Army Tank Division` | Chengdu | не найдено | 4925 |
| 6th Tank Division | `Army Tank Division` | Chongqing | не найдено | 6999 |
| 7th Tank Division | `Army Tank Division` | Dali | 747 | 7965 |
| 8th Tank Division | `Army Tank Division` | Dalian | 745 | 1150 |
| 9th Tank Division | `Army Tank Division` | Fuzhou | не найдено | 4196 |
| 10th Tank Division | `Army Tank Division` | Golmud | не найдено | 7940 |
| 11th Tank Division | `Army Tank Division` | Guangzhou | 592 | 1047 |
| 12th Tank Division | `Army Tank Division` | Guilin | не найдено | 10404 |
| 13th Tank Division | `Army Tank Division` | Guiyang | не найдено | 4504 |
| 1st Infantry Division | `Army Infantry Division` | Beijing | 608 | 9843 |
| 2nd Infantry Division | `Army Infantry Division` | Chamdo | не найдено | 10856 |
| 3rd Infantry Division | `Army Infantry Division` | Changde | 750 | 7101 |
| 4th Infantry Division | `Army Infantry Division` | Changsha | не найдено | 7097 |
| 5th Infantry Division | `Army Infantry Division` | Chengdu | не найдено | 4925 |
| 6th Infantry Division | `Army Infantry Division` | Chongqing | не найдено | 6999 |
| 7th Infantry Division | `Army Infantry Division` | Dali | 747 | 7965 |
| 8th Infantry Division | `Army Infantry Division` | Dalian | 745 | 1150 |
| 9th Infantry Division | `Army Infantry Division` | Fuzhou | не найдено | 4196 |
| 10th Infantry Division | `Army Infantry Division` | Golmud | не найдено | 7940 |
| 11th Infantry Division | `Army Infantry Division` | Guangzhou | 592 | 1047 |
| 12th Infantry Division | `Army Infantry Division` | Guilin | не найдено | 10404 |
| 13th Infantry Division | `Army Infantry Division` | Guiyang | не найдено | 4504 |
| 14th Infantry Division | `Army Infantry Division` | Haikou | не найдено | 1070 |
| 15th Infantry Division | `Army Infantry Division` | Hangzhou | не найдено | 7191 |
| 16th Infantry Division | `Army Infantry Division` | Harbin | не найдено | 10433 |
| 17th Infantry Division | `Army Infantry Division` | Hefei | не найдено | 7222 |
| 18th Infantry Division | `Army Infantry Division` | Hsinking | не найдено | 4572 |
| 19th Infantry Division | `Army Infantry Division` | Huangshan | 749 | 12019 |
| 20th Infantry Division | `Army Infantry Division` | Jinan | не найдено | 1069 |
| 21st Infantry Division | `Army Infantry Division` | Kangding | 752 | 4999 |
| 22nd Infantry Division | `Army Infantry Division` | Kashgar | не найдено | 2015 |
| 23rd Infantry Division | `Army Infantry Division` | Kunming | не найдено | 1319 |
| 24th Infantry Division | `Army Infantry Division` | Lanzhou | не найдено | 12732 |
| 25th Infantry Division | `Army Infantry Division` | Lhasa | не найдено | 5033 |
| 26th Infantry Division | `Army Infantry Division` | Liangshan | 751 | 7294 |
| 27th Infantry Division | `Army Infantry Division` | Mukden | не найдено | 11771 |
| 28th Infantry Division | `Army Infantry Division` | Nanchang | не найдено | 3992 |
| 29th Infantry Division | `Army Infantry Division` | Nanjing | не найдено | 11913 |
| 30th Infantry Division | `Army Infantry Division` | Nanning | 594 | 7137 |
| 31st Infantry Division | `Army Infantry Division` | Ningbo | не найдено | 9974 |
| 32nd Infantry Division | `Army Infantry Division` | Qingdao | 743 | 10000 |
| 33rd Infantry Division | `Army Infantry Division` | Shanghai | не найдено | 7014 |
| 34th Infantry Division | `Army Infantry Division` | Suzhou | не найдено | 10076 |
| 35th Infantry Division | `Army Infantry Division` | Taiyuan | не найдено | 1519 |
| 36th Infantry Division | `Army Infantry Division` | Tianjin | 608 | 10068 |
| 37th Infantry Division | `Army Infantry Division` | Tianshui | не найдено | 2045 |
| 38th Infantry Division | `Army Infantry Division` | Urumqi | не найдено | 4709 |
| 39th Infantry Division | `Army Infantry Division` | Wuhan | не найдено | 4619 |
| 40th Infantry Division | `Army Infantry Division` | Xi'an | 744 | 7418 |
| 41st Infantry Division | `Army Infantry Division` | Xiamen | не найдено | 7071 |
| 42nd Infantry Division | `Army Infantry Division` | Ya'an | 751 | 12141 |
| 43rd Infantry Division | `Army Infantry Division` | Yan'an | не найдено | 8049 |
| 44th Infantry Division | `Army Infantry Division` | Zhangbei | не найдено | 11752 |
| 45th Infantry Division | `Army Infantry Division` | Zhengzhou | не найдено | 9958 |
| 46th Infantry Division | `Army Infantry Division` | Zunyi | 748 | 1010 |
| 47th Infantry Division | `Army Infantry Division` | Beijing | 608 | 9843 |
| 48th Infantry Division | `Army Infantry Division` | Chamdo | не найдено | 10856 |
| 49th Infantry Division | `Army Infantry Division` | Changde | 750 | 7101 |
| 50th Infantry Division | `Army Infantry Division` | Changsha | не найдено | 7097 |
| 51st Infantry Division | `Army Infantry Division` | Chengdu | не найдено | 4925 |
| 52nd Infantry Division | `Army Infantry Division` | Chongqing | не найдено | 6999 |
| 53rd Infantry Division | `Army Infantry Division` | Dali | 747 | 7965 |
| 54th Infantry Division | `Army Infantry Division` | Dalian | 745 | 1150 |
| 55th Infantry Division | `Army Infantry Division` | Fuzhou | не найдено | 4196 |
| 56th Infantry Division | `Army Infantry Division` | Golmud | не найдено | 7940 |
| 57th Infantry Division | `Army Infantry Division` | Guangzhou | 592 | 1047 |
| 58th Infantry Division | `Army Infantry Division` | Guilin | не найдено | 10404 |
| 59th Infantry Division | `Army Infantry Division` | Guiyang | не найдено | 4504 |
| 60th Infantry Division | `Army Infantry Division` | Haikou | не найдено | 1070 |
| 61st Infantry Division | `Army Infantry Division` | Hangzhou | не найдено | 7191 |
| 62nd Infantry Division | `Army Infantry Division` | Harbin | не найдено | 10433 |
| 63rd Infantry Division | `Army Infantry Division` | Hefei | не найдено | 7222 |
| 64th Infantry Division | `Army Infantry Division` | Hsinking | не найдено | 4572 |
| 65th Infantry Division | `Army Infantry Division` | Huangshan | 749 | 12019 |
| 66th Infantry Division | `Army Infantry Division` | Jinan | не найдено | 1069 |
| 67th Infantry Division | `Army Infantry Division` | Kangding | 752 | 4999 |
| 68th Infantry Division | `Army Infantry Division` | Kashgar | не найдено | 2015 |
| 69th Infantry Division | `Army Infantry Division` | Kunming | не найдено | 1319 |
| 70th Infantry Division | `Army Infantry Division` | Lanzhou | не найдено | 12732 |
| 71st Infantry Division | `Army Infantry Division` | Lhasa | не найдено | 5033 |
| 72nd Infantry Division | `Army Infantry Division` | Liangshan | 751 | 7294 |
| 73rd Infantry Division | `Army Infantry Division` | Mukden | не найдено | 11771 |
| 74th Infantry Division | `Army Infantry Division` | Nanchang | не найдено | 3992 |
| 75th Infantry Division | `Army Infantry Division` | Nanjing | не найдено | 11913 |
| 76th Infantry Division | `Army Infantry Division` | Nanning | 594 | 7137 |
| 77th Infantry Division | `Army Infantry Division` | Ningbo | не найдено | 9974 |
| 78th Infantry Division | `Army Infantry Division` | Qingdao | 743 | 10000 |
| 79th Infantry Division | `Army Infantry Division` | Shanghai | не найдено | 7014 |
| 80th Infantry Division | `Army Infantry Division` | Suzhou | не найдено | 10076 |
| 1st Garrison Division | `Regional Division` | Beijing | 608 | 9843 |
| 2nd Garrison Division | `Regional Division` | Chamdo | не найдено | 10856 |
| 3rd Garrison Division | `Regional Division` | Changde | 750 | 7101 |
| 4th Garrison Division | `Regional Division` | Changsha | не найдено | 7097 |
| 5th Garrison Division | `Regional Division` | Chengdu | не найдено | 4925 |
| 6th Garrison Division | `Regional Division` | Chongqing | не найдено | 6999 |
| 7th Garrison Division | `Regional Division` | Dali | 747 | 7965 |
| 8th Garrison Division | `Regional Division` | Dalian | 745 | 1150 |
| 9th Garrison Division | `Regional Division` | Fuzhou | не найдено | 4196 |
| 10th Garrison Division | `Regional Division` | Golmud | не найдено | 7940 |
| 11th Garrison Division | `Regional Division` | Guangzhou | 592 | 1047 |
| 12th Garrison Division | `Regional Division` | Guilin | не найдено | 10404 |
| 13th Garrison Division | `Regional Division` | Guiyang | не найдено | 4504 |
| 14th Garrison Division | `Regional Division` | Haikou | не найдено | 1070 |
| 15th Garrison Division | `Regional Division` | Hangzhou | не найдено | 7191 |
| 16th Garrison Division | `Regional Division` | Harbin | не найдено | 10433 |
| 17th Garrison Division | `Regional Division` | Hefei | не найдено | 7222 |
| 18th Garrison Division | `Regional Division` | Hsinking | не найдено | 4572 |
| 19th Garrison Division | `Regional Division` | Huangshan | 749 | 12019 |
| 20th Garrison Division | `Regional Division` | Jinan | не найдено | 1069 |
| 21st Garrison Division | `Regional Division` | Kangding | 752 | 4999 |
| 22nd Garrison Division | `Regional Division` | Kashgar | не найдено | 2015 |
| 23rd Garrison Division | `Regional Division` | Kunming | не найдено | 1319 |
| 24th Garrison Division | `Regional Division` | Lanzhou | не найдено | 12732 |
| 25th Garrison Division | `Regional Division` | Lhasa | не найдено | 5033 |
| 26th Garrison Division | `Regional Division` | Liangshan | 751 | 7294 |
| 27th Garrison Division | `Regional Division` | Mukden | не найдено | 11771 |
| 28th Garrison Division | `Regional Division` | Nanchang | не найдено | 3992 |
| 29th Garrison Division | `Regional Division` | Nanjing | не найдено | 11913 |
| 30th Garrison Division | `Regional Division` | Nanning | 594 | 7137 |
| 31st Garrison Division | `Regional Division` | Ningbo | не найдено | 9974 |
| 32nd Garrison Division | `Regional Division` | Qingdao | 743 | 10000 |
| 33rd Garrison Division | `Regional Division` | Shanghai | не найдено | 7014 |
| 34th Garrison Division | `Regional Division` | Suzhou | не найдено | 10076 |
| 35th Garrison Division | `Regional Division` | Taiyuan | не найдено | 1519 |
| 36th Garrison Division | `Regional Division` | Tianjin | 608 | 10068 |
| 37th Garrison Division | `Regional Division` | Tianshui | не найдено | 2045 |
| 38th Garrison Division | `Regional Division` | Urumqi | не найдено | 4709 |
| 39th Garrison Division | `Regional Division` | Wuhan | не найдено | 4619 |
| 40th Garrison Division | `Regional Division` | Xi'an | 744 | 7418 |
| 41st Garrison Division | `Regional Division` | Xiamen | не найдено | 7071 |
| 42nd Garrison Division | `Regional Division` | Ya'an | 751 | 12141 |
| 43rd Garrison Division | `Regional Division` | Yan'an | не найдено | 8049 |
| 44th Garrison Division | `Regional Division` | Zhangbei | не найдено | 11752 |
| 45th Garrison Division | `Regional Division` | Zhengzhou | не найдено | 9958 |
| 46th Garrison Division | `Regional Division` | Zunyi | 748 | 1010 |
| 47th Garrison Division | `Regional Division` | Beijing | 608 | 9843 |
| 48th Garrison Division | `Regional Division` | Chamdo | не найдено | 10856 |
| 49th Garrison Division | `Regional Division` | Changde | 750 | 7101 |
| 50th Garrison Division | `Regional Division` | Changsha | не найдено | 7097 |
| 51st Garrison Division | `Regional Division` | Chengdu | не найдено | 4925 |
| 52nd Garrison Division | `Regional Division` | Chongqing | не найдено | 6999 |
| 53rd Garrison Division | `Regional Division` | Dali | 747 | 7965 |
| 54th Garrison Division | `Regional Division` | Dalian | 745 | 1150 |
| 55th Garrison Division | `Regional Division` | Fuzhou | не найдено | 4196 |
| 56th Garrison Division | `Regional Division` | Golmud | не найдено | 7940 |
| 57th Garrison Division | `Regional Division` | Guangzhou | 592 | 1047 |
| 58th Garrison Division | `Regional Division` | Guilin | не найдено | 10404 |
| 59th Garrison Division | `Regional Division` | Guiyang | не найдено | 4504 |
| 60th Garrison Division | `Regional Division` | Haikou | не найдено | 1070 |
| 61st Garrison Division | `Regional Division` | Hangzhou | не найдено | 7191 |
| 62nd Garrison Division | `Regional Division` | Harbin | не найдено | 10433 |
| 63rd Garrison Division | `Regional Division` | Hefei | не найдено | 7222 |
| 64th Garrison Division | `Regional Division` | Hsinking | не найдено | 4572 |
| 65th Garrison Division | `Regional Division` | Huangshan | 749 | 12019 |
| 66th Garrison Division | `Regional Division` | Jinan | не найдено | 1069 |
| 67th Garrison Division | `Regional Division` | Kangding | 752 | 4999 |
| 68th Garrison Division | `Regional Division` | Kashgar | не найдено | 2015 |
| 69th Garrison Division | `Regional Division` | Kunming | не найдено | 1319 |
| 70th Garrison Division | `Regional Division` | Lanzhou | не найдено | 12732 |
| 71st Garrison Division | `Regional Division` | Lhasa | не найдено | 5033 |
| 72nd Garrison Division | `Regional Division` | Liangshan | 751 | 7294 |
| 73rd Garrison Division | `Regional Division` | Mukden | не найдено | 11771 |
| 1st Airborne Division | `Airborne Division` | Beijing | 608 | 9843 |
| 2nd Airborne Division | `Airborne Division` | Chamdo | не найдено | 10856 |
| 3rd Airborne Division | `Airborne Division` | Changde | 750 | 7101 |

### IRQ — 52 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Armoured Division | `Armoured Division IQ` | Basrah | 1011 | 2089 |
| 2nd Armoured Division | `Armoured Division IQ` | Baghdad | не найдено | 2097 |
| 3rd Armoured Division | `Armoured Division IQ` | Basrah | 1011 | 2089 |
| 4th Armoured Division | `Armoured Division IQ` | Basrah | 1011 | 2089 |
| 5th Armoured Division | `Armoured Division IQ` | Baghdad | не найдено | 2097 |
| 1st Mechanised Division | `Mechanised Division IQ` | Basrah | 1011 | 2089 |
| 2nd Mechanised Division | `Mechanised Division IQ` | Baghdad | не найдено | 2097 |
| 3rd Mechanised Division | `Mechanised Division IQ` | Erbil | не найдено | 3916 |
| 1st Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 2nd Infantry Division | `Infantry Division IQ` | не найдено | не найдено | 12879 |
| 3rd Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 4th Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 5th Infantry Division | `Infantry Division IQ` | не найдено | не найдено | 12879 |
| 6th Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 7th Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 8th Infantry Division | `Infantry Division IQ` | не найдено | не найдено | 12879 |
| 9th Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 10th Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 11th Infantry Division | `Infantry Division IQ` | не найдено | не найдено | 12879 |
| 12th Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 13th Infantry Division | `Infantry Division IQ` | Basrah | 1011 | 2089 |
| 14th Infantry Division | `Infantry Division IQ` | не найдено | не найдено | 12879 |
| 15th Infantry Division | `Infantry Division IQ` | Baghdad | не найдено | 2097 |
| 16th Infantry Division | `Infantry Division IQ` | не найдено | не найдено | 3795 |
| 17th Infantry Division | `Infantry Division IQ` | Karbala | не найдено | 7994 |
| 18th Infantry Division | `Infantry Division IQ` | Najaf | 1011 | 8001 |
| 19th Infantry Division | `Infantry Division IQ` | Baghdad | не найдено | 2097 |
| 20th Infantry Division | `Infantry Division IQ` | не найдено | не найдено | 3795 |
| 21st Infantry Division | `Infantry Division IQ` | Karbala | не найдено | 7994 |
| 22nd Infantry Division | `Infantry Division IQ` | Najaf | 1011 | 8001 |
| 23rd Infantry Division | `Infantry Division IQ` | Erbil | не найдено | 3916 |
| 24th Infantry Division | `Infantry Division IQ` | Mosul | 676 | 10106 |
| 25th Infantry Division | `Infantry Division IQ` | Duhok | не найдено | 10811 |
| 26th Infantry Division | `Infantry Division IQ` | Erbil | не найдено | 3916 |
| 27th Infantry Division | `Infantry Division IQ` | Mosul | 676 | 10106 |
| 28th Infantry Division | `Infantry Division IQ` | Duhok | не найдено | 10811 |
| 29th Infantry Division | `Infantry Division IQ` | Erbil | не найдено | 3916 |
| 30th Infantry Division | `Infantry Division IQ` | Mosul | 676 | 10106 |
| 1st Republican Guard Division | `Republican Guard Division` | Baghdad | не найдено | 2097 |
| 2nd Republican Guard Division | `Republican Guard Division` | Basrah | 1011 | 2089 |
| 3rd Republican Guard Division | `Republican Guard Division` | Baghdad | не найдено | 2097 |
| 4th Republican Guard Division | `Republican Guard Division` | Basrah | 1011 | 2089 |
| 5th Republican Guard Division | `Republican Guard Division` | Baghdad | не найдено | 2097 |
| 6th Republican Guard Division | `Republican Guard Division` | Basrah | 1011 | 2089 |
| 7th Republican Guard Division | `Republican Guard Division` | Baghdad | не найдено | 2097 |
| 8th Republican Guard Division | `Republican Guard Division` | Basrah | 1011 | 2089 |
| 1st Special Forces Brigade | `Special Forces Brigade` | Baghdad | не найдено | 2097 |
| 2nd Special Forces Brigade | `Special Forces Brigade` | Basrah | 1011 | 2089 |
| 3rd Special Forces Brigade | `Special Forces Brigade` | Baghdad | не найдено | 2097 |
| 4th Special Forces Brigade | `Special Forces Brigade` | Basrah | 1011 | 2089 |
| 5th Special Forces Brigade | `Special Forces Brigade` | Baghdad | не найдено | 2097 |
| 6th Special Forces Brigade | `Special Forces Brigade` | Basrah | 1011 | 2089 |

### PER — 36 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Armoured Division | `Armoured Division IR` | Ahvaz | не найдено | 7953 |
| 2nd Armoured Division | `Armoured Division IR` | Kermānshāhān | не найдено | 5098 |
| 3rd Armoured Division | `Armoured Division IR` | Ahvaz | не найдено | 7953 |
| 4th Armoured Division | `Armoured Division IR` | Tehran | не найдено | 10837 |
| 1st Infantry Division | `Infantry Division IR` | Ahvaz | не найдено | 7953 |
| 2nd Infantry Division | `Infantry Division IR` | Kermānshāhān | не найдено | 5098 |
| 3rd Infantry Division | `Infantry Division IR` | Sanandaj | не найдено | 4943 |
| 4th Infantry Division | `Infantry Division IR` | Ahvaz | не найдено | 7953 |
| 5th Infantry Division | `Infantry Division IR` | Orumiyeh | не найдено | 7604 |
| 6th Infantry Division | `Infantry Division IR` | Ahvaz | не найдено | 7953 |
| 1st Guard Corps Division | `Sepah Division` | Ahvaz | не найдено | 7953 |
| 2nd Guard Corps Division | `Sepah Division` | Kermānshāhān | не найдено | 5098 |
| 3rd Guard Corps Division | `Sepah Division` | Sanandaj | не найдено | 4943 |
| 4th Guard Corps Division | `Sepah Division` | Ahvaz | не найдено | 7953 |
| 5th Guard Corps Division | `Sepah Division` | Orumiyeh | не найдено | 7604 |
| 6th Guard Corps Division | `Sepah Division` | Ahvaz | не найдено | 7953 |
| 7th Guard Corps Division | `Sepah Division` | Kermānshāhān | не найдено | 5098 |
| 8th Guard Corps Division | `Sepah Division` | Sanandaj | не найдено | 4943 |
| 9th Guard Corps Division | `Sepah Division` | Ahvaz | не найдено | 7953 |
| 10th Guard Corps Division | `Sepah Division` | Orumiyeh | не найдено | 7604 |
| 11th Guard Corps Division | `Sepah Division` | Ahvaz | не найдено | 7953 |
| 12th Guard Corps Division | `Sepah Division` | Kermānshāhān | не найдено | 5098 |
| 13th Guard Corps Division | `Sepah Division` | Sanandaj | не найдено | 4943 |
| 14th Guard Corps Division | `Sepah Division` | Ahvaz | не найдено | 7953 |
| 15th Guard Corps Division | `Sepah Division` | Orumiyeh | не найдено | 7604 |
| 16th Guard Corps Division | `Sepah Division` | Ahvaz | не найдено | 7953 |
| 17th Guard Corps Division | `Sepah Division` | Tehran | не найдено | 10837 |
| 18th Guard Corps Division | `Sepah Division` | Isfahan | не найдено | 2026 |
| 19th Guard Corps Division | `Sepah Division` | Tabriz | не найдено | 1896 |
| 20th Guard Corps Division | `Sepah Division` | Mashhad | не найдено | 5029 |
| 21st Guard Corps Division | `Sepah Division` | Shiraz | не найдено | 8117 |
| 22nd Guard Corps Division | `Sepah Division` | Tehran | не найдено | 10837 |
| 23rd Guard Corps Division | `Sepah Division` | Isfahan | не найдено | 2026 |
| 24th Guard Corps Division | `Sepah Division` | Tabriz | не найдено | 1896 |
| 55th Airborne Brigade | `Airborne Brigade IR` | Shiraz | не найдено | 8117 |
| 23rd Special Forces Brigade | `Airborne Brigade IR` | Tehran | не найдено | 10837 |

### YUG — 31 записей

| Соединение | Шаблон WOC | Город по VP-локализации | State ID | Province ID |
|---|---|---|---:|---:|
| 1st Tank Brigade | `Tank Brigade` | Belgrade | не найдено | 11586 |
| 2nd Tank Brigade | `Tank Brigade` | Novi Sad | не найдено | 619 |
| 3rd Tank Brigade | `Tank Brigade` | Zagreb | не найдено | 11581 |
| 4th Tank Brigade | `Tank Brigade` | Sremska Mitrovica | не найдено | 13306 |
| 5th Tank Brigade | `Tank Brigade` | Zrenjanin | не найдено | 13308 |
| 6th Tank Brigade | `Tank Brigade` | Skopje | не найдено | 3882 |
| 7th Tank Brigade | `Tank Brigade` | Belgrade | не найдено | 11586 |
| 8th Tank Brigade | `Tank Brigade` | Novi Sad | не найдено | 619 |
| 9th Tank Brigade | `Tank Brigade` | Zagreb | не найдено | 11581 |
| 1st Mechanised Brigade | `Mechanised Brigade` | Belgrade | не найдено | 11586 |
| 2nd Mechanised Brigade | `Mechanised Brigade` | Zagreb | не найдено | 11581 |
| 3rd Mechanised Brigade | `Mechanised Brigade` | Ljubljana | 853 | 9627 |
| 4th Mechanised Brigade | `Mechanised Brigade` | Sarajevo | не найдено | 11899 |
| 5th Mechanised Brigade | `Mechanised Brigade` | Osijek | не найдено | 6647 |
| 6th Mechanised Brigade | `Mechanised Brigade` | Pančevo | не найдено | 13305 |
| 7th Mechanised Brigade | `Mechanised Brigade` | Užice | не найдено | 3956 |
| 8th Mechanised Brigade | `Mechanised Brigade` | Belgrade | не найдено | 11586 |
| 9th Mechanised Brigade | `Mechanised Brigade` | Zagreb | не найдено | 11581 |
| 10th Mechanised Brigade | `Mechanised Brigade` | Ljubljana | 853 | 9627 |
| 11th Mechanised Brigade | `Mechanised Brigade` | Sarajevo | не найдено | 11899 |
| 1st Mountain Brigade | `Mountain Brigade` | Ljubljana | 853 | 9627 |
| 2nd Mountain Brigade | `Mountain Brigade` | Sarajevo | не найдено | 11899 |
| 3rd Mountain Brigade | `Mountain Brigade` | Mostar | не найдено | 9894 |
| 4th Mountain Brigade | `Mountain Brigade` | Podgorica | не найдено | 13379 |
| 5th Mountain Brigade | `Mountain Brigade` | Prizren | не найдено | 9849 |
| 6th Mountain Brigade | `Mountain Brigade` | Tetovo | не найдено | 867 |
| 7th Mountain Brigade | `Mountain Brigade` | Karlovac | не найдено | 3592 |
| 8th Mountain Brigade | `Mountain Brigade` | Ljubljana | 853 | 9627 |
| 9th Mountain Brigade | `Mountain Brigade` | Sarajevo | не найдено | 11899 |
| 1st Proletarian Infantry Division | `Infantry Division YU` | Prishtina | не найдено | 6940 |
| 2nd Proletarian Infantry Division | `Infantry Division YU` | Skopje | не найдено | 3882 |
