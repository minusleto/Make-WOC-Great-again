# АЭС и обогатительные заводы на 1988 год

Статус: 26 декабря 2026, значения внесены в `history/states`, это проверяет `tools/tests/test_energy_states.py`. В игре не проверено.

## Как посчитано

- **АЭС:** 1 уровень это 10 ТВт·ч в год. Число уровней страны это выработка её АЭС в 1988 году, делённая на 10 (Бразилия и Пакистан дали меньше 1 ТВт·ч и пропущены). Источник: [МАГАТЭ, отчёт за 1988](https://iaea.org/sites/default/files/gc/gc33-873_en.pdf) и [бюллетень 31-3](https://www.iaea.org/sites/default/files/31304740612.pdf) (**Внешнее**, таблицы распознаны с ошибками).
- **Разбивка по штатам** это моя оценка по расположению станций (**Гипотеза**).
- **Обогатительные заводы:** мощность и размещение тоже моя оценка (**Гипотеза**). Заводы у Канады, Индии и Аргентины стоят по предложению из вопроса 4 проекта: их тяжеловодные реакторы работают на природном уране.
- В КНР действующих АЭС в 1988 году нет.

## Таблица

| Страна, выработка АЭС 1988, ТВт·ч | Штат WOC | Тег | АЭС | Обогащение |
|---|---|---|---|---|
| **США** (53 ур.): 526,9 | 395 Illinois | USA | 6 | 0 |
|  | 360 Pennsylvania | USA | 5 | 0 |
|  | 364 South Carolina | USA | 4 | 0 |
|  | 358 New York | USA | 3 | 0 |
|  | 363 North Carolina | USA | 3 | 0 |
|  | 357 New England | USA | 3 | 0 |
|  | 366 Florida | USA | 3 | 0 |
|  | 362 Virginia | USA | 3 | 0 |
|  | 359 New Jersey | USA | 3 | 0 |
|  | 393 Michigan | USA | 2 | 0 |
|  | 365 Georgia | USA | 2 | 0 |
|  | 377 Arizona | USA | 2 | 0 |
|  | 367 Alabama | USA | 2 | 0 |
|  | 378 California | USA | 2 | 0 |
|  | 394 Wisconsin | USA | 1 | 0 |
|  | 391 Minnesota | USA | 1 | 0 |
|  | 371 Louisiana | USA | 1 | 0 |
|  | 372 Arkansas | USA | 1 | 0 |
|  | 370 Mississippi | USA | 1 | 0 |
|  | 368 Tennessee | USA | 1 | 2 |
|  | 375 Texas | USA | 1 | 0 |
|  | 384 Nebraska | USA | 1 | 0 |
|  | 361 Maryland | USA | 1 | 0 |
|  | 261 Ohio | USA | 1 | 2 |
|  | 369 Kentucky | USA | 0 | 2 |
| **Франция** (26 ур.): 260,2 | 20 Rhone | FRA | 6 | 3 |
|  | 24 Centre | FRA | 5 | 0 |
|  | 15 Normandy | FRA | 4 | 0 |
|  | 29 Nord-Pas-de-Calais | FRA | 4 | 0 |
|  | 19 Aquitaine | FRA | 2 | 0 |
|  | 28 Alsace-Lorraine | FRA | 2 | 0 |
|  | 32 Alpes | FRA | 2 | 0 |
|  | 18 Champagne | FRA | 1 | 0 |
| **СССР** (22 ур.): 215,7 | 195 Leningrad | SOV | 3 | 0 |
|  | 220 Kursk | SOV | 3 | 0 |
|  | 200 Zaporozhe | SOV | 3 | 0 |
|  | 202 Kiev | SOV | 3 | 0 |
|  | 242 Smolensk | SOV | 2 | 0 |
|  | 197 Mykolaiv | SOV | 2 | 0 |
|  | 93 Wołyn | SOV | 1 | 0 |
|  | 247 Kalinin | SOV | 1 | 0 |
|  | 260 Voronezh | SOV | 1 | 0 |
|  | 213 Murmansk | SOV | 1 | 0 |
|  | 815 Aukštaitija | SOV | 1 | 0 |
|  | 401 Balakovo | SOV | 1 | 0 |
|  | 653 Sverdlovsk | SOV | 0 | 1 |
|  | 578 Tomsk | SOV | 0 | 1 |
|  | 568 Krasnoyarsk | SOV | 0 | 1 |
| **Япония** (17 ур.): 167,8 (оценка) | 535 Hokuriku | JAP | 5 | 0 |
|  | 533 Kita-Tohoku | JAP | 4 | 0 |
|  | 532 Tokai | JAP | 2 | 0 |
|  | 534 Koshinetsu | JAP | 2 | 0 |
|  | 528 Kitakyūshū | JAP | 2 | 0 |
|  | 530 Shikoku | JAP | 1 | 0 |
|  | 282 Kanto | JAP | 1 | 0 |
| **ФРГ** (14 ур.): 137,8 | 59 Hannover | GER | 2 | 0 |
|  | 56 Weser-Ems | GER | 2 | 0 |
|  | 58 Holstein | GER | 2 | 0 |
|  | 55 Hessen | GER | 2 | 0 |
|  | 53 Niederbayern | GER | 3 | 0 |
|  | 978 Baden | GER | 3 | 0 |
|  | 57 Westfalen | GER | 0 | 1 |
| **Канада** (8 ур.): 78,2 | 276 Southern Ontario | CAN | 6 | 1 |
|  | 465 New Brunswick | CAN | 1 | 0 |
|  | 468 Saint Lawrence | CAN | 1 | 0 |
| **Великобритания** (7 ур.): 66,3 | 123 South-West England | ENG | 1 | 0 |
|  | 132 Lancashire | ENG | 1 | 1 |
|  | 133 Lanark | ENG | 1 | 0 |
|  | 121 Lothian | ENG | 1 | 0 |
|  | 127 Sussex | ENG | 1 | 0 |
|  | 122 Wales | ENG | 1 | 0 |
|  | 931 Cumbria | ENG | 1 | 0 |
| **Швеция** (7 ур.): 66,3 | 915 Bohuslän | SWE | 3 | 0 |
|  | 139 Småland | SWE | 2 | 0 |
|  | 138 Skåne | SWE | 1 | 0 |
|  | 38 Gävleborg | SWE | 1 | 0 |
| **Испания** (5 ур.): 48,3 | 170 Extremadura | SPR | 2 | 0 |
|  | 165 Catalonia | SPR | 2 | 0 |
|  | 167 Valencia | SPR | 1 | 0 |
| **Бельгия** (4 ур.): 40,6 | 977 Antwerp | BEL | 2 | 0 |
|  | 34 Wallonia | BEL | 2 | 0 |
| **Южная Корея** (4 ур.): 38,0 | 525 Gyeonggi | KOR | 4 | 0 |
| **Тайвань** (3 ур.): 29,3 (оценка) | 524 Taiwan | CHI | 3 | 0 |
| **Чехословакия** (2 ур.): 21,7 | 70 Western Slovakia | CZE | 1 | 0 |
|  | 75 Moravia | CZE | 1 | 0 |
| **Швейцария** (2 ур.): 21,5 | 3 Swiss Plateau | SWI | 2 | 0 |
| **Финляндия** (2 ур.): 18,4 | 111 Uusimaa | FIN | 1 | 0 |
|  | 926 Turku | FIN | 1 | 0 |
| **Болгария** (2 ур.): 16,0 | 48 Sofia | BUL | 2 | 0 |
| **Венгрия** (1 ур.): 12,6 | 974 South Transdanubia | HUN | 1 | 0 |
| **ГДР** (1 ур.): 10,9 (оценка) | 62 Vorpommern | PRE | 1 | 0 |
| **ЮАР** (1 ур.): 10,5 | 681 Cape | SAF | 1 | 0 |
| **Индия** (1 ур.): 5,4 | 429 Bombay | RAJ | 1 | 0 |
|  | 427 Hyderabad | RAJ | 0 | 1 |
| **Аргентина** (1 ур.): 5,1 | 278 Buenos Aires | ARG | 1 | 1 |
| **Югославия** (1 ур.): 3,9 | 853 Ljubljana | YUG | 1 | 0 |
| **Нидерланды** (1 ур.): 3,5 | 7 Holland | HOL | 1 | 0 |
|  | 36 Friesland | HOL | 0 | 1 |

Итого 185 уровней АЭС и 18 уровней обогащения.
