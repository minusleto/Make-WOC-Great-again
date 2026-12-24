#!/usr/bin/env python3
"""Генератор экономики WOC (вариант B, таблица): полоски уровня с кликом в любую точку (шаг 1%),
черновик бюджета с кнопкой «Применить», расчёт доходов/расходов, динамический модификатор.

Создаёт (из списка LAWS ниже):
  interface/woc_economy.gui
  interface/woc_economy.gfx
  common/scripted_guis/woc_economy_scripted_gui.txt
  common/scripted_effects/woc_economy_law_effects.txt   (set/step/fill/apply/reset/inertia по законам)
  common/scripted_effects/woc_economy_calc_effects.txt  (расчёт: calc_base/cur/pv/mods)
  common/dynamic_modifiers/woc_economy_dynamic_modifiers.txt
  localisation/english/woc_economy_l_english.yml
  и по ключу --textures: gfx/interface/woc_economy/*.tga (нужен Pillow)

Ключи: --write (записать), --check (сравнить с файлами в репозитории, код 1 при расхождении),
--textures (перерисовать текстуры).
Править эти файлы руками не нужно: меняйте LAWS и шаблоны здесь.
Остальные эффекты (инициализация, месяц, квартал, ИИ, долг, ставка) пишутся вручную в
common/scripted_effects/woc_economy_effects.txt; --check ищет в обоих файлах вызовы эффектов без определения
и числа, которые должны совпадать с этим файлом (период, шаг инерции, пороги).

Как устроена полоска. Перетаскивания в scripted GUI нет (в документации только клики), поэтому
под полоской лежат 51 прозрачная кнопка шириной 4 px: клик по кнопке k ставит 2k процентов (стрелки меняют на 1%).
Заливку рисуют 20 иконок-блоков по 5% (10 px); кадр иконки берётся из переменной
woc_econ_fr_<закон>_<блок> через properties = { frame = ... }, то есть шаг заливки 1%.
Кадры (версия 9): каждое состояние занимает два соседних кадра текстуры, переменная хранит frame_value(s) = 2s+1,
поэтому картинка верна и при нумерации кадров с нуля, и с единицы (не проверено в игре).
Версия 9 ещё: минималистичная панель (числа в подсказках), кнопка «?» и гайд из трёх окон woc_economy_help_<n>.
Версия 10: четыре строки (социалка, здравоохранение, образование, силовые службы) стали институтами: у страны есть
запас woc_econ_stk_<id> 0..5000 (уровни по 1000, как институты в Victoria 3, Внешнее), бюджет задаёт целевой запас,
запас медленно идёт к цели, потолок административной ёмкости woc_econ_cap ограничивает рост, фокусы и решения
добавляют запас эффектом woc_econ_inst_add_<id>. Эффекты и рост считаются от запаса (eff), а не от процента бюджета.
Интерфейс упрощён: свои маленькие кнопки, чекбоксы автопилота, пресеты и программы без пояснительных строк.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STEP_PX = 2                 # ширина одного процента в пикселях
BLOCKS = 20                 # блоки заливки по 5%
BLOCK_PCT = 5
BLOCK_W = BLOCK_PCT * STEP_PX          # 10
ZONE_PCT = 2                # шаг клика по полоске, процентов (стрелки дают 1%)
ZONES = 100 // ZONE_PCT + 1  # кнопки 0, 2, ..., 100 процентов: 51 штука вместо 101, зона вдвое шире
ZONE_W = STEP_PX * ZONE_PCT  # 4 px
TRACK_PAD = 2               # место слева под кнопку 0% и рамку
TRACK_W = TRACK_PAD + 100 * STEP_PX + 2   # 204
BAR_H = 22
# Версия 9: как движок нумерует кадры спрайта (с нуля или с единицы), не проверено, а в версии 8 галочки и часть
# светофоров не менялись на скриншоте (Гипотеза: кадры считаются с единицы). Поэтому каждое состояние занимает ДВА
# соседних кадра текстуры, а переменная хранит нечётное число frame_value(s) = 2s+1: при нумерации с нуля это второй
# кадр пары, при нумерации с единицы первый, картинка одна и та же. Не проверено в игре.
FILL_STATES = 6             # состояния заливки: 0 пусто, 1..5 = 1..5 шагов блока
FRAMES = FILL_STATES * 2    # кадров в текстуре заливки
ARROW_W = 22
PANEL_W = 620
# Версия 14 (просьба владельца «как в TDF, понятнее»; идея оформления: Внешнее): окно сверху вниз это строка заголовка,
# пять плиток с главными числами, список «Доходы», список «Расходы» (с администрацией и процентами по долгу), строка
# черновика, кнопки и автопилот. Справа пресеты, программы и «Действует сейчас». У строк и кнопок свои значки 18x18.
ICON_SIZE = 18
# колонки таблицы (x внутри панели)
COL_ICON_X = 10
COL_NAME_X, COL_NAME_W = 32, 154
COL_ARL_X = 188
TRACK_X = 216
COL_ARR_X = TRACK_X + TRACK_W + 4          # 424
# Версия 11: в строке показаны настоящие числа черновика: доля ВВП («8.0%») и сумма (млрд в месяц), у институтов ещё «L2» и тренд.
COL_LEVEL_X, COL_LEVEL_W = 448, 50         # доля ВВП при черновике
COL_MONEY_X, COL_MONEY_W = 500, 62         # млрд в месяц при черновике
COL_INST_X, COL_INST_W = 566, 28           # у институтов: уровень «L2» и значок тренда
COL_TREND_X = 602
SECTION_H = 22              # полоса заголовка раздела («Доходы», «Расходы», «Быстрый бюджет»)
TITLE_H = 36                # строка заголовка окна
TILE_Y, TILE_H, TILE_W, TILE_GAP = 40, 58, 186, 6
BODY_Y = TILE_Y + TILE_H + 6                # 104: под плитками начинаются списки и правый блок
HEAD_H = BODY_Y                             # заголовок и плитки
COLHEAD_H = SECTION_H + 4                   # полоса раздела с подписями столбцов
ROW_Y0, ROW_STEP = HEAD_H + COLHEAD_H, 28
TILES = [("gdp", "grw"), ("treasury", None), ("debt", "debt"), ("balance", "bal"), ("inflation", "infl")]   # плитка, её светофор
TITLE_BAR_H = 30            # плашка заголовка окна
BUTTON_FX = "gfx/FX/buttonstate.lua"        # подсветка при наведении и нажатии, тот же эффект у кнопок интерфейса мода (класс WOC)
# значки 18x18 (GFX_woc_ico_<id>): в окне как картинки, в подсказках как £woc_ico_<id>. Рисуются Pillow, см. icon_art().
ICON_IDS = ["budget", "gdp", "treasury", "debt", "balance", "inflation", "income", "spend", "tax", "corp", "vat", "social",
            "health", "edu", "police", "military", "invest", "admin", "interest", "apply", "print", "ind", "rsc", "arm",
            "adm", "ws", "morale", "train"]
ICON_DRAW = 4               # значок рисуется в ICON_SIZE * ICON_DRAW пикселей и уменьшается
CHECK_SIZE = 18             # чекбокс автопилота: кадр 18x18, два состояния (0 пусто, 1 с галочкой) по два кадра
CHECK_STATES = 2
CHECK_FRAMES = CHECK_STATES * 2
AUTO_X0, AUTO_STEP = 12, 146
AUTO_HIT_W, AUTO_HIT_H = 140, 22        # прозрачная кнопка поверх чекбокса и подписи
BTN_W, BTN_H = 90, 24       # собственная маленькая кнопка GFX_woc_btn (вместо GFX_button_148x34, версия 10)
BTN_GAP = 4
BIG_BTN_H = 28              # кнопки строки действий: «Применить» (главная, зелёная), «Сброс», «Печать денег»
APPLY_X, APPLY_W = 10, 150
RESET_X, RESET_W = APPLY_X + APPLY_W + 6, 90
PRINT_X, PRINT_W = RESET_X + RESET_W + 6, 130
RATE_X0 = 400               # ставка ЦБ справа от кнопок: подпись, стрелка, значение, стрелка
PROG_BTN_W, PROG_BTN_H = 130, 26
HELP_SIZE = 22              # кнопка «?» и кнопка «закрыть» в шапке
HELP_PAGES = 3              # страниц гайда: три отдельных окна woc_economy_help_<n> (двигаются, открываются по центру экрана)
ADMIN_PCT = 5               # администрация: столько процентов ВВП в год, всегда (не настраивается)
# автопилот игрока: id (переменная woc_econ_auto_<id>, 0/1; кадр галочки woc_econ_autof_<id>), подпись на кнопке
AUTOS = [("tax", "Auto taxes"), ("war", "War footing"), ("rate", "Auto rate"), ("apply", "Auto apply")]


def frame_value(state):
    """Значение переменной кадра для состояния state: два соседних кадра на состояние (см. выше), поэтому 2s+1."""
    return 2 * state + 1

# ---------------------------------------------------------------- версия 10: институты (запас 0..5000)
# Гипотеза: все числа ниже заглушки. Внешнее (идея): Victoria 3, институты растут по уровням и ограничены бюрократией;
# MD/TDF, уровни 1..5 без запаса и с ожиданиями по богатству страны. Не проверено в игре.
INST_MAX = 5000             # запас института: 0..5000, пять уровней по INST_LEVEL
INST_LEVEL = 1000
INST_SLOPE = 50             # пунктов целевого запаса на 1% бюджета выше (ниже) 50: цель = E + (pct-50)*INST_SLOPE
INST_UP = 15                # запас растёт не быстрее, пунктов в месяц (игрок)
INST_DOWN = 8               # и падает не быстрее
# Ожидаемый запас E (с него страна стартует) и потолок cap (административная ёмкость) по ярусам развития.
# Метод: ярусы по тегам вручную (Гипотеза), страны вне списков получают ярус "mid". Данные UNDP/OECD/World Bank 1988
# нужны от владельца, чтобы заменить ярусы реальными числами.
# Версия 11 исправила три тега, которые в версии 10 были не теми странами (имя файла в history/countries, класс WOC):
# BRD это Бурунди, а не ФРГ (ФРГ в моде GER), SIN это Синд (Сингапур SNG), TAN это Танну-Тува (Танзания TZN).
INST_TIERS = [
    dict(id="rich", e=3500, cap=5000, tags="USA CAN ENG FRA GER JAP AST NZL SWE NOR DEN FIN HOL BEL LUX SWI AUS ICE ITA".split()),
    dict(id="adv", e=2500, cap=4000, tags="SPR POR IRE GRE ISR SOV DDR POL CZE HUN YUG BUL ROM KOR SNG ARG URG".split()),
    dict(id="poor", e=700, cap=2000, tags="UGA ETH SOM SUD SSD CHA MLI RWA ANG MZB MLW AFG BAN NEP HAI TZN ERI GAM GNB BHU LAO BRD".split()),
]
INST_DEFAULT = dict(id="mid", e=1500, cap=3000, tags=[])
INST_CAP_STEP = 500         # типичная прибавка потолка от фокуса (woc_econ_cap_add); справочное число для документации
INST_FOCUS_POINTS = 300     # типичная прибавка запаса от фокуса (woc_econ_inst_add_<id>); справочное число

# Модель (Гипотеза: числа-заглушки до калибровки; в игре не проверено).
INERTIA = 5                 # пунктов уровня в месяц, на которые действующий уровень приближается к цели
LOCK_MONTHS = 3             # после «Применить» (и после смены ставки) следующая смена закрыта на столько месяцев
BUDGET_MONTHS = 12          # «День бюджета»: раз в 12 месяцев замок снимается сразу
QUARTER_MONTHS = 3          # инфляция и ИИ считаются раз в квартал
GROWTH_BASE = 1.8           # рост ВВП в год при всех уровнях 50%, процентных пунктов
# Нейтральная ставка страны woc_econ_rate_n задаётся при старте: ставка выше неё замедляет рост и сбивает инфляцию.
RATE_MAX = 20
INFL_FREE = 3               # инфляция выше обычного уровня страны (infl_base) на столько пунктов штрафа не даёт
INFL_CAP = 30               # выше этого превышения штраф не растёт
INFL_GROWTH_PENALTY = 0.15  # пунктов роста за пункт инфляции выше INFL_FREE
INFL_STAB_PENALTY = 0.1     # пунктов стабильности за пункт инфляции выше INFL_FREE
RATE_GROWTH = 0.1           # пунктов роста за пункт ставки выше нейтральной (со знаком минус)
DEBT_GROWTH = 3             # пунктов роста за 100% долга к ВВП выше DEBT_GROWTH_FROM (со знаком минус)
DEBT_GROWTH_FROM = 0.6
RATE_INTEREST = 0.3         # пунктов ставки по долгу за пункт ставки ЦБ выше нейтральной
RATE_INFL = 0.4             # пунктов инфляции за пункт ставки ЦБ выше нейтральной (со знаком минус)
DEFICIT_INFL = 0.4          # пунктов целевой инфляции за пункт дефицита (% ВВП в год)
INFL_SMOOTH = 0.3           # доля разрыва с целью, закрываемая за квартал
CYCLE_DECAY = 0.3           # затухание шока цикла за квартал, пунктов роста
DEBT_RATIO_MAX = 5          # предел показателя долг/ВВП в расчётах (до этого дефолт срабатывает давно)
DEBT_CAP = 1.5              # потолок долга, доля ВВП: выше при квартальной проверке страна объявляет дефолт
DEBT_CAP_RESERVE = 2.5      # потолок для эмитентов резервных валют (USA, JAP, GER, ENG, FRA), Внешнее: Democracy 4
DEFAULT_HAIRCUT = 0.5       # после дефолта остаётся такая доля долга
DEFAULT_QUARTERS = 8        # сколько кварталов длятся последствия дефолта
DEFAULT_INTEREST = 3        # пунктов к ставке по долгу в эти кварталы
DEFAULT_GROWTH = 1          # пунктов роста, которые отнимает дефолт в эти кварталы
DEFAULT_PENALTY = {"stab": -5, "build": -5, "pp": -10}
WAR_COST = 1.5              # во сколько раз дороже военные расходы, пока страна воюет (has_war = yes)
# ВВП и фабрики (версия 12). ВВП остаётся историческим запасом; фабрики двигают его относительно прошлого месяца.
FAC_ELASTICITY = 0.3        # доля ВВП, которая движется вместе с фабричными мощностями (Гипотеза)
FAC_SMOOTH = 10             # добавка к знаменателю: малым странам одна фабрика не даёт +15% ВВП
FAC_MAX_DELTA = 300         # предел месячного прироста мощностей в расчёте (защита от диапазона переменной)
FAC_MAX_SHARE = 0.3         # предел изменения ВВП за один месяц от фабрик, доля ВВП
PRINT_PCT_GDP = 1          # «Печать денег»: сколько процентов ВВП добавляет в казну за раз
PRINT_INFL = 4              # и на сколько пунктов сразу поднимает инфляцию
PRINT_LOCK = 3              # месяцев до следующей печати у игрока
INFL_BUILD_PENALTY = 0.3    # пунктов скорости строительства за пункт инфляции выше обычной (+INFL_FREE)
INFL_CG = 0.2               # пунктов доли потребительских товаров за пункт инфляции выше обычной (+INFL_FREE)
# Версия 8: связи бюджета с настоящей игрой (Гипотеза: числа-заглушки; в игре не проверено).
OUT_PER_GROWTH = 2.5        # пунктов выпуска заводов за пункт годового роста ВВП выше (ниже) GROWTH_BASE
OUT_CAP = 15                # итоговый выпуск заводов (рост ВВП и программы вместе) ограничен этим числом пунктов в обе стороны
PP_INFL = 1.0               # пунктов политической силы за пункт инфляции выше обычной (+INFL_FREE), со знаком минус
AI_PRINT_DEBT = 0.8         # ИИ печатает деньги при дефиците, если долг выше этой доли потолка...
AI_PRINT_EXCESS = 10        # ...и инфляция выше обычной меньше чем на столько пунктов
AI_TAX_RELAX_PERMILLE = 0.8  # ИИ снижает налог (на 5 пунктов), только если профицит в месяц больше этого числа тысячных ВВП (эффект шага около 0,5)
AI_WAR_MILITARY_MAX = 80    # потолок цели военных расходов ИИ на войне
AI_PEACE_MILITARY = 50      # в мирное время ИИ возвращает цель военных расходов к этому уровню (по 5 в квартал)
# пороги долга (доля ВВП) -> штрафы к стабильности и скорости строительства, пункты
DEBT_TIERS = [(0.6, {"stab": -2}), (0.9, {"stab": -3, "build": -5}), (1.2, {"stab": -5, "build": -5})]
# Модификаторы: ключ, название, имя модификатора движка (все есть в common/dynamic_modifiers/0_dynamic_modifiers.txt)
MODS = [
    ("stab", "Stability", "stability_factor"),
    ("build", "Construction speed", "production_speed_buildings_factor"),
    ("res", "Research speed", "research_speed_factor"),
    ("morale", "Army morale", "army_morale_factor"),
    ("train", "Training time", "training_time_factor"),
    ("ws", "War support", "war_support_factor"),
    ("cg", "Consumer goods", "consumer_goods_factor"),
    # версия 8: out и pp у всех держателей модификатора (из роста ВВП и инфляции), остальные три только от программ игрока
    ("out", "Factory output", "industrial_capacity_factory"),
    ("pp", "Political power gain", "political_power_factor"),
    ("eff", "Factory efficiency gain", "production_factory_efficiency_gain_factor"),
    ("loc", "Local resources", "local_resources_factor"),
    ("conv", "Conversion cost to military", "conversion_cost_civ_to_mil_factor"),
]
PROGRAM_KEYS = ("eff", "loc", "conv")     # их меняют только программы игрока: у ИИ всегда 0
DM_NAME = "woc_econ_dm"
DM_ICON = "GFX_idea_man_five_year_plan_industry"

# id, название, код цвета текста (§), цвет заливки RGB, доля ВВП при 0% (base) и размах до 100% (span) в
# процентных пунктах ВВП, kind: income или expense, growth: пункты роста ВВП в год на 1% уровня выше 50,
# mods: пункты модификатора на 1% уровня выше 50 (Гипотеза, числа-заглушки), war: множитель стоимости на войне.
LAWS = [
    dict(id="tax", title="Income tax", code="Y", rgb=(230, 200, 60), base=10, span=12, kind="income",
         growth=-0.01, mods={"stab": -0.05, "cg": -0.03}),
    dict(id="corp", title="Corporate tax", code="Y", rgb=(235, 135, 45), base=2, span=8, kind="income",
         growth=-0.02, mods={"build": -0.1}),
    dict(id="vat", title="Consumption tax", code="Y", rgb=(190, 150, 90), base=1.75, span=6, kind="income",
         growth=-0.005, mods={"stab": -0.04, "cg": -0.05}, core=False),
    dict(id="social", title="Social spending", code="G", rgb=(80, 200, 90), base=4, span=8, kind="expense",
         growth=0, mods={"stab": 0.05, "cg": 0.03}, inst=True),
    dict(id="health", title="Healthcare", code="G", rgb=(120, 215, 160), base=1, span=3, kind="expense",
         growth=0.005, mods={"stab": 0.03}, core=False, inst=True),
    dict(id="edu", title="Education and science", code="H", rgb=(150, 130, 235), base=0.5, span=1.5, kind="expense",
         growth=0.01, mods={"res": 0.2}, core=False, inst=True),
    dict(id="police", title="Security services", code="R", rgb=(160, 110, 110), base=0.5, span=1, kind="expense",
         growth=-0.01, mods={"stab": 0.06}, core=False, inst=True),
    dict(id="military", title="Military spending", code="R", rgb=(210, 70, 60), base=2, span=4, kind="expense",
         growth=0, mods={"ws": 0.08, "morale": 0.1, "train": -0.1}, war=WAR_COST),
    dict(id="invest", title="Investment", code="H", rgb=(80, 170, 240), base=0, span=8, kind="expense",
         growth=0.03, mods={"build": 0.2, "res": 0.1}),
]


def core_laws():
    """Законы, которые считаются у всех стран. Остальные (core=False) есть только у игрока, ИИ держит их на 50%:
    на 50% они в сумме не дают ни дефицита, ни профицита (проверяется тестом), поэтому ИИ их просто не считает."""
    return [law for law in LAWS if law.get("core", True)]


def lite_effect_laws():
    """Законы, чьи рост и модификаторы считает облегчённый расчёт ИИ: основные без институтов. Институты у ИИ
    добавляются отдельным блоком, только если у страны есть запас (woc_econ_cap): фокус дал ей институт."""
    return [law for law in core_laws() if not law.get("inst")]


def inst_laws():
    """Строки-институты: у игрока уровень эффектов идёт от запаса (woc_econ_eff_<id>), а не от процента бюджета."""
    return [law for law in LAWS if law.get("inst")]


def is_inst(law):
    return bool(law.get("inst"))


def eff_var(law):
    """Переменная уровня для эффектов (рост, модификаторы): eff у институтов, pct у остальных."""
    return f"woc_econ_eff_{law['id']}" if is_inst(law) else f"woc_econ_pct_{law['id']}"


def money_var(law):
    return f"woc_econ_inc_{law['id']}" if law["kind"] == "income" else f"woc_econ_exp_{law['id']}"


def g(x):
    """Число без хвоста нулей для скрипта."""
    return f"{x:g}"


def growth_text(law):
    gr = law["growth"]
    unit = "point of the effect level above 50" if is_inst(law) else "1% above 50%"
    below = "each point below" if is_inst(law) else "each 1% below"
    if not gr:
        return "It has no direct effect on GDP growth."
    if gr > 0:
        return f"Each {unit} adds {g(gr)} points to yearly GDP growth, {below} subtracts the same."
    return f"Each {unit} takes {g(-gr)} points from yearly GDP growth, {below} adds the same."


def mods_text(law):
    parts = []
    names = {k: n for k, n, _ in MODS}
    for k, _, _ in MODS:
        c = law["mods"].get(k)
        if c:
            parts.append(f"{names[k]} {c * 10:+g}%")
    return ", ".join(parts)


# ---------------------------------------------------------------- версия 8: программы, пресеты, светофоры

# Программы за счёт казны (Гипотеза: числа-заглушки; в игре не проверено). Покупает только игрок, ИИ их не знает.
# cost: доля годового ВВП, списывается из казны сразу. Казна должна её содержать, а пока есть долг, казна пуста
# (долг гасится первым), поэтому в долгу программу не купить. mods: пункты модификатора на PROGRAM_MONTHS месяцев,
# потом пауза PROGRAM_COOLDOWN месяцев. Ключи программ (eff, loc, conv) не заняты законами, поэтому программа не
# дешевле закона, а даёт то, чего законы не дают.
PROGRAM_MONTHS = 12
PROGRAM_COOLDOWN = 12
PROGRAMS = [
    dict(id="ind", title="Industry", cost=1.5, mods={"eff": 10, "out": 2}),
    dict(id="rsc", title="Resources", cost=1.0, mods={"loc": 10}),
    dict(id="arm", title="Arms", cost=1.5, mods={"conv": -20}),
    dict(id="adm", title="Reform", cost=1.0, mods={"pp": 10}),
]


def _lv(**kw):
    return {law["id"]: kw.get(law["id"], 50) for law in LAWS}


# Пресеты бюджета: заполняют ЧЕРНОВИК (кнопка «Применить» остаётся за игроком). Уровни подобраны так, чтобы баланс
# в мирное время (до процентов по долгу) был около нуля или в плюсе, кроме явной ставки на рост.
PRESETS = [
    dict(id="bal", title="Balanced", note="All levels 50%", levels=_lv()),
    dict(id="aus", title="Austerity", note="Cut spending, build a surplus",
         levels=_lv(tax=55, vat=55, social=40, health=45, edu=45, military=45, invest=45)),
    dict(id="gro", title="Growth", note="Invest and educate, low profit tax",
         levels=_lv(corp=45, vat=55, social=45, edu=60, military=45, invest=65)),
    dict(id="wel", title="Welfare", note="Social care paid by taxes",
         levels=_lv(tax=65, corp=60, vat=55, social=85, health=85, edu=55, police=45, military=40, invest=45)),
    dict(id="war", title="Wartime", note="Heavy military, high taxes",
         levels=_lv(tax=60, corp=55, vat=55, social=35, health=40, edu=45, police=60, military=80, invest=55)),
]


def preset_stats(levels, war=False):
    """Баланс (процентов ВВП в год, до процентов по долгу), рост ВВП и модификаторы (пункты) при уровнях levels:
    то же, что считают скрипты при уровнях в силе, без инфляции, ставки, долга и цикла."""
    inc, exp = 0.0, float(ADMIN_PCT)         # администрация
    growth = GROWTH_BASE
    mods = {k: 0.0 for k, _, _ in MODS}
    for law in LAWS:
        lvl = levels[law["id"]]
        share = law["base"] + law["span"] * lvl / 100
        if law["kind"] == "income":
            inc += share
        else:
            exp += share * (law["war"] if war and law.get("war") else 1)
        growth += (lvl - 50) * law["growth"]
        for k, c in law["mods"].items():
            mods[k] += (lvl - 50) * c
    mods["out"] = max(-OUT_CAP, min(OUT_CAP, (growth - GROWTH_BASE) * OUT_PER_GROWTH))
    return round(inc - exp, 1), round(growth, 1), {k: round(v, 1) for k, v in mods.items() if round(v, 1)}


def preset_text(p):
    """Короткая строка рядом с кнопкой пресета (версия 9: без чисел, числа в подсказке кнопки)."""
    return f"§H{p['note']}§!"


def preset_tip(p):
    bal, growth, mods = preset_stats(p["levels"])
    names = {k: n for k, n, _ in MODS}
    lines = [f"§Y{p['title']}§!", p["note"] + ".", "",
             ", ".join(f"{law['title']} {p['levels'][law['id']]}%" for law in LAWS) + ".", "",
             f"In peacetime, before interest on debt: balance §Y{bal:+.1f}%§! of GDP a year, GDP growth §Y{growth:.1f}%§!."]
    if mods:
        lines.append("Effects of the levels: " + ", ".join(f"{names[k]} {v:+g}%" for k, v in mods.items()) + ".")
    if p["id"] == "war":
        wbal = preset_stats(p["levels"], war=True)[0]
        lines.append(f"At war the military line costs x{g(WAR_COST)}: balance §Y{wbal:+.1f}%§!.")
    lines += ["", "Fills the draft bars only. Nothing changes until you press Apply. The growth figure holds once the institutions have caught up (it takes years)."]
    return "\\n".join(lines)


# Светофоры (человеческие страны): переменная woc_econ_lt_<id> = frame_value(состояние), состояния 0 зелёный,
# 1 жёлтый, 2 красный. Статус программы woc_econ_pl_<id> тоже frame_value(состояние): 0 зелёный (можно купить),
# 1 жёлтый (не хватает казны), 3 синий (работает), 4 серый (пауза). Пороги: Гипотеза.
LIGHT_GREEN, LIGHT_YELLOW, LIGHT_RED, LIGHT_BLUE, LIGHT_GREY = range(5)
PL_READY, PL_SHORT, PL_WORKING, PL_PAUSE = LIGHT_GREEN, LIGHT_YELLOW, LIGHT_BLUE, LIGHT_GREY
LIGHTS = [("bal", "Balance"), ("grw", "Growth"), ("infl", "Inflation"), ("debt", "Debt")]   # id, подпись у светофора
LIGHT_SIZE = 14
TREND_FLAT, TREND_UP, TREND_DOWN = range(3)      # значок тренда института: три состояния по два кадра, 14x14
TREND_FRAMES = 3 * 2
LIGHT_STATES = 5
LIGHT_FRAMES = LIGHT_STATES * 2
LIGHT_INFL_RED = 10         # инфляция выше обычной больше чем на столько пунктов: красный (жёлтый выше INFL_FREE)
LIGHT_GROWTH_GREEN = 1.5    # рост ВВП в год не ниже этого: зелёный
LIGHT_GROWTH_RED = 0.5      # ниже этого: красный
LIGHT_BAL_RED_PERMILLE = 0.8   # дефицит в месяц больше этого числа тысячных ВВП (около 1% ВВП в год): красный


# ---------------------------------------------------------------- gui

def _tb(w, name, x, y, width, height, text, fmt="left", tip=None, delayed=None, font="hoi_18mbs"):
    w("\t\tinstantTextBoxType = {")
    w(f'\t\t\tname = "{name}"')
    w(f"\t\t\tposition = {{ x = {x} y = {y} }}")
    w(f'\t\t\tfont = "{font}"')
    w(f'\t\t\ttext = "{text}"')
    w(f"\t\t\tformat = {fmt}")
    w(f"\t\t\tmaxWidth = {width}")
    w(f"\t\t\tmaxHeight = {height}")
    w("\t\t\tfixedsize = yes")
    if tip:
        w(f'\t\t\tpdx_tooltip = "{tip}"')
    if delayed:
        w(f'\t\t\tpdx_tooltip_delayed = "{delayed}"')
    w("\t\t}")


def _btn(w, name, sprite, x, y, tip=None, text=None, font=None, sound="click_default", over="ui_menu_over"):
    w("\t\tbuttonType = {")
    w(f'\t\t\tname = "{name}"')
    w(f'\t\t\tspriteType = "{sprite}"')
    w(f"\t\t\tposition = {{ x = {x} y = {y} }}")
    if font:
        w(f'\t\t\tbuttonFont = "{font}"')
    if text:
        w(f'\t\t\tbuttonText = "{text}"')
    if tip:
        w(f'\t\t\tpdx_tooltip = "{tip}"')
    if sound:
        w(f"\t\t\tclicksound = {sound}")      # звуки интерфейса, те же, что у остальных окон мода (класс WOC)
    if over:
        w(f"\t\t\toversound = {over}")
    w("\t\t}")


def _icon(w, name, sprite, x, y, transparent=False):
    w("\t\ticonType = {")
    w(f'\t\t\tname = "{name}"')
    w(f'\t\t\tspriteType = "{sprite}"')
    w(f"\t\t\tposition = {{ x = {x} y = {y} }}")
    if transparent:
        w("\t\t\talwaystransparent = yes")
    w("\t\t}")


def zone_x(k):
    """x k-й кнопки-зоны внутри окна: зона 0 лежит на левом крае полоски, зона k закрывает проценты 2k-1 и 2k."""
    return TRACK_X - STEP_PX if k == 0 else TRACK_X + TRACK_PAD + (k - 1) * ZONE_W


def panel_layout():
    """Вертикальная раскладка окна (версия 14): заголовок и плитки, раздел «Доходы» (три строки и итог), раздел «Расходы»
    (шесть строк, администрация, проценты по долгу, итог), строка черновика, кнопки со ставкой, автопилот.
    Возвращает словарь y-координат и высоту окна."""
    L = {"income_head": BODY_Y, "tax_rows": ROW_Y0}
    n_inc = sum(1 for law in LAWS if law["kind"] == "income")
    L["income_total"] = ROW_Y0 + ROW_STEP * n_inc
    L["spend_head"] = L["income_total"] + 24
    L["exp_rows"] = L["spend_head"] + COLHEAD_H
    y = L["exp_rows"] + ROW_STEP * (len(LAWS) - n_inc)
    L["admin"] = y
    L["interest"] = y + 24
    L["spend_total"] = y + 48
    L["totals"] = y + 76
    L["rate"] = L["totals"] + 26
    L["auto"] = L["rate"] + BIG_BTN_H + 6
    L["height"] = L["auto"] + AUTO_HIT_H + 8
    return L


def row_y(law, L=None):
    """y строки бюджета: налоги в разделе «Доходы», остальные в разделе «Расходы»."""
    L = L or panel_layout()
    same = [x["id"] for x in LAWS if x["kind"] == law["kind"]]
    top = L["tax_rows"] if law["kind"] == "income" else L["exp_rows"]
    return top + ROW_STEP * same.index(law["id"])


def tile_x(i):
    """x i-й плитки: пять плиток по центру окна."""
    total = len(TILES) * TILE_W + (len(TILES) - 1) * TILE_GAP
    return (TOTAL_W - total) // 2 + i * (TILE_W + TILE_GAP)


# Версия 11: ОДНО перетаскиваемое окно woc_economy_panel. Версия 14: заголовок («Бюджет страны», замок, «?», закрыть),
# под ним пять плиток, слева списки доходов и расходов, справа «Быстрый бюджет» (пресеты заполняют черновик, программы
# платит казна) и «Действует сейчас». Открывает окно кнопка woc_economy_open у режимов карты, закрывает кнопка в шапке.
HEAD_X, HEAD_Y = 20, 56     # где окно появляется (слева сверху, дальше его можно двигать)
SIDE_X0 = PANEL_W + 8       # левый край блока «Quick budget» внутри окна
SIDE_W = 340
TOTAL_W = SIDE_X0 + SIDE_W  # ширина окна
HELP_X = TOTAL_W - 2 * HELP_SIZE - 16       # кнопка «?» левее кнопки «закрыть»
STATUS_W = 280
# Кнопка открытия: окно 34x34 от нижнего правого угла экрана (orientation = lower_right, левый верхний угол окна на OPEN_X
# пикселей левее правого края и OPEN_Y выше нижнего). Ванильное окно режимов карты MapmodesInterface_Ingame стоит в точке
# (-631, -244) со столбцом кнопок от x = 549 (то есть 82 px от правого края) и фоном до y = 190 (то есть 54 px над нижним
# краем), так что кнопка лежит левее столбца у его нижнего конца. Точку подобрал по числам файла interface/mapmodes_interface.gui
# (класс WOC), в игре не проверена: сдвигается константами.
OPEN_W = OPEN_H = 34
OPEN_X, OPEN_Y = -126, -84
SIDE_BTN_X = SIDE_X0 + 12
SIDE_COLS = 3               # пресеты сеткой по три кнопки в ряд
SIDE_ROW = 28               # шаг рядов пресетов
SIDE_PROG_ROW = 28          # шаг строк программ
SIDE_PROG_LIGHT_X = SIDE_BTN_X + PROG_BTN_W + 6
SIDE_PROG_INFO_X = SIDE_PROG_LIGHT_X + 20
# «Действует сейчас»: по строке на модификатор, самые заметные сверху. (ключ, текстовый значок)
FX_LINES = [("stab", "stability_texticon"), ("cg", "consumer_goods_texticon"), ("build", "civ_factory"),
            ("out", "mil_factory"), ("res", "research_icon"), ("pp", "pol_power"), ("ws", "woc_ico_ws"),
            ("morale", "woc_ico_morale"), ("train", "woc_ico_train")]
FX_ROW = 20
FX_VALUE_X = SIDE_X0 + 250  # значение справа, подпись слева от него
LOWER_IS_GOOD = ("cg", "train")   # рост этих чисел игроку вреден: цвет обратный
# Гайд («?»): три отдельных перетаскиваемых окна по центру экрана (поверх таблицы они не лежат: окно таблицы можно двигать).
HELP_WIN_W = 780
HELP_WIN_H = 620
HELP_BTN_Y = HELP_WIN_H - 36
HELP_CHAR_W, HELP_LINE_H = 9, 18      # оценка шрифта hoi_16mbs: ~9 px на знак, 18 px на строку (Гипотеза, в игре не мерили)


def help_lines(body, width=None):
    """Сколько строк займёт текст страницы гайда в окне: консервативная оценка по ширине знака, абзацы по \\n."""
    import textwrap
    cpl = ((width or HELP_WIN_W) - 24) // HELP_CHAR_W
    plain = re.sub(r"§.", "", body).replace("\\n", "\n")
    return sum(max(1, len(textwrap.wrap(par, cpl))) if par else 1 for par in plain.split("\n"))


def side_layout():
    """y-координаты правого блока: заголовок «Быстрый бюджет», пресеты, программы, «Действует сейчас», высота."""
    L = {"head": BODY_Y}
    L["ph"] = L["head"] + SECTION_H + 4
    L["p0"] = L["ph"] + 20
    rows = -(-len(PRESETS) // SIDE_COLS)
    L["gh"] = L["p0"] + SIDE_ROW * rows + 4
    L["g0"] = L["gh"] + 20
    L["fx_head"] = L["g0"] + SIDE_PROG_ROW * len(PROGRAMS) + 4
    L["fx0"] = L["fx_head"] + SECTION_H + 4
    L["height"] = L["fx0"] + FX_ROW * len(FX_LINES) + 4
    return L


def preset_pos(i):
    """x и номер ряда пресета i в сетке правого блока."""
    return SIDE_BTN_X + (i % SIDE_COLS) * (BTN_W + 10), i // SIDE_COLS


def _window_head(w, name, x, y, width, height, moveable=True, orientation=None):
    w("\tcontainerWindowType = {")
    w(f'\t\tname = "{name}"')
    if orientation:
        w(f"\t\torientation = {orientation}")
    w(f"\t\tposition = {{ x = {x} y = {y} }}")
    w(f"\t\tsize = {{ width = {width} height = {height} }}")
    if moveable:
        w("\t\tmoveable = yes")
    w("")
    w("\t\tbackground = {")
    w('\t\t\tname = "Background"')
    w('\t\t\tquadTextureSprite = "GFX_tiled_plain_bg"')
    w("\t\t}")
    w("")


def _row(w, law, y):
    """Строка бюджета: значок, название, стрелки, полоска черновика, доля ВВП, сумма в месяц, у институтов уровень и тренд."""
    lid, up = law["id"], law["id"].upper()
    ty = y + 3
    w("")
    w(f"\t\t# --- {law['title']} ---")
    _icon(w, f"woc_econ_{lid}_icon", f"GFX_woc_ico_{lid}", COL_ICON_X, ty + 2, transparent=True)
    _tb(w, f"woc_econ_{lid}_label", COL_NAME_X, ty + 2, COL_NAME_W, 22, f"WOC_ECON_{up}_TEXT",
        tip=f"WOC_ECON_{up}_TOOLTIP", delayed=f"WOC_ECON_{up}_TOOLTIP_DELAYED")
    _btn(w, f"woc_econ_{lid}_minus", "GFX_woc_arrow_left", COL_ARL_X, ty, tip="WOC_ECON_ARROWS_TOOLTIP")
    _icon(w, f"woc_econ_{lid}_track", "GFX_woc_track", TRACK_X, ty, transparent=True)
    for b in range(BLOCKS):
        _icon(w, f"woc_econ_{lid}_fill_{b}", f"GFX_woc_fill_{lid}",
              TRACK_X + TRACK_PAD + b * BLOCK_W, ty + 1, transparent=True)
    for k in range(ZONES):      # на 51 зоне звук наведения был бы треском, поэтому только звук щелчка
        _btn(w, f"woc_econ_{lid}_z_{k}", "GFX_woc_hit", zone_x(k), ty, tip=f"WOC_ECON_{up}_TOOLTIP", over=None)
    _btn(w, f"woc_econ_{lid}_plus", "GFX_woc_arrow_right", COL_ARR_X, ty, tip="WOC_ECON_ARROWS_TOOLTIP")
    _tb(w, f"woc_econ_{lid}_level", COL_LEVEL_X, ty + 2, COL_LEVEL_W, 22, f"WOC_ECON_{up}_LEVEL_TEXT",
        tip=f"WOC_ECON_{up}_TOOLTIP")
    _tb(w, f"woc_econ_{lid}_money", COL_MONEY_X, ty + 2, COL_MONEY_W, 22, f"WOC_ECON_{up}_MONEY_TEXT",
        tip=f"WOC_ECON_{up}_TOOLTIP")
    if is_inst(law):
        _tb(w, f"woc_econ_{lid}_inst", COL_INST_X, ty + 2, COL_INST_W, 22, f"WOC_ECON_{up}_INST_TEXT",
            tip=f"WOC_ECON_{up}_INST_TOOLTIP")
        _icon(w, f"woc_econ_{lid}_trend", "GFX_woc_trend", COL_TREND_X, ty + 4, transparent=True)
        _btn(w, f"woc_econ_{lid}_trend_hit", "GFX_woc_hit_small", COL_TREND_X, ty + 4,
             tip=f"WOC_ECON_{up}_INST_TOOLTIP", sound=None, over=None)


def _sum_row(w, key, y, icon=None, note=None):
    """Строка без полоски: итог, администрация или проценты по долгу. Название, доля ВВП, сумма в месяц, общая подсказка."""
    up = key.upper()
    tip = f"WOC_ECON_{up}_TOOLTIP"
    if icon:
        _icon(w, f"woc_econ_{key}_icon", f"GFX_woc_ico_{icon}", COL_ICON_X, y + 2, transparent=True)
    _tb(w, f"woc_econ_{key}_label", COL_NAME_X, y + 2, COL_NAME_W, 22, f"WOC_ECON_{up}_TEXT", tip=tip)
    if note:
        _tb(w, f"woc_econ_{key}_note", COL_ARL_X, y + 3, COL_LEVEL_X - COL_ARL_X - 8, 20, f"WOC_ECON_{up}_NOTE", tip=tip,
            font="hoi_16mbs")
    _tb(w, f"woc_econ_{key}_share", COL_LEVEL_X, y + 2, COL_LEVEL_W, 22, f"WOC_ECON_{up}_SHARE", tip=tip)
    _tb(w, f"woc_econ_{key}_money", COL_MONEY_X, y + 2, COL_MONEY_W, 22, f"WOC_ECON_{up}_MONEY", tip=tip)


def _section(w, key, y):
    """Полоса заголовка раздела с подписями столбцов."""
    w("")
    w(f"\t\t# --- Section: {key} ---")
    _icon(w, f"woc_econ_sec_{key}", f"GFX_woc_sec_{key}", 6, y, transparent=True)
    _icon(w, f"woc_econ_sec_{key}_icon", f"GFX_woc_ico_{key}", COL_ICON_X, y + 2, transparent=True)
    _tb(w, f"woc_econ_{key}_head", COL_NAME_X, y + 2, COL_NAME_W, 20, f"WOC_ECON_{key.upper()}_HEAD")
    suffix = "" if key == "income" else "_2"
    _tb(w, f"woc_econ_col_share{suffix}", COL_LEVEL_X, y + 3, COL_LEVEL_W, 20, "WOC_ECON_COL_SHARE",
        tip="WOC_ECON_COL_SHARE_TOOLTIP", font="hoi_16mbs")
    _tb(w, f"woc_econ_col_money{suffix}", COL_MONEY_X, y + 3, COL_MONEY_W, 20, "WOC_ECON_COL_MONEY",
        tip="WOC_ECON_COL_MONEY_TOOLTIP", font="hoi_16mbs")
    if key == "spend":
        _tb(w, "woc_econ_col_inst", COL_INST_X - 2, y + 3, COL_INST_W + 24, 20, "WOC_ECON_COL_INST",
            tip="WOC_ECON_COL_INST_TOOLTIP", font="hoi_16mbs")


def _tile(w, i, tid, light):
    """Плитка с главным числом: значок, название (у плиток со светофором подписи и ключи светофоров), число, строка под ним."""
    x = tile_x(i)
    w("")
    w(f"\t\t# --- Tile: {tid} ---")
    _icon(w, f"woc_econ_tile_{tid}_bg", "GFX_woc_tile", x, TILE_Y, transparent=True)
    _icon(w, f"woc_econ_tile_{tid}_icon", f"GFX_woc_ico_{tid}", x + 8, TILE_Y + 4, transparent=True)
    if light:
        up = light.upper()
        label, key = f"woc_econ_light_{light}_label", f"WOC_ECON_LIGHT_{up}_TEXT"
        tip = f"WOC_ECON_LIGHT_{up}_TOOLTIP"
        _icon(w, f"woc_econ_light_{light}", "GFX_woc_light", x + TILE_W - LIGHT_SIZE - 8, TILE_Y + 8, transparent=True)
    else:
        label, key = f"woc_econ_tile_{tid}_label", f"WOC_ECON_{tid.upper()}_TEXT"
        tip = f"WOC_ECON_{tid.upper()}_TOOLTIP"
    _tb(w, label, x + 30, TILE_Y + 5, TILE_W - 30 - LIGHT_SIZE - 14, 17, key, tip=tip, font="hoi_16mbs")
    _tb(w, f"woc_econ_tile_{tid}_value", x + 8, TILE_Y + 22, TILE_W - 16, 20, f"WOC_ECON_TILE_{tid.upper()}_VALUE",
        tip=tip, font="hoi_20b")
    _tb(w, f"woc_econ_tile_{tid}_sub", x + 8, TILE_Y + 42, TILE_W - 16, 16, f"WOC_ECON_TILE_{tid.upper()}_SUB",
        tip=tip, font="hoi_16mbs")


def gen_gui():
    o = []
    w = o.append
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# WOC economy GUI, version 14: ONE movable window (title, five tiles, income and spending lists with icons, buttons,")
    w("# Quick budget and the effects in force), an opener button next to the map modes (lower right) and a guide of three")
    w("# movable windows.")
    w("# Level bars edit a DRAFT: a click anywhere on the bar sets the draft level in %d%% steps (%d transparent %d px" % (ZONE_PCT, ZONES, ZONE_W))
    w("# buttons); the fill is 20 icons whose frame comes from variables (properties in the scripted GUI).")
    w("# Each row shows the REAL numbers of the draft: the share of GDP and the money per month (variables woc_econ_pv_*).")
    w("# Apply makes the draft the target; levels in force move toward it 5 points per month.")
    w("# Frames come in pairs (two sprite frames per state, the variable holds 2s+1), so the picture is the same")
    w("# whether the engine counts frames from 0 or from 1.")
    w("# Wired in common/scripted_guis/woc_economy_scripted_gui.txt; the texts in square brackets (Get...) are in")
    w("# common/scripted_localisation/woc_economy_scripted_loc.txt.")
    w("")
    w("guiTypes = {")
    w("")
    # --- кнопка открытия у режимов карты
    w("\t# Opener: a small button at the lower right, left of the map modes column (position is a guess, see OPEN_X/OPEN_Y).")
    w("\tcontainerWindowType = {")
    w('\t\tname = "woc_economy_open"')
    w("\t\torientation = lower_right")
    w(f"\t\tposition = {{ x = {OPEN_X} y = {OPEN_Y} }}")
    w(f"\t\tsize = {{ width = {OPEN_W} height = {OPEN_H} }}")
    w("")
    _btn(w, "woc_econ_open", "GFX_woc_open", 0, 0, tip="WOC_ECON_OPEN_TOOLTIP")
    w("\t}")
    w("")
    L = panel_layout()
    _window_head(w, "woc_economy_panel", HEAD_X, HEAD_Y, TOTAL_W, L["height"], moveable=True)
    w("\t\t# --- Title bar: name, lock status, ?, close ---")
    _icon(w, "woc_econ_title_bg", "GFX_woc_title", 6, 4, transparent=True)
    _icon(w, "woc_econ_title_icon", "GFX_woc_ico_budget", 14, 10, transparent=True)
    _tb(w, "woc_econ_bar_text", 40, 8, 330, 24, "WOC_ECON_BAR_TEXT",
        tip="WOC_ECON_BAR_TOOLTIP", delayed="WOC_ECON_BAR_TOOLTIP_DELAYED", font="hoi_24header")
    _tb(w, "woc_econ_status", HELP_X - STATUS_W - 12, 10, STATUS_W, 22, "WOC_ECON_STATUS_TEXT", fmt="right",
        tip="WOC_ECON_STATUS_TOOLTIP")
    _btn(w, "woc_econ_help", "GFX_woc_help", HELP_X, 8, tip="WOC_ECON_HELP_TOOLTIP")
    _btn(w, "woc_econ_close", "GFX_woc_close", TOTAL_W - HELP_SIZE - 14, 8, tip="WOC_ECON_CLOSE_TOOLTIP",
         sound="click_close")
    for i, (tid, light) in enumerate(TILES):
        _tile(w, i, tid, light)
    # разделы и строки
    income = [law for law in LAWS if law["kind"] == "income"]
    expense = [law for law in LAWS if law["kind"] == "expense"]
    _section(w, "income", L["income_head"])
    for law in income:
        _row(w, law, row_y(law, L))
    w("")
    _sum_row(w, "inc_total", L["income_total"])
    _section(w, "spend", L["spend_head"])
    for law in expense:
        _row(w, law, row_y(law, L))
    w("")
    w("\t\t# --- Administration (fixed) and interest on debt, then the total ---")
    _sum_row(w, "admin", L["admin"], icon="admin", note=True)
    _sum_row(w, "interest", L["interest"], icon="interest", note=True)
    _sum_row(w, "spend_total", L["spend_total"])
    w("")
    w("\t\t# --- The draft: balance and growth it gives, and whether it is applied ---")
    _tb(w, "woc_econ_totals", COL_ICON_X, L["totals"] + 2, PANEL_W - 20, 22, "WOC_ECON_TOTALS_TEXT",
        tip="WOC_ECON_TOTALS_TOOLTIP")
    w("")
    w("\t\t# --- Apply, reset, print money and the policy rate ---")
    _btn(w, "woc_econ_apply", "GFX_woc_btn_apply", APPLY_X, L["rate"], tip="WOC_ECON_APPLY_TOOLTIP",
         text="WOC_ECON_APPLY_TEXT", font="hoi_16mbs", sound="click_ok")
    _icon(w, "woc_econ_apply_icon", "GFX_woc_ico_apply", APPLY_X + 8, L["rate"] + 5, transparent=True)
    _btn(w, "woc_econ_reset", "GFX_woc_btn_reset", RESET_X, L["rate"], tip="WOC_ECON_RESET_TOOLTIP",
         text="WOC_ECON_RESET_TEXT", font="hoi_16mbs")
    _btn(w, "woc_econ_print", "GFX_woc_btn_print", PRINT_X, L["rate"], tip="WOC_ECON_PRINT_TOOLTIP",
         text="WOC_ECON_PRINT_TEXT", font="hoi_16mbs")
    _icon(w, "woc_econ_print_icon", "GFX_woc_ico_print", PRINT_X + 6, L["rate"] + 5, transparent=True)
    _tb(w, "woc_econ_rate_label", RATE_X0, L["rate"] + 5, 90, 22, "WOC_ECON_RATE_LABEL", tip="WOC_ECON_RATE_TOOLTIP")
    _btn(w, "woc_econ_rate_minus", "GFX_woc_arrow_left", RATE_X0 + 94, L["rate"] + 3, tip="WOC_ECON_RATE_ARROWS_TOOLTIP")
    _tb(w, "woc_econ_rate_value", RATE_X0 + 118, L["rate"] + 5, 56, 22, "WOC_ECON_RATE_VALUE", fmt="center",
        tip="WOC_ECON_RATE_TOOLTIP")
    _btn(w, "woc_econ_rate_plus", "GFX_woc_arrow_right", RATE_X0 + 176, L["rate"] + 3, tip="WOC_ECON_RATE_ARROWS_TOOLTIP")
    w("")
    w("\t\t# --- Autopilot: a check box (frame variable woc_econ_autof_<id>), a label and a transparent button on top that takes the click ---")
    for i, (aid, _) in enumerate(AUTOS):
        x = AUTO_X0 + i * AUTO_STEP
        up = aid.upper()
        _icon(w, f"woc_econ_auto_{aid}_box", "GFX_woc_check", x, L["auto"] + 2, transparent=True)
        _tb(w, f"woc_econ_auto_{aid}_label", x + CHECK_SIZE + 6, L["auto"] + 2, AUTO_HIT_W - CHECK_SIZE - 8, 22,
            f"WOC_ECON_AUTO_{up}_TEXT", font="hoi_16mbs")
        _btn(w, f"woc_econ_auto_{aid}", "GFX_woc_hit_wide", x, L["auto"], tip=f"WOC_ECON_AUTO_{up}_TOOLTIP",
             sound="click_checkbox")
    # правый блок окна: пресеты, программы, действующие эффекты
    S = side_layout()
    w("")
    w("\t\t# --- Quick budget: presets (they fill the draft) and programs (paid from the treasury) ---")
    _icon(w, "woc_econ_sec_side", "GFX_woc_sec_side", SIDE_X0 + 2, S["head"], transparent=True)
    _tb(w, "woc_econ_side_title", SIDE_X0 + 12, S["head"] + 2, 220, 20, "WOC_ECON_SIDE_TITLE", tip="WOC_ECON_SIDE_TOOLTIP")
    _tb(w, "woc_econ_presets_head", SIDE_BTN_X, S["ph"], SIDE_W - 24, 20, "WOC_ECON_PRESETS_HEAD",
        tip="WOC_ECON_PRESETS_HEAD_TOOLTIP", font="hoi_16mbs")
    for i, p in enumerate(PRESETS):
        px, row = preset_pos(i)
        up = p["id"].upper()
        _btn(w, f"woc_econ_preset_{p['id']}", "GFX_woc_btn", px, S["p0"] + SIDE_ROW * row,
             tip=f"WOC_ECON_PRESET_{up}_TOOLTIP", text=f"WOC_ECON_PRESET_{up}_TEXT", font="hoi_16mbs")
    w("")
    w("\t\t# --- Programs: bought from the treasury, the light shows the status (frame from woc_econ_pl_<id>) ---")
    _tb(w, "woc_econ_progs_head", SIDE_BTN_X, S["gh"], SIDE_W - 24, 20, "WOC_ECON_PROGS_HEAD",
        tip="WOC_ECON_PROGS_HEAD_TOOLTIP", font="hoi_16mbs")
    for i, pr in enumerate(PROGRAMS):
        y = S["g0"] + SIDE_PROG_ROW * i
        up = pr["id"].upper()
        _btn(w, f"woc_econ_prog_{pr['id']}", "GFX_woc_btn_prog", SIDE_BTN_X, y, tip=f"WOC_ECON_PROG_{up}_TOOLTIP",
             text=f"WOC_ECON_PROG_{up}_TEXT", font="hoi_16mbs")
        _icon(w, f"woc_econ_prog_{pr['id']}_icon", f"GFX_woc_ico_{pr['id']}", SIDE_BTN_X + 6, y + 4, transparent=True)
        _icon(w, f"woc_econ_pl_{pr['id']}_light", "GFX_woc_light", SIDE_PROG_LIGHT_X, y + 6, transparent=True)
        _tb(w, f"woc_econ_prog_{pr['id']}_info", SIDE_PROG_INFO_X, y + 4, TOTAL_W - SIDE_PROG_INFO_X - 6, 20,
            f"WOC_ECON_PROG_{up}_INFO", tip=f"WOC_ECON_PROG_{up}_TOOLTIP", font="hoi_16mbs")
    w("")
    w("\t\t# --- In force now: one line per modifier, the tooltip says where it comes from ---")
    _icon(w, "woc_econ_sec_fx", "GFX_woc_sec_side", SIDE_X0 + 2, S["fx_head"], transparent=True)
    _tb(w, "woc_econ_effects", SIDE_X0 + 12, S["fx_head"] + 2, 240, 20, "WOC_ECON_EFFECTS_TEXT",
        tip="WOC_ECON_EFFECTS_TOOLTIP", delayed="WOC_ECON_EFFECTS_TOOLTIP_DELAYED")
    for i, (key, _) in enumerate(FX_LINES):
        y = S["fx0"] + FX_ROW * i
        up = key.upper()
        _tb(w, f"woc_econ_fx_{key}_name", SIDE_BTN_X, y, FX_VALUE_X - SIDE_BTN_X - 4, 20, f"WOC_ECON_FX_{up}_TEXT",
            tip=f"WOC_ECON_FX_{up}_TOOLTIP", font="hoi_16mbs")
        _tb(w, f"woc_econ_fx_{key}_value", FX_VALUE_X, y, TOTAL_W - FX_VALUE_X - 12, 20, f"WOC_ECON_FX_{up}_VALUE",
            fmt="right", tip=f"WOC_ECON_FX_{up}_TOOLTIP", font="hoi_16mbs")
    w("\t}")
    # гайд «?»: три страницы, три отдельных окна по центру экрана (видимость задаётся флагами страны woc_econ_help_<n>)
    for n in range(1, HELP_PAGES + 1):
        w("")
        _window_head(w, f"woc_economy_help_{n}", -HELP_WIN_W // 2, -HELP_WIN_H // 2, HELP_WIN_W, HELP_WIN_H,
                     moveable=True, orientation="center")
        _tb(w, f"woc_econ_help_{n}_title", 12, 8, HELP_WIN_W - 24, 24, f"WOC_ECON_HELP_{n}_TITLE")
        _tb(w, f"woc_econ_help_{n}_text", 12, 38, HELP_WIN_W - 24, HELP_BTN_Y - 46, f"WOC_ECON_HELP_{n}_TEXT",
            font="hoi_16mbs")
        if n > 1:
            _btn(w, f"woc_econ_help_{n}_back", "GFX_woc_btn", 12, HELP_BTN_Y, text="WOC_ECON_HELP_BACK",
                 font="hoi_16mbs")
        if n < HELP_PAGES:
            _btn(w, f"woc_econ_help_{n}_next", "GFX_woc_btn", 12 + BTN_W + BTN_GAP, HELP_BTN_Y,
                 text="WOC_ECON_HELP_NEXT", font="hoi_16mbs")
        _btn(w, f"woc_econ_help_{n}_close", "GFX_woc_btn", HELP_WIN_W - BTN_W - 12, HELP_BTN_Y,
             text="WOC_ECON_HELP_CLOSE", font="hoi_16mbs", sound="click_close")
        w("\t}")
    w("}")
    return "\n".join(o) + "\n"


# ---------------------------------------------------------------- scripted gui

def _clear_help_flags(w, indent):
    for n in range(1, HELP_PAGES + 1):
        w(f"{indent}clr_country_flag = woc_econ_help_{n}")


def gen_scripted_gui():
    o = []
    w = o.append
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# WOC economy GUI wiring. Windows are defined in interface/woc_economy.gui.")
    w("# Element name + _click = click handler; _shift_click and _control_click = with that key held.")
    w("# Bar button z_k sets the DRAFT of the law to 2k percent; fill_b takes its frame from woc_econ_fr_<law>_<b> (1..11, odd).")
    w("# Autopilot: the transparent button auto_<id> over the check box flips woc_econ_auto_<id> (0/1) and the frame variable woc_econ_autof_<id> (1 or 3).")
    w("# Institution rows show the trend icon, frame from woc_econ_tr_<id> (1 flat, 3 up, 5 down).")
    w("# Version 11: the opener button (woc_economy_open, lower right next to the map modes) toggles the country flag woc_econ_panel_open;")
    w("# the one movable window woc_economy_panel is visible while the flag stands (its close button clears it). The ? button sets")
    w("# woc_econ_help_1 (or clears all three); each guide page is its own movable window in the middle of the screen.")
    w("scripted_gui = {")
    w("")
    w("\t# Opener (always visible, does not depend on variables). Click: set up the window data and flip the flag.")
    w("\twoc_economy_open = {")
    w("\t\tcontext_type = player_context")
    w('\t\twindow_name = "woc_economy_open"')
    w("\t\tdirty = global.woc_econ_ui")
    w("")
    w("\t\tvisible = {")
    w("\t\t\talways = yes")
    w("\t\t}")
    w("")
    w("\t\teffects = {")
    w("\t\t\twoc_econ_open_click = {")
    w("\t\t\t\tROOT = {")
    w("\t\t\t\t\twoc_econ_init = yes")
    w("\t\t\t\t\twoc_econ_fill_all = yes")
    w("\t\t\t\t\twoc_econ_calc_pv = yes")
    w("\t\t\t\t\tif = {")
    w("\t\t\t\t\t\tlimit = { has_country_flag = woc_econ_panel_open }")
    w("\t\t\t\t\t\tclr_country_flag = woc_econ_panel_open")
    _clear_help_flags(w, "\t\t\t\t\t\t")
    w("\t\t\t\t\t}")
    w("\t\t\t\t\telse = {")
    w("\t\t\t\t\t\tset_country_flag = woc_econ_panel_open")
    w("\t\t\t\t\t}")
    w("\t\t\t\t\twoc_econ_ui_dirty = yes")
    w("\t\t\t\t}")
    w("\t\t\t}")
    w("\t\t}")
    w("\t}")
    w("")
    w("\t# The window: header, draft bars, apply/reset, policy rate, print money, autopilot; on the right presets (fill the draft)")
    w("\t# and programs (bought from the treasury, light frame = status).")
    w("\twoc_economy_panel = {")
    w("\t\tcontext_type = player_context")
    w('\t\twindow_name = "woc_economy_panel"')
    w("\t\tdirty = global.woc_econ_ui")
    w("")
    w("\t\tvisible = {")
    w("\t\t\tROOT = {")
    w(f"\t\t\t\thas_variable = woc_econ_tgt_{LAWS[-1]['id']}")
    w("\t\t\t\thas_country_flag = woc_econ_panel_open")
    w("\t\t\t}")
    w("\t\t}")
    w("")
    w("\t\tproperties = {")
    for pr in PROGRAMS:
        w(f"\t\t\twoc_econ_pl_{pr['id']}_light = {{")
        w(f"\t\t\t\tframe = woc_econ_pl_{pr['id']}")
        w("\t\t\t}")
    for law in LAWS:
        lid = law["id"]
        for b in range(BLOCKS):
            w(f"\t\t\twoc_econ_{lid}_fill_{b} = {{")
            w(f"\t\t\t\tframe = woc_econ_fr_{lid}_{b}")
            w("\t\t\t}")
    for law in inst_laws():
        w(f"\t\t\twoc_econ_{law['id']}_trend = {{")
        w(f"\t\t\t\tframe = woc_econ_tr_{law['id']}")
        w("\t\t\t}")
    for aid, _ in AUTOS:
        w(f"\t\t\twoc_econ_auto_{aid}_box = {{")
        w(f"\t\t\t\tframe = woc_econ_autof_{aid}")
        w("\t\t\t}")
    for lid, _ in LIGHTS:
        w(f"\t\t\twoc_econ_light_{lid} = {{")
        w(f"\t\t\t\tframe = woc_econ_lt_{lid}")
        w("\t\t\t}")
    w("\t\t}")
    w("")
    w("\t\teffects = {")
    # close button: hides the window and the guide pages
    w("\t\t\twoc_econ_close_click = {")
    w("\t\t\t\tROOT = {")
    w("\t\t\t\t\tclr_country_flag = woc_econ_panel_open")
    _clear_help_flags(w, "\t\t\t\t\t")
    w("\t\t\t\t\twoc_econ_ui_dirty = yes")
    w("\t\t\t\t}")
    w("\t\t\t}")
    # ? button: opens page 1 of the guide, or closes the guide if any page is open
    w("\t\t\twoc_econ_help_click = {")
    w("\t\t\t\tROOT = {")
    w("\t\t\t\t\tif = {")
    w("\t\t\t\t\t\tlimit = {")
    w("\t\t\t\t\t\t\tOR = {")
    for n in range(1, HELP_PAGES + 1):
        w(f"\t\t\t\t\t\t\t\thas_country_flag = woc_econ_help_{n}")
    w("\t\t\t\t\t\t\t}")
    w("\t\t\t\t\t\t}")
    _clear_help_flags(w, "\t\t\t\t\t\t")
    w("\t\t\t\t\t}")
    w("\t\t\t\t\telse = {")
    w("\t\t\t\t\t\tset_country_flag = woc_econ_help_1")
    w("\t\t\t\t\t}")
    w("\t\t\t\t\twoc_econ_ui_dirty = yes")
    w("\t\t\t\t}")
    w("\t\t\t}")
    for law in LAWS:
        lid = law["id"]
        for k in range(ZONES):
            w(f"\t\t\twoc_econ_{lid}_z_{k}_click = {{")
            w("\t\t\t\tROOT = {")
            w(f"\t\t\t\t\tset_temp_variable = {{ woc_econ_value = {k * ZONE_PCT} }}")
            w(f"\t\t\t\t\twoc_econ_set_{lid} = yes")
            w("\t\t\t\t}")
            w("\t\t\t}")
        for name, sign in (("minus", -1), ("plus", 1)):
            for mod, amount in (("", 1), ("_shift", 5), ("_control", 10)):
                w(f"\t\t\twoc_econ_{lid}_{name}{mod}_click = {{")
                w("\t\t\t\tROOT = {")
                w(f"\t\t\t\t\tset_temp_variable = {{ woc_econ_step = {sign * amount} }}")
                w(f"\t\t\t\t\twoc_econ_step_{lid} = yes")
                w("\t\t\t\t}")
                w("\t\t\t}")
    for name, sign in (("minus", -1), ("plus", 1)):
        w(f"\t\t\twoc_econ_rate_{name}_click = {{")
        w("\t\t\t\tROOT = {")
        w(f"\t\t\t\t\tset_temp_variable = {{ woc_econ_step = {sign} }}")
        w("\t\t\t\t\twoc_econ_rate_step = yes")
        w("\t\t\t\t}")
        w("\t\t\t}")
    for aid, _ in AUTOS:
        w(f"\t\t\twoc_econ_auto_{aid}_click = {{")
        w("\t\t\t\tROOT = {")
        w("\t\t\t\t\tif = {")
        w(f"\t\t\t\t\t\tlimit = {{ check_variable = {{ woc_econ_auto_{aid} = 0 }} }}")
        w(f"\t\t\t\t\t\tset_variable = {{ var = woc_econ_auto_{aid} value = 1 }}")
        w(f"\t\t\t\t\t\tset_variable = {{ var = woc_econ_autof_{aid} value = {frame_value(1)} }}")
        w("\t\t\t\t\t}")
        w("\t\t\t\t\telse = {")
        w(f"\t\t\t\t\t\tset_variable = {{ var = woc_econ_auto_{aid} value = 0 }}")
        w(f"\t\t\t\t\t\tset_variable = {{ var = woc_econ_autof_{aid} value = {frame_value(0)} }}")
        w("\t\t\t\t\t}")
        w("\t\t\t\t\twoc_econ_ui_dirty = yes")
        w("\t\t\t\t}")
        w("\t\t\t}")
    for name, eff in (("apply", "woc_econ_apply"), ("reset", "woc_econ_reset_draft"), ("print", "woc_econ_print")):
        w(f"\t\t\twoc_econ_{name}_click = {{")
        w(f"\t\t\t\tROOT = {{ {eff} = yes }}")
        w("\t\t\t}")
    for p in PRESETS:
        w(f"\t\t\twoc_econ_preset_{p['id']}_click = {{")
        w(f"\t\t\t\tROOT = {{ woc_econ_preset_{p['id']} = yes }}")
        w("\t\t\t}")
    for pr in PROGRAMS:
        w(f"\t\t\twoc_econ_prog_{pr['id']}_click = {{")
        w(f"\t\t\t\tROOT = {{ woc_econ_prog_buy_{pr['id']} = yes }}")
        w("\t\t\t}")
    w("\t\t}")
    w("\t}")
    w("")
    # гайд: страница n видна, пока стоит флаг woc_econ_help_n и открыта панель
    for n in range(1, HELP_PAGES + 1):
        w("")
        w(f"\t# Guide page {n} of {HELP_PAGES}.")
        w(f"\twoc_economy_help_{n} = {{")
        w("\t\tcontext_type = player_context")
        w(f'\t\twindow_name = "woc_economy_help_{n}"')
        w("\t\tdirty = global.woc_econ_ui")
        w("")
        w("\t\tvisible = {")
        w("\t\t\tROOT = {")
        w(f"\t\t\t\thas_country_flag = woc_econ_help_{n}")
        w("\t\t\t\thas_country_flag = woc_econ_panel_open")
        w("\t\t\t}")
        w("\t\t}")
        w("")
        w("\t\teffects = {")
        if n > 1:
            w(f"\t\t\twoc_econ_help_{n}_back_click = {{")
            w("\t\t\t\tROOT = {")
            w(f"\t\t\t\t\tclr_country_flag = woc_econ_help_{n}")
            w(f"\t\t\t\t\tset_country_flag = woc_econ_help_{n - 1}")
            w("\t\t\t\t}")
            w("\t\t\t}")
        if n < HELP_PAGES:
            w(f"\t\t\twoc_econ_help_{n}_next_click = {{")
            w("\t\t\t\tROOT = {")
            w(f"\t\t\t\t\tclr_country_flag = woc_econ_help_{n}")
            w(f"\t\t\t\t\tset_country_flag = woc_econ_help_{n + 1}")
            w("\t\t\t\t}")
            w("\t\t\t}")
        w(f"\t\t\twoc_econ_help_{n}_close_click = {{")
        w("\t\t\t\tROOT = {")
        _clear_help_flags(w, "\t\t\t\t\t")
        w("\t\t\t\t}")
        w("\t\t\t}")
        w("\t\t}")
        w("\t}")
    w("}")
    return "\n".join(o) + "\n"


# ---------------------------------------------------------------- law effects

def gen_law_effects():
    o = []
    w = o.append
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# Per-law effects. Variables per law: woc_econ_tgt_<law> (draft, edited by the bars), woc_econ_goal_<law>")
    w("# (applied target), woc_econ_pct_<law> (level in force, moves toward the goal).")
    w("# set (temp woc_econ_value 0..100) and step (temp woc_econ_step) change the DRAFT only.")
    w("# Fill variables woc_econ_fr_<law>_<block> (odd, 1..11 = 2s+1, two sprite frames per state) exist for human players only: UI data.")
    w("")
    for law in LAWS:
        lid = law["id"]
        for name, op in (("set", "set_variable = { var = woc_econ_tgt_%s value = woc_econ_value }" % lid),
                         ("step", "add_to_variable = { woc_econ_tgt_%s = woc_econ_step }" % lid)):
            w(f"woc_econ_{name}_{lid} = {{")
            w(f"\t{op}")
            w(f"\tclamp_variable = {{ var = woc_econ_tgt_{lid} min = 0 max = 100 }}")
            w("\twoc_econ_calc_pv = yes")
            w(f"\twoc_econ_fill_{lid} = yes")
            w("\twoc_econ_ui_dirty = yes")
            w("}")
            w("")
        w(f"woc_econ_fill_{lid} = {{")
        w("\tif = {")
        w("\t\tlimit = { is_ai = no }")
        # состояние блока b: s = clamp(tgt - 5b, 0, 5); переменная кадра = 2s+1 = clamp(2*tgt - 10b + 1, 1, 11)
        for b in range(BLOCKS):
            v = f"woc_econ_fr_{lid}_{b}"
            w(f"\t\tset_variable = {{ var = {v} value = woc_econ_tgt_{lid} }}")
            w(f"\t\tmultiply_variable = {{ {v} = 2 }}")
            w(f"\t\tadd_to_variable = {{ {v} = 1 }}")
            if b:
                w(f"\t\tsubtract_from_variable = {{ {v} = {2 * b * BLOCK_PCT} }}")
            w(f"\t\tclamp_variable = {{ var = {v} min = {frame_value(0)} max = {frame_value(FILL_STATES - 1)} }}")
        w("\t}")
        w("}")
        w("")
    w("woc_econ_fill_all = {")
    for law in LAWS:
        w(f"\twoc_econ_fill_{law['id']} = yes")
    w("}")
    w("")
    w("# Apply the draft: it becomes the goal, then changes are locked for %d months (Budget Day unlocks)." % LOCK_MONTHS)
    w("# Does nothing while locked or when the draft equals the goal (no cooldown wasted).")
    w("woc_econ_apply = {")
    w("\tif = {")
    w("\t\tlimit = {")
    w("\t\t\tcheck_variable = { woc_econ_apply_cd < 1 }")
    w("\t\t\tOR = {")
    for law in LAWS:
        lid = law["id"]
        w(f"\t\t\t\tcheck_variable = {{ woc_econ_tgt_{lid} > woc_econ_goal_{lid} }}")
        w(f"\t\t\t\tcheck_variable = {{ woc_econ_tgt_{lid} < woc_econ_goal_{lid} }}")
    w("\t\t\t}")
    w("\t\t}")
    for law in LAWS:
        lid = law["id"]
        w(f"\t\tset_variable = {{ var = woc_econ_goal_{lid} value = woc_econ_tgt_{lid} }}")
    w(f"\t\tset_variable = {{ var = woc_econ_apply_cd value = {LOCK_MONTHS} }}")
    w("\t\twoc_econ_ui_dirty = yes")
    w("\t}")
    w("}")
    w("")
    w("# Reset the draft to the applied goal.")
    w("woc_econ_reset_draft = {")
    for law in LAWS:
        lid = law["id"]
        w(f"\tset_variable = {{ var = woc_econ_tgt_{lid} value = woc_econ_goal_{lid} }}")
    w("\twoc_econ_fill_all = yes")
    w("\twoc_econ_calc_pv = yes")
    w("\twoc_econ_ui_dirty = yes")
    w("}")
    w("")
    w("# Monthly inertia: the level in force moves toward the goal by at most %d points." % INERTIA)
    w("# Human countries move every month; everyone else once per quarter with a %d-fold step (same speed)." % QUARTER_MONTHS)
    w("# The quarterly one (non-players) moves only the core laws: the others are player-only and stay at 50%.")
    for name, step, laws in (("woc_econ_inertia", INERTIA, LAWS), ("woc_econ_inertia_q", INERTIA * QUARTER_MONTHS, core_laws())):
        w(f"{name} = {{")
        for law in laws:
            lid = law["id"]
            w(f"\tset_temp_variable = {{ t_i = woc_econ_goal_{lid} }}")
            w(f"\tsubtract_from_temp_variable = {{ t_i = woc_econ_pct_{lid} }}")
            w(f"\tclamp_temp_variable = {{ var = t_i min = -{step} max = {step} }}")
            w(f"\tadd_to_variable = {{ woc_econ_pct_{lid} = t_i }}")
        w("}")
        w("")
    return "\n".join(o) + "\n"


# ---------------------------------------------------------------- институты (версия 10)

def _inst_target(w, iid, lvl_var):
    """Целевой запас в temp t_T: E + (уровень - 50) * INST_SLOPE, в пределах 0..INST_MAX и не выше потолка woc_econ_cap."""
    w(f"\tset_temp_variable = {{ t_T = {lvl_var} }}")
    w("\tsubtract_from_temp_variable = { t_T = 50 }")
    w(f"\tmultiply_temp_variable = {{ t_T = {INST_SLOPE} }}")
    w(f"\tadd_to_temp_variable = {{ t_T = woc_econ_e_{iid} }}")
    w(f"\tclamp_temp_variable = {{ var = t_T min = 0 max = {INST_MAX} }}")
    w("\tif = {")
    w("\t\tlimit = { check_variable = { t_T > woc_econ_cap } }")
    w("\t\tset_temp_variable = { t_T = woc_econ_cap }")
    w("\t}")


def _inst_eff(w, dst, src, iid):
    """Уровень для эффектов (0..100): 50 + (src - E) / INST_SLOPE. При запасе E уровень 50, эффект бюджета нулевой."""
    w(f"\tset_variable = {{ var = {dst} value = {src} }}")
    w(f"\tsubtract_from_variable = {{ {dst} = woc_econ_e_{iid} }}")
    w(f"\tdivide_variable = {{ {dst} = {INST_SLOPE} }}")
    w(f"\tadd_to_variable = {{ {dst} = 50 }}")
    w(f"\tclamp_variable = {{ var = {dst} min = 0 max = 100 }}")


def gen_inst_effects():
    o = []
    w = o.append
    ids = [law["id"] for law in inst_laws()]
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# Institutions (version 10): %s. Each has a stock woc_econ_stk_<id> 0..%d (levels of %d), an expected stock woc_econ_e_<id>" %
      (", ".join(ids), INST_MAX, INST_LEVEL))
    w("# (the country starts with it), a target stock woc_econ_tstk_<id>, the level for effects woc_econ_eff_<id> (0..100, 50 at the")
    w("# expected stock), the displayed level woc_econ_il_<id> (0..5) and the trend icon frame woc_econ_tr_<id> (2s+1: flat, up, down).")
    w("# One cap woc_econ_cap (administrative capacity) limits all of them.")
    w("# Target stock = E + (budget level in force - 50) * %d, within 0..%d and not above the cap. A human country moves its stock" %
      (INST_SLOPE, INST_MAX))
    w("# toward the target by at most +%d / -%d points a month. Other countries keep the stock until a focus or decision changes it" %
      (INST_UP, INST_DOWN))
    w("# (woc_econ_inst_add_<id>); they create the variables only then. Numbers are placeholders (Hypothesis), not checked in game.")
    w("")
    w("# Seed: expected stock and cap by development tier (Hypothesis, tag lists), stock = expected stock.")
    w("woc_econ_inst_init = {")
    w("\tif = {")
    w("\t\tlimit = { NOT = { has_variable = woc_econ_cap } }")
    tiers = INST_TIERS + [INST_DEFAULT]
    for i, tier in enumerate(tiers):
        last = i == len(tiers) - 1
        pad = "\t\t"
        if last:
            w(f"{pad}else = {{")
        else:
            w(f"{pad}{'if' if i == 0 else 'else_if'} = {{")
            w(f"{pad}\tlimit = {{")
            w(f"{pad}\t\tOR = {{")
            for tag in tier["tags"]:
                w(f"{pad}\t\t\toriginal_tag = {tag}")
            w(f"{pad}\t\t}}")
            w(f"{pad}\t}}")
        w(f"{pad}\t# tier {tier['id']}: expected stock {tier['e']}, cap {tier['cap']}")
        w(f"{pad}\tset_variable = {{ var = woc_econ_cap value = {tier['cap']} }}")
        for iid in ids:
            w(f"{pad}\tset_variable = {{ var = woc_econ_e_{iid} value = {tier['e']} }}")
        w(f"{pad}}}")
    for iid in ids:
        w(f"\t\tset_variable = {{ var = woc_econ_stk_{iid} value = woc_econ_e_{iid} }}")
        w(f"\t\twoc_econ_inst_derive_{iid} = yes")
    w("\t}")
    w("}")
    w("")
    for law in inst_laws():
        iid = law["id"]
        w(f"# {law['title']}: target stock from the level in force, then the derived values (level, effect level, trend).")
        w(f"woc_econ_inst_derive_{iid} = {{")
        _inst_target(w, iid, f"woc_econ_pct_{iid}")
        w(f"\tset_variable = {{ var = woc_econ_tstk_{iid} value = t_T }}")
        _inst_eff(w, f"woc_econ_eff_{iid}", f"woc_econ_stk_{iid}", iid)
        w(f"\tset_variable = {{ var = woc_econ_il_{iid} value = 0 }}")
        for k in range(1, INST_MAX // INST_LEVEL + 1):
            w("\tif = {")
            w(f"\t\tlimit = {{ NOT = {{ check_variable = {{ woc_econ_stk_{iid} < {k * INST_LEVEL} }} }} }}")
            w(f"\t\tset_variable = {{ var = woc_econ_il_{iid} value = {k} }}")
            w("\t}")
        w(f"\tset_variable = {{ var = woc_econ_tr_{iid} value = {frame_value(TREND_FLAT)} }}")
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ t_T > woc_econ_stk_{iid} }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_tr_{iid} value = {frame_value(TREND_UP)} }}")
        w("\t}")
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ t_T < woc_econ_stk_{iid} }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_tr_{iid} value = {frame_value(TREND_DOWN)} }}")
        w("\t}")
        w("}")
        w("")
        w(f"# Preview of {law['title']}: the effect level at the stock the DRAFT would reach in the long run (not above the cap).")
        w(f"woc_econ_inst_preview_{iid} = {{")
        _inst_target(w, iid, f"woc_econ_tgt_{iid}")
        _inst_eff(w, f"woc_econ_effp_{iid}", "t_T", iid)
        w("}")
        w("")
        w(f"# Monthly (human countries): the stock moves toward the target by at most +{INST_UP} / -{INST_DOWN} points.")
        w(f"woc_econ_inst_step_{iid} = {{")
        _inst_target(w, iid, f"woc_econ_pct_{iid}")
        w("\tset_temp_variable = { t_d = t_T }")
        w(f"\tsubtract_from_temp_variable = {{ t_d = woc_econ_stk_{iid} }}")
        w(f"\tclamp_temp_variable = {{ var = t_d min = -{INST_DOWN} max = {INST_UP} }}")
        w(f"\tadd_to_variable = {{ woc_econ_stk_{iid} = t_d }}")
        w(f"\twoc_econ_inst_derive_{iid} = yes")
        w("}")
        w("")
        w(f"# Focuses and decisions: set_temp_variable = {{ woc_econ_value = <points> }} then woc_econ_inst_add_{iid} = yes")
        w(f"# (a typical focus gives about {INST_FOCUS_POINTS} points; negative values take points away). The stock stays within 0..cap.")
        w(f"woc_econ_inst_add_{iid} = {{")
        w("\twoc_econ_init = yes")
        w("\twoc_econ_inst_init = yes")
        w(f"\tadd_to_variable = {{ woc_econ_stk_{iid} = woc_econ_value }}")
        w(f"\tclamp_variable = {{ var = woc_econ_stk_{iid} min = 0 max = {INST_MAX} }}")
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_stk_{iid} > woc_econ_cap }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_stk_{iid} value = woc_econ_cap }}")
        w("\t}")
        w(f"\twoc_econ_inst_derive_{iid} = yes")
        w("\twoc_econ_inst_refresh = yes")
        w("}")
        w("")
    for name, body, doc in (
            ("woc_econ_inst_preview", "preview", "Draft effect levels of all institutions (for the preview of growth)."),
            ("woc_econ_inst_month", "step", "Monthly step of all institutions (human countries).")):
        w(f"# {doc}")
        w(f"{name} = {{")
        for iid in ids:
            w(f"\twoc_econ_inst_{body}_{iid} = yes")
        w("}")
        w("")
    w("# After a change of a stock or the cap: budget lines and modifiers, and the UI of a human country.")
    w("woc_econ_inst_refresh = {")
    w("\twoc_econ_recalc = yes")
    w("\tif = {")
    w("\t\tlimit = { is_ai = no }")
    w("\t\twoc_econ_calc_pv = yes")
    w("\t\twoc_econ_ui_dirty = yes")
    w("\t}")
    w("}")
    w("")
    w("# Administrative capacity: set_temp_variable = { woc_econ_value = <points> } then woc_econ_cap_add = yes.")
    w(f"# A typical focus gives about {INST_CAP_STEP} points. The cap never goes below 0 or above {INST_MAX}; stocks above a lowered cap are cut to it.")
    w("woc_econ_cap_add = {")
    w("\twoc_econ_init = yes")
    w("\twoc_econ_inst_init = yes")
    w("\tadd_to_variable = { woc_econ_cap = woc_econ_value }")
    w(f"\tclamp_variable = {{ var = woc_econ_cap min = 0 max = {INST_MAX} }}")
    for iid in ids:
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_stk_{iid} > woc_econ_cap }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_stk_{iid} value = woc_econ_cap }}")
        w("\t}")
        w(f"\twoc_econ_inst_derive_{iid} = yes")
    w("\twoc_econ_inst_refresh = yes")
    w("}")
    return "\n".join(o) + "\n"


# ---------------------------------------------------------------- calc effects

def _shares(w, level_pfx, share_fn, money_fn, laws=None):
    """Доля ВВП (пункты) и деньги в месяц по каждому закону; temp t_m уже задан."""
    for law in (laws or LAWS):
        lid = law["id"]
        sv, mv = share_fn(lid), money_fn(law)
        w(f"\tset_variable = {{ var = {sv} value = {level_pfx}{lid} }}")
        w(f"\tmultiply_variable = {{ {sv} = {g(law['span'] / 100)} }}")
        if law["base"]:
            w(f"\tadd_to_variable = {{ {sv} = {g(law['base'])} }}")
        w(f"\tset_variable = {{ var = {mv} value = t_m }}")
        w(f"\tmultiply_variable = {{ {mv} = {sv} }}")
        w(f"\tdivide_variable = {{ {mv} = 100 }}")
        if law.get("war"):
            w("\tif = {")
            w("\t\tlimit = { has_war = yes }")
            w(f"\t\tmultiply_variable = {{ {mv} = {g(law['war'])} }}")
            w("\t}")


def _growth_terms(w, lvl, dst, laws):
    """Вклад законов в рост ВВП (пункты в год): (уровень - 50) * |рост|. lvl(law) даёт имя переменной уровня."""
    for law in laws:
        if not law["growth"]:
            continue
        lid = law["id"]
        w(f"\tset_temp_variable = {{ t_g_{lid} = {lvl(law)} }}")
        w(f"\tsubtract_from_temp_variable = {{ t_g_{lid} = 50 }}")
        w(f"\tmultiply_temp_variable = {{ t_g_{lid} = {g(abs(law['growth']))} }}")
        sign = "add_to" if law["growth"] > 0 else "subtract_from"
        w(f"\t{sign}_variable = {{ {dst} = t_g_{lid} }}")


def _growth(w, lvl, dst, laws=None, guarded_inst=False):
    """Рост ВВП в год в пунктах: база + вклад законов + внешняя часть (цикл, инфляция, ставка).
    guarded_inst: облегчённый расчёт ИИ добавляет институты, только если они есть у страны."""
    w(f"\tset_variable = {{ var = {dst} value = {g(GROWTH_BASE)} }}")
    _growth_terms(w, lvl, dst, laws or LAWS)
    if guarded_inst:
        w("\tif = {")
        w("\t\tlimit = { has_variable = woc_econ_cap }")
        o = []
        _growth_terms(o.append, lvl, dst, inst_laws())
        for line in o:
            w("\t" + line)
        w("\t}")
    w(f"\tadd_to_variable = {{ {dst} = woc_econ_g_ext }}")


def line_keys(law):
    """Что даёт строка бюджета: ключи модификаторов и grw, если есть прямой вклад в рост ВВП."""
    return [k for k, _, _ in MODS if k in law["mods"]] + (["grw"] if law["growth"] else [])


OTHER_KEYS = ("stab", "build", "cg")    # к вкладу строк добавляются долг, дефолт и инфляция (см. calc_mods)


def _calc_lines(w):
    """Разбивка эффектов по строкам для подсказок (только игрок, вызывается из calc_pv после calc_mods в recalc)."""
    w("# Where every modifier comes from (human only; the tooltips of the budget rows and of the 'In force now' lines):")
    w("# woc_econ_fx_<law>_<key> is the part of the line at the levels in force, woc_econ_px_<law>_<key> the same with the draft")
    w("# (institutions: once the institution catches up). fx_other_* is what the total holds besides the budget lines.")
    w("woc_econ_calc_lines = {")
    for law in LAWS:
        lid = law["id"]
        draft = f"woc_econ_effp_{lid}" if is_inst(law) else f"woc_econ_tgt_{lid}"
        for key in line_keys(law):
            c = law["growth"] if key == "grw" else law["mods"][key]
            for pfx, src in (("fx", eff_var(law)), ("px", draft)):
                v = f"woc_econ_{pfx}_{lid}_{key}"
                w(f"\tset_variable = {{ var = {v} value = {src} }}")
                w(f"\tsubtract_from_variable = {{ {v} = 50 }}")
                w(f"\tmultiply_variable = {{ {v} = {g(c)} }}")
    for key in OTHER_KEYS:
        v = f"woc_econ_fx_other_{key}"
        w(f"\tset_variable = {{ var = {v} value = woc_econ_m_{key}_pp }}")
        for law in LAWS:
            if key in law["mods"]:
                w(f"\tsubtract_from_variable = {{ {v} = woc_econ_fx_{law['id']}_{key} }}")
    # выпуск заводов: часть от роста ВВП и остальное (программы и предел OUT_CAP)
    w("\tset_variable = { var = woc_econ_fx_growth_out value = woc_econ_growth_year }")
    w(f"\tsubtract_from_variable = {{ woc_econ_fx_growth_out = {g(GROWTH_BASE)} }}")
    w(f"\tmultiply_variable = {{ woc_econ_fx_growth_out = {g(OUT_PER_GROWTH)} }}")
    w("\tset_variable = { var = woc_econ_fx_other_out value = woc_econ_m_out_pp }")
    w("\tsubtract_from_variable = { woc_econ_fx_other_out = woc_econ_fx_growth_out }")
    w("}")
    w("")


def gen_calc_effects():
    o = []
    w = o.append
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# Budget math. Shares of GDP and rates are in percentage points (22 means 22%).")
    w("# calc_base: debt ratio, interest, administration.  calc_cur: budget lines and growth from the levels in force.")
    w("# calc_pv: the same from the DRAFT (human only, for the preview).  calc_mods: modifier variables.")
    w("")
    w("woc_econ_calc_base = {")
    w("\tset_temp_variable = { t_m = woc_econ_gdp }")
    w("\tdivide_temp_variable = { t_m = 12 }")
    w("\tset_variable = { var = woc_econ_debt_ratio value = woc_econ_debt }")
    w("\tdivide_variable = { woc_econ_debt_ratio = woc_econ_gdp }")
    w(f"\tclamp_variable = {{ var = woc_econ_debt_ratio min = 0 max = {DEBT_RATIO_MAX} }}")
    w("\t# interest rate = 4 + 4 * debt ratio + %s * (policy rate - neutral rate), points per year" % g(RATE_INTEREST))
    w("\tset_variable = { var = woc_econ_interest_rate value = woc_econ_debt_ratio }")
    w("\tmultiply_variable = { woc_econ_interest_rate = 4 }")
    w("\tadd_to_variable = { woc_econ_interest_rate = 4 }")
    w("\tset_temp_variable = { t_r = woc_econ_rate }")
    w("\tsubtract_from_temp_variable = { t_r = woc_econ_rate_n }")
    w(f"\tmultiply_temp_variable = {{ t_r = {g(RATE_INTEREST)} }}")
    w("\tadd_to_variable = { woc_econ_interest_rate = t_r }")
    w("\t# after a default the rate is higher for a while")
    w("\tif = {")
    w("\t\tlimit = { check_variable = { woc_econ_default_q > 0 } }")
    w(f"\t\tadd_to_variable = {{ woc_econ_interest_rate = {DEFAULT_INTEREST} }}")
    w("\t}")
    w("\tclamp_variable = { var = woc_econ_interest_rate min = 0.5 max = 40 }")
    w("\t# interest per month = debt * rate / 1200")
    w("\tset_variable = { var = woc_econ_interest value = woc_econ_debt }")
    w("\tmultiply_variable = { woc_econ_interest = woc_econ_interest_rate }")
    w("\tdivide_variable = { woc_econ_interest = 1200 }")
    w("\tset_variable = { var = woc_econ_exp_admin value = t_m }")
    w(f"\tmultiply_variable = {{ woc_econ_exp_admin = {g(ADMIN_PCT / 100)} }}")
    w("\t# amount added to the treasury by one press of Print money (PRINT% of GDP)")
    w("\tset_variable = { var = woc_econ_print_amt value = woc_econ_gdp }")
    w(f"\tmultiply_variable = {{ woc_econ_print_amt = {g(PRINT_PCT_GDP / 100)} }}")
    w("\t# growth outside the budget laws: cycle - %s * clamp(inflation - usual - %d, 0, %d) - %s * (policy rate - neutral)"
      % (g(INFL_GROWTH_PENALTY), INFL_FREE, INFL_CAP, g(RATE_GROWTH)))
    w("\t# and - %d * clamp(debt ratio - %s, 0, 0.9), and - %d during the default aftermath" % (DEBT_GROWTH, g(DEBT_GROWTH_FROM), DEFAULT_GROWTH))
    w("\tset_variable = { var = woc_econ_g_ext value = woc_econ_cycle }")
    w("\tset_temp_variable = { t_i = woc_econ_infl }")
    w("\tsubtract_from_temp_variable = { t_i = woc_econ_infl_base }")
    w(f"\tsubtract_from_temp_variable = {{ t_i = {INFL_FREE} }}")
    w(f"\tclamp_temp_variable = {{ var = t_i min = 0 max = {INFL_CAP} }}")
    w(f"\tmultiply_temp_variable = {{ t_i = {g(INFL_GROWTH_PENALTY)} }}")
    w("\tsubtract_from_variable = { woc_econ_g_ext = t_i }")
    w("\tset_temp_variable = { t_r = woc_econ_rate }")
    w("\tsubtract_from_temp_variable = { t_r = woc_econ_rate_n }")
    w(f"\tmultiply_temp_variable = {{ t_r = {g(RATE_GROWTH)} }}")
    w("\tsubtract_from_variable = { woc_econ_g_ext = t_r }")
    w("\tset_temp_variable = { t_i = woc_econ_debt_ratio }")
    w(f"\tsubtract_from_temp_variable = {{ t_i = {g(DEBT_GROWTH_FROM)} }}")
    w("\tclamp_temp_variable = { var = t_i min = 0 max = 0.9 }")
    w(f"\tmultiply_temp_variable = {{ t_i = {DEBT_GROWTH} }}")
    w("\tsubtract_from_variable = { woc_econ_g_ext = t_i }")
    w("\tif = {")
    w("\t\tlimit = { check_variable = { woc_econ_default_q > 0 } }")
    w(f"\t\tsubtract_from_variable = {{ woc_econ_g_ext = {DEFAULT_GROWTH} }}")
    w("\t}")
    w("}")
    w("")
    w("# calc_cur_lite is for non-players: only the core laws (the player-only lines stay at 50% and net to zero).")
    for name, laws in (("woc_econ_calc_cur", LAWS), ("woc_econ_calc_cur_lite", core_laws())):
        lite = name.endswith("_lite")
        w(f"{name} = {{")
        w("\tset_temp_variable = { t_m = woc_econ_gdp }")
        w("\tdivide_temp_variable = { t_m = 12 }")
        _shares(w, "woc_econ_pct_", lambda i: f"woc_econ_share_{i}", money_var, laws)
        inc = [law for law in laws if law["kind"] == "income"]
        w(f"\tset_variable = {{ var = woc_econ_income value = {money_var(inc[0])} }}")
        for law in inc[1:]:
            w(f"\tadd_to_variable = {{ woc_econ_income = {money_var(law)} }}")
        w("\tset_variable = { var = woc_econ_expense value = woc_econ_exp_admin }")
        for law in laws:
            if law["kind"] == "expense":
                w(f"\tadd_to_variable = {{ woc_econ_expense = {money_var(law)} }}")
        w("\tadd_to_variable = { woc_econ_expense = woc_econ_interest }")
        w("\tset_variable = { var = woc_econ_balance value = woc_econ_income }")
        w("\tsubtract_from_variable = { woc_econ_balance = woc_econ_expense }")
        if lite:
            _growth(w, eff_var, "woc_econ_growth_year", lite_effect_laws(), guarded_inst=True)
        else:
            _growth(w, eff_var, "woc_econ_growth_year", laws)
        w("}")
        w("")
    w("woc_econ_calc_pv = {")
    w("\t# institutions: the preview uses the stock the draft would reach (effp), the others use the draft level")
    w("\twoc_econ_inst_preview = yes")
    w("\tset_temp_variable = { t_m = woc_econ_gdp }")
    w("\tdivide_temp_variable = { t_m = 12 }")
    _shares(w, "woc_econ_tgt_", lambda i: f"woc_econ_pv_share_{i}", lambda law: f"woc_econ_pv_money_{law['id']}")
    inc = [law for law in LAWS if law["kind"] == "income"]
    # итоги черновика: доходы, расходы (с администрацией и процентами по долгу) и баланс = доходы - расходы
    w(f"\tset_variable = {{ var = woc_econ_pv_inc value = woc_econ_pv_money_{inc[0]['id']} }}")
    for law in inc[1:]:
        w(f"\tadd_to_variable = {{ woc_econ_pv_inc = woc_econ_pv_money_{law['id']} }}")
    w("\tset_variable = { var = woc_econ_pv_exp value = woc_econ_exp_admin }")
    w("\tadd_to_variable = { woc_econ_pv_exp = woc_econ_interest }")
    for law in LAWS:
        if law["kind"] == "expense":
            w(f"\tadd_to_variable = {{ woc_econ_pv_exp = woc_econ_pv_money_{law['id']} }}")
    w("\tset_variable = { var = woc_econ_pv_balance value = woc_econ_pv_inc }")
    w("\tsubtract_from_variable = { woc_econ_pv_balance = woc_econ_pv_exp }")
    # доли ВВП у строк «Всего доходы», «Всего расходы» и «Проценты по долгу»
    for share, money in (("woc_econ_pv_inc_share", "woc_econ_pv_inc"), ("woc_econ_pv_exp_share", "woc_econ_pv_exp"),
                         ("woc_econ_pv_int_share", "woc_econ_interest")):
        w(f"\tset_variable = {{ var = {share} value = {money} }}")
        w(f"\tmultiply_variable = {{ {share} = 100 }}")
        w(f"\tdivide_variable = {{ {share} = t_m }}")
    _growth(w, lambda law: f"woc_econ_effp_{law['id']}" if is_inst(law) else f"woc_econ_tgt_{law['id']}",
            "woc_econ_pv_growth")
    w("\twoc_econ_calc_lines = yes")
    w("}")
    w("")
    _calc_lines(w)
    w("# Modifier variables (only for countries that hold the dynamic modifier). *_pp are points shown in the UI,")
    w("# the variable the modifier reads is pp / 100.")
    for mods_name, laws in (("woc_econ_calc_mods", LAWS), ("woc_econ_calc_mods_lite", lite_effect_laws())):
        if mods_name.endswith("_lite"):
            w("")
            w("# The same for non-players: the core laws without institutions; institutions only when the country has them.")
        lite = mods_name.endswith("_lite")
        w(f"{mods_name} = {{")
        for key, _, _ in MODS:
            if lite and key in PROGRAM_KEYS:
                continue        # у ИИ эти ключи всегда 0, ниже они обнуляются одной операцией
            v = f"woc_econ_m_{key}_pp"
            contrib = [(law, law["mods"][key]) for law in laws if key in law["mods"]]
            first = True
            for law, c in contrib:
                if first:
                    w(f"\tset_variable = {{ var = {v} value = {eff_var(law)} }}")
                    w(f"\tsubtract_from_variable = {{ {v} = 50 }}")
                    w(f"\tmultiply_variable = {{ {v} = {g(c)} }}")
                    first = False
                else:
                    w(f"\tset_temp_variable = {{ t_c = {eff_var(law)} }}")
                    w("\tsubtract_from_temp_variable = { t_c = 50 }")
                    w(f"\tmultiply_temp_variable = {{ t_c = {g(c)} }}")
                    w(f"\tadd_to_variable = {{ {v} = t_c }}")
            if first:
                w(f"\tset_variable = {{ var = {v} value = 0 }}")
        if lite:
            w("\tif = {")
            w("\t\tlimit = { has_variable = woc_econ_cap }")
            for key, _, _ in MODS:
                if key in PROGRAM_KEYS:
                    continue
                for law in inst_laws():
                    c = law["mods"].get(key)
                    if c:
                        w(f"\t\tset_temp_variable = {{ t_c = {eff_var(law)} }}")
                        w("\t\tsubtract_from_temp_variable = { t_c = 50 }")
                        w(f"\t\tmultiply_temp_variable = {{ t_c = {g(c)} }}")
                        w(f"\t\tadd_to_variable = {{ woc_econ_m_{key}_pp = t_c }}")
            w("\t}")
        for thr, effects in DEBT_TIERS:
            w("\tif = {")
            w(f"\t\tlimit = {{ check_variable = {{ woc_econ_debt_ratio > {g(thr)} }} }}")
            for key, val in effects.items():
                w(f"\t\tadd_to_variable = {{ woc_econ_m_{key}_pp = {g(val)} }}")
            w("\t}")
        w("\tif = {")
        w("\t\tlimit = { check_variable = { woc_econ_default_q > 0 } }")
        for key, val in DEFAULT_PENALTY.items():
            w(f"\t\tadd_to_variable = {{ woc_econ_m_{key}_pp = {g(val)} }}")
        w("\t}")
        w("\t# inflation above the usual level (plus %d points): stability, construction, consumer goods" % INFL_FREE)
        w("\tset_temp_variable = { t_x = woc_econ_infl }")
        w("\tsubtract_from_temp_variable = { t_x = woc_econ_infl_base }")
        w(f"\tsubtract_from_temp_variable = {{ t_x = {INFL_FREE} }}")
        w(f"\tclamp_temp_variable = {{ var = t_x min = 0 max = {INFL_CAP} }}")
        for key, coef, sign in (("stab", INFL_STAB_PENALTY, "subtract_from"), ("build", INFL_BUILD_PENALTY, "subtract_from"),
                                ("cg", INFL_CG, "add_to"), ("pp", PP_INFL, "subtract_from")):
            w("\tset_temp_variable = { t_c = t_x }")
            if coef != 1:
                w(f"\tmultiply_temp_variable = {{ t_c = {g(coef)} }}")
            w(f"\t{sign}_variable = {{ woc_econ_m_{key}_pp = t_c }}")
        w("\t# factory output follows GDP growth: %s points per point of yearly growth above (below) the base %s"
          % (g(OUT_PER_GROWTH), g(GROWTH_BASE)))
        w("\tset_temp_variable = { t_c = woc_econ_growth_year }")
        w(f"\tsubtract_from_temp_variable = {{ t_c = {g(GROWTH_BASE)} }}")
        w(f"\tmultiply_temp_variable = {{ t_c = {g(OUT_PER_GROWTH)} }}")
        w("\tadd_to_variable = { woc_econ_m_out_pp = t_c }")
        if not lite:
            w("\t# programs bought by the player (%d months of effect each)" % PROGRAM_MONTHS)
            for pr in PROGRAMS:
                w("\tif = {")
                w(f"\t\tlimit = {{ check_variable = {{ woc_econ_prog_{pr['id']}_left > 0 }} }}")
                for key, val in pr["mods"].items():
                    w(f"\t\tadd_to_variable = {{ woc_econ_m_{key}_pp = {g(val)} }}")
                w("\t}")
        w(f"\tclamp_variable = {{ var = woc_econ_m_out_pp min = -{OUT_CAP} max = {OUT_CAP} }}")
        for key, _, _ in MODS:
            if lite and key in PROGRAM_KEYS:
                w(f"\tset_variable = {{ var = woc_econ_m_{key} value = 0 }}")
                continue
            w(f"\tset_variable = {{ var = woc_econ_m_{key} value = woc_econ_m_{key}_pp }}")
            w(f"\tmultiply_variable = {{ woc_econ_m_{key} = 0.01 }}")
        w("}")
    return "\n".join(o) + "\n"


def gen_quick_effects():
    o = []
    w = o.append
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# Quick budget, human players only. Presets fill the DRAFT (Apply stays with the player). Programs are bought from the")
    w("# treasury, work for %d months, then a %d-month pause. Traffic lights woc_econ_lt_<id> and program statuses woc_econ_pl_<id>" %
      (PROGRAM_MONTHS, PROGRAM_COOLDOWN))
    w("# are icon frames (two sprite frames per state, the variable holds 2s+1); woc_econ_calc_quick refreshes costs, statuses and")
    w("# lights after every recalc of a human country.")
    w("")
    for p in PRESETS:
        w(f"woc_econ_preset_{p['id']} = {{")
        for law in LAWS:
            w(f"\tset_variable = {{ var = woc_econ_tgt_{law['id']} value = {p['levels'][law['id']]} }}")
        w("\twoc_econ_fill_all = yes")
        w("\twoc_econ_calc_pv = yes")
        w("\twoc_econ_ui_dirty = yes")
        w("}")
        w("")
    w("# Cost (share of annual GDP) and status frame of every program (2s+1): state 0 ready = %d, 1 not enough in the treasury = %d," %
      (frame_value(PL_READY), frame_value(PL_SHORT)))
    w("# 3 working = %d, 4 pause = %d." % (frame_value(PL_WORKING), frame_value(PL_PAUSE)))
    w("woc_econ_calc_progs = {")
    for pr in PROGRAMS:
        pid = pr["id"]
        cost, pl = f"woc_econ_prog_{pid}_cost", f"woc_econ_pl_{pid}"
        w(f"\tset_variable = {{ var = {cost} value = woc_econ_gdp }}")
        w(f"\tmultiply_variable = {{ {cost} = {g(pr['cost'] / 100)} }}")
        w(f"\tset_variable = {{ var = {pl} value = {frame_value(PL_SHORT)} }}")
        w("\tif = {")
        w(f"\t\tlimit = {{ NOT = {{ check_variable = {{ woc_econ_treasury < {cost} }} }} }}")
        w(f"\t\tset_variable = {{ var = {pl} value = {frame_value(PL_READY)} }}")
        w("\t}")
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_prog_{pid}_cd > 0 }} }}")
        w(f"\t\tset_variable = {{ var = {pl} value = {frame_value(PL_PAUSE)} }}")
        w("\t}")
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_prog_{pid}_left > 0 }} }}")
        w(f"\t\tset_variable = {{ var = {pl} value = {frame_value(PL_WORKING)} }}")
        w("\t}")
    w("}")
    w("")
    w("# Monthly: a working program counts down; when it ends the pause starts, then it counts down too.")
    w("woc_econ_progs_month = {")
    for pr in PROGRAMS:
        pid = pr["id"]
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_prog_{pid}_left > 0 }} }}")
        w(f"\t\tsubtract_from_variable = {{ woc_econ_prog_{pid}_left = 1 }}")
        w("\t\tif = {")
        w(f"\t\t\tlimit = {{ check_variable = {{ woc_econ_prog_{pid}_left < 1 }} }}")
        w(f"\t\t\tset_variable = {{ var = woc_econ_prog_{pid}_cd value = {PROGRAM_COOLDOWN} }}")
        w("\t\t}")
        w("\t}")
        w("\telse_if = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_prog_{pid}_cd > 0 }} }}")
        w(f"\t\tsubtract_from_variable = {{ woc_econ_prog_{pid}_cd = 1 }}")
        w("\t}")
    w("}")
    w("")
    for pr in PROGRAMS:
        pid = pr["id"]
        w(f"# Buy: needs no program running, no pause and the cost in the treasury ({g(pr['cost'])}% of GDP). Debt is repaid from the")
        w("# treasury first, so a country in debt has an empty treasury and cannot buy.")
        w(f"woc_econ_prog_buy_{pid} = {{")
        w("\tif = {")
        w("\t\tlimit = {")
        w(f"\t\t\tcheck_variable = {{ woc_econ_prog_{pid}_left < 1 }}")
        w(f"\t\t\tcheck_variable = {{ woc_econ_prog_{pid}_cd < 1 }}")
        w(f"\t\t\tNOT = {{ check_variable = {{ woc_econ_treasury < woc_econ_prog_{pid}_cost }} }}")
        w("\t\t}")
        w(f"\t\tset_temp_variable = {{ woc_econ_treasury_delta = woc_econ_prog_{pid}_cost }}")
        w("\t\tmultiply_temp_variable = { woc_econ_treasury_delta = -1 }")
        w("\t\twoc_econ_modify_treasury = yes")
        w(f"\t\tset_variable = {{ var = woc_econ_prog_{pid}_left value = {PROGRAM_MONTHS} }}")
        w("\t\twoc_econ_recalc = yes")
        w("\t\twoc_econ_calc_pv = yes")
        w("\t\twoc_econ_ui_dirty = yes")
        w("\t}")
        w("}")
        w("")
    t_yel, t_red = DEBT_TIERS[0][0], DEBT_TIERS[1][0]
    w("# Traffic lights from the values in force, as frame variables (2s+1): green %d, yellow %d, red %d." %
      (frame_value(LIGHT_GREEN), frame_value(LIGHT_YELLOW), frame_value(LIGHT_RED)))
    w("woc_econ_calc_lights = {")
    w("\t# debt to GDP: yellow above %s, red above %s (the first two debt tiers)" % (g(t_yel), g(t_red)))
    w(f"\tset_variable = {{ var = woc_econ_lt_debt value = {frame_value(LIGHT_GREEN)} }}")
    for thr, val in ((t_yel, frame_value(LIGHT_YELLOW)), (t_red, frame_value(LIGHT_RED))):
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_debt_ratio > {g(thr)} }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_lt_debt value = {val} }}")
        w("\t}")
    w("\t# inflation above the usual level: yellow above %d points, red above %d" % (INFL_FREE, LIGHT_INFL_RED))
    w("\tset_temp_variable = { t_x = woc_econ_infl }")
    w("\tsubtract_from_temp_variable = { t_x = woc_econ_infl_base }")
    w(f"\tset_variable = {{ var = woc_econ_lt_infl value = {frame_value(LIGHT_GREEN)} }}")
    for thr, val in ((INFL_FREE, frame_value(LIGHT_YELLOW)), (LIGHT_INFL_RED, frame_value(LIGHT_RED))):
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ t_x > {thr} }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_lt_infl value = {val} }}")
        w("\t}")
    w("\t# balance: yellow in a deficit, red when the deficit is above %s thousandths of GDP a month (about 1%% of GDP a year)"
      % g(LIGHT_BAL_RED_PERMILLE))
    w(f"\tset_variable = {{ var = woc_econ_lt_bal value = {frame_value(LIGHT_GREEN)} }}")
    w("\tif = {")
    w("\t\tlimit = { check_variable = { woc_econ_balance < 0 } }")
    w(f"\t\tset_variable = {{ var = woc_econ_lt_bal value = {frame_value(LIGHT_YELLOW)} }}")
    w("\t}")
    w("\tset_temp_variable = { t_b = woc_econ_balance }")
    w("\tmultiply_temp_variable = { t_b = 1000 }")
    w("\tset_temp_variable = { t_g = woc_econ_gdp }")
    w(f"\tmultiply_temp_variable = {{ t_g = {g(LIGHT_BAL_RED_PERMILLE)} }}")
    w("\tadd_to_temp_variable = { t_b = t_g }")
    w("\tif = {")
    w("\t\tlimit = { check_variable = { t_b < 0 } }")
    w(f"\t\tset_variable = {{ var = woc_econ_lt_bal value = {frame_value(LIGHT_RED)} }}")
    w("\t}")
    w("\t# growth: green from %s, red below %s points a year" % (g(LIGHT_GROWTH_GREEN), g(LIGHT_GROWTH_RED)))
    w(f"\tset_variable = {{ var = woc_econ_lt_grw value = {frame_value(LIGHT_GREEN)} }}")
    for thr, val in ((LIGHT_GROWTH_GREEN, frame_value(LIGHT_YELLOW)), (LIGHT_GROWTH_RED, frame_value(LIGHT_RED))):
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_growth_year < {g(thr)} }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_lt_grw value = {val} }}")
        w("\t}")
    w("}")
    w("")
    w("woc_econ_calc_quick = {")
    w("\twoc_econ_calc_progs = yes")
    w("\twoc_econ_calc_lights = yes")
    w("}")
    return "\n".join(o) + "\n"


def gen_dynamic_modifiers():
    o = ["# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.",
         "# One dynamic modifier per country with variable values (updated by woc_econ_calc_mods, not by force_update).",
         "# Held only by human countries and major powers; others keep the numeric budget only.",
         "", f"{DM_NAME} = {{", "\tenable = { always = yes }", "", f"\ticon = {DM_ICON}", ""]
    for key, _, mod in MODS:
        o.append(f"\t{mod} = woc_econ_m_{key}")
    o.append("}")
    return "\n".join(o) + "\n"


# ---------------------------------------------------------------- scripted localisation

def _differs(a, b):
    """Триггер «хотя бы у одной строки переменная a_<id> не равна b_<id>» (на равенство переменных: больше или меньше)."""
    lines = ["OR = {"]
    for law in LAWS:
        for op in (">", "<"):
            lines.append(f"\tcheck_variable = {{ {a}_{law['id']} {op} {b}_{law['id']} }}")
    lines.append("}")
    return lines


def scripted_texts():
    """[(имя, [(строки триггера или None, ключ локализации), ...])]: первая подходящая запись выигрывает, последняя без триггера.
    Ключи локализации лежат в обоих yml (их добавляют gen_yml и woc_economy_ru)."""
    def cv(expr):
        return [f"check_variable = {{ {expr} }}"]

    T = []
    T.append(("GetWocEconLock", [(cv("woc_econ_apply_cd > 0"), "WOC_ECON_SL_LOCKED"), (None, "WOC_ECON_SL_UNLOCKED")]))
    T.append(("GetWocEconTreasuryNote", [(cv("woc_econ_debt > 0"), "WOC_ECON_SL_TREASURY_DEBT"), (None, "WOC_ECON_SL_TREASURY_FREE")]))
    T.append(("GetWocEconDraftState", [(_differs("woc_econ_tgt", "woc_econ_goal"), "WOC_ECON_SL_DRAFT_NEW"),
                                       (_differs("woc_econ_pct", "woc_econ_goal"), "WOC_ECON_SL_DRAFT_MOVING"),
                                       (None, "WOC_ECON_SL_DRAFT_SAME")]))
    # условия действий для подсказок: галочка или крестик
    T.append(("GetWocEconReqLock", [(cv("woc_econ_apply_cd > 0"), "WOC_ECON_SL_REQ_LOCK_NO"), (None, "WOC_ECON_SL_REQ_LOCK_YES")]))
    T.append(("GetWocEconReqDiff", [(_differs("woc_econ_tgt", "woc_econ_goal"), "WOC_ECON_SL_REQ_DIFF_YES"),
                                    (None, "WOC_ECON_SL_REQ_DIFF_NO")]))
    T.append(("GetWocEconReqPrint", [(cv("woc_econ_print_cd > 0"), "WOC_ECON_SL_REQ_PRINT_NO"), (None, "WOC_ECON_SL_REQ_PRINT_YES")]))
    T.append(("GetWocEconReqRate", [(["has_country_flag = woc_econ_planned"], "WOC_ECON_SL_REQ_RATE_PLANNED"),
                                    (cv("woc_econ_rate_cd > 0"), "WOC_ECON_SL_REQ_RATE_NO"), (None, "WOC_ECON_SL_REQ_RATE_YES")]))
    for pr in PROGRAMS:
        pid, up = pr["id"], pr["id"].upper()
        left, cd, poor = cv(f"woc_econ_prog_{pid}_left > 0"), cv(f"woc_econ_prog_{pid}_cd > 0"), cv(
            f"woc_econ_treasury < woc_econ_prog_{pid}_cost")
        name = pid.capitalize()
        # тот же порядок, что у woc_econ_calc_progs: работает, пауза, не хватает казны, можно купить
        T.append((f"GetWocEconProg{name}Status", [(left, f"WOC_ECON_SL_{up}_WORKING"), (cd, f"WOC_ECON_SL_{up}_PAUSE"),
                                                  (poor, f"WOC_ECON_SL_{up}_SHORT"), (None, f"WOC_ECON_SL_{up}_READY")]))
        T.append((f"GetWocEconProg{name}Money", [(poor, f"WOC_ECON_SL_{up}_REQ_MONEY_NO"), (None, f"WOC_ECON_SL_{up}_REQ_MONEY_YES")]))
        T.append((f"GetWocEconProg{name}Free", [(left, f"WOC_ECON_SL_{up}_REQ_FREE_WORKING"), (cd, f"WOC_ECON_SL_{up}_REQ_FREE_PAUSE"),
                                                (None, f"WOC_ECON_SL_{up}_REQ_FREE_YES")]))
    for law in inst_laws():
        lid = law["id"]
        T.append((f"GetWocEconInst{lid.capitalize()}Trend", [
            (cv(f"woc_econ_tr_{lid} > {frame_value(TREND_UP)}"), "WOC_ECON_SL_TREND_DOWN"),
            (cv(f"woc_econ_tr_{lid} > {frame_value(TREND_FLAT)}"), "WOC_ECON_SL_TREND_UP"),
            (None, "WOC_ECON_SL_TREND_FLAT")]))
    return T


def gen_scripted_loc():
    o = ["# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.",
         "# Short texts of the budget window that depend on the state: [GetWocEcon...] in localisation. The first entry whose",
         "# trigger is true wins, the last entry has no trigger (wiki: Localisation, scripted localisation).", ""]
    for name, cases in scripted_texts():
        o += ["defined_text = {", f"\tname = {name}"]
        for trigger, key in cases:
            o.append("\ttext = {")
            if trigger:
                o.append("\t\ttrigger = {")
                o += [f"\t\t\t{line}" for line in trigger]
                o.append("\t\t}")
            o += [f"\t\tlocalization_key = {key}", "\t}"]
        o += ["}", ""]
    return "\n".join(o)


# ---------------------------------------------------------------- localisation

# ---- общие куски подсказок (используются и русским файлом)
FX_ICON = dict(FX_LINES + [("grw", "woc_ico_gdp")])
PROG_FX_ICON = {"eff": "mil_factory", "out": "mil_factory", "loc": "woc_ico_rsc", "conv": "civ_factory", "pp": "pol_power"}


def fx_value(var, key):
    """Число эффекта со знаком и цветом: зелёный хорошо для игрока, красный плохо (у товаров и обучения наоборот)."""
    return f"[?{var}|{'-' if key in LOWER_IS_GOOD else '+'}=1]%"


def line_effects(law, names, growth_name):
    """Строки «эффект: сейчас » с черновиком» для подсказки строки бюджета."""
    lid, out = law["id"], []
    for key in line_keys(law):
        if key == "grw":
            out.append(f"£woc_ico_gdp {growth_name}: [?woc_econ_fx_{lid}_grw|+=2] » [?woc_econ_px_{lid}_grw|+=2]")
        else:
            out.append(f"£{FX_ICON[key]} {names[key]}: {fx_value(f'woc_econ_fx_{lid}_{key}', key)} » "
                       f"{fx_value(f'woc_econ_px_{lid}_{key}', key)}")
    return out


def fx_sources(key, law_names):
    """Какие строки бюджета дают модификатор key: значок строки, название, сейчас » с черновиком."""
    return [f"£woc_ico_{law['id']} {law_names[law['id']]}: {fx_value('woc_econ_fx_%s_%s' % (law['id'], key), key)} » "
            f"{fx_value('woc_econ_px_%s_%s' % (law['id'], key), key)}" for law in LAWS if key in law["mods"]]


def prog_effects(program, names):
    """Строки эффектов программы: значок, название, число (зелёное, если это на пользу)."""
    out = []
    for key, val in program["mods"].items():
        good = (val > 0) != (key in LOWER_IS_GOOD + ("conv",))
        out.append(f"£{PROG_FX_ICON[key]} {names[key]}: §{'G' if good else 'R'}{val:+g}%§!")
    return out


LAW_NOTE_EN = {
    "tax": "Tax on people's earnings.", "corp": "Tax on company profits.", "vat": "Taxes on goods and services people buy.",
    "social": "Pensions, benefits and help for the poor.", "health": "Hospitals, doctors and medicines.",
    "edu": "Schools, universities and research.", "police": "Police, security services and border guards.",
    "military": "Upkeep and training of the armed forces.", "invest": "Roads, power grids and new production.",
}
FX_NOTE_EN = {
    "stab": "How calm the country is.", "cg": "Share of industry that works for civilians: less leaves more for the army.",
    "build": "How fast factories and other buildings go up.", "out": "How much your military factories produce.",
    "res": "How fast new technology is researched.", "pp": "How fast political power grows.",
    "ws": "How much the people support a war.", "morale": "How long your troops keep fighting.",
    "train": "How long it takes to train a division: lower is better.",
}
PROG_NOTE_EN = {"ind": "New machine tools and plants.", "rsc": "Mines, wells and refineries.",
                "arm": "Prepares civilian factories for war production.", "adm": "A reform of the state apparatus."}


def help_pages():
    """Три страницы гайда («?»): (заголовок, текст). Числа берутся из констант генератора, чтобы текст и правила не расходились."""
    cap, cap_res = int(DEBT_CAP * 100), int(DEBT_CAP_RESERVE * 100)
    years = DEFAULT_QUARTERS // 4
    p1 = ("Page 1/3  The idea",
          "At the top are five tiles: GDP, treasury, debt, balance and inflation. Below them, §GIncome§! (three taxes) and §RSpending§! "
          "(six kinds, plus administration and interest on debt). Each bar shows its real numbers at your draft: the §Yshare of GDP§! and "
          "the §Ybillions of USD per month§!. A bar moves the share between a lowest and a highest value (for example healthcare from 1% to "
          "4% of GDP), the middle is the usual level.\\n\\n"
          "Click anywhere on a bar to set the §YDRAFT§!. Nothing changes until you press §YApply§!. After that the real levels move "
          f"towards your goals by {INERTIA} points a month and the next budget is locked for {LOCK_MONTHS} months. "
          f"Every {BUDGET_MONTHS} months comes §YBudget Day§! and the lock is lifted.\\n\\n"
          f"§YSocial spending, Healthcare, Education and Security services are institutions§!. Their bar sets where the institution is heading. "
          f"The institution itself (level L0 to L5, a stock of 0 to {INST_MAX}) grows slowly, at most {INST_UP} points a month, falls more slowly still ({INST_DOWN}), "
          "and cannot rise above the administrative capacity of the state. Its effects follow the stock, so a budget cannot buy a welfare state in a month. "
          "Focuses and decisions add to the stock directly.\\n\\n"
          "Hover over any number, row or button: the tooltip says what it is, what it needs and what it gives.")
    p2 = ("Page 2/3  Money",
          "§YTreasury§! is what you can spend now. If it is below zero at the end of the month, the shortfall becomes debt; spare money repays "
          "debt first. Debt costs interest, and a high debt slows growth and costs stability and construction speed. If debt stays above the "
          f"ceiling ({cap}% of GDP, {cap_res}% for the issuers of reserve currencies) at the quarterly check, the country defaults: "
          f"{int((1 - DEFAULT_HAIRCUT) * 100)}% of the debt is written off, but growth, stability, construction and political power suffer for {years} years.\\n\\n"
          f"§YInflation§! is the yearly rise of prices. Deficits and printing money push it up. When it is more than {INFL_FREE} points above the "
          "usual level of your country it costs stability, construction speed and political power.\\n\\n"
          "§YPolicy rate§!: a higher rate cools inflation but slows growth and makes debt more expensive; a lower rate does the opposite.\\n\\n"
          f"§YPrint money§! is a last resort: it adds {g(PRINT_PCT_GDP)}% of GDP to the treasury at once and raises inflation by {g(PRINT_INFL)} points. "
          f"You can use it once in {PRINT_LOCK} months.")
    p3 = ("Page 3/3  Signals and shortcuts",
          "Lights on the GDP, Debt, Balance and Inflation tiles: §Ggreen§! is fine, §Yyellow§! is a warning, §Rred§! is a problem. The tooltips give the exact limits. "
          "On the right, §YIn force now§! lists what the budget gives your country; hover a line to see where it comes from.\\n\\n"
          "§YQuick budget§!: a preset fills all nine drafts in one click (you still press Apply). A program is an optional investment "
          f"bought from the treasury; it works for {PROGRAM_MONTHS} months, then rests for {PROGRAM_COOLDOWN}.\\n\\n"
          "§YAutopilot§! boxes, each works once a quarter: Auto taxes raises income tax while you are in deficit or debt above 60% of GDP and eases it "
          f"in a surplus. War footing raises military spending in a war (up to {AI_WAR_MILITARY_MAX}%) and brings it back to {AI_PEACE_MILITARY}% in peace. "
          "Auto rate moves the policy rate with inflation. Auto apply applies your draft on Budget Day.\\n\\n"
          "A good start: leave the bars at 50%, press Apply once, and watch the tiles. Change one bar at a time.")
    return [p1, p2, p3]


def gen_yml():
    L = []
    a = L.append

    def key(k, text):
        a(f' {k}:0 "{text}"')

    def block(*lines):
        return "\\n".join(lines)

    a("l_english:")
    names = {k: n for k, n, _ in MODS}
    law_names = {law["id"]: law["title"] for law in LAWS}
    dp = DEFAULT_PENALTY
    # ---- заголовок окна и открывашка
    key("WOC_ECON_BAR_TEXT", "§YNational budget§!")
    key("WOC_ECON_BAR_TOOLTIP", block(
        "£woc_ico_budget §YNational budget§!",
        "Tiles on top show the main numbers; the lists show where the money comes from and where it goes.",
        "Set the §Ydraft§! on the bars, then press §YApply§!. Hover anything to see what it does."))
    key("WOC_ECON_BAR_TOOLTIP_DELAYED", block(
        "Treasury is what we can spend. If it is negative at the end of the month, the shortfall becomes debt; a positive treasury repays the debt first.",
        "", "GDP is the size of the economy: every share is a share of it. Drag the window by an empty place; the ? button opens a short guide."))
    key("WOC_ECON_OPEN_TOOLTIP", block(
        "£woc_ico_budget §YBudget§!",
        "GDP §Y[?woc_econ_gdp|1]§! bn, treasury §Y[?woc_econ_treasury|1]§! bn, debt §R[?woc_econ_debt|1]§! bn, balance [?woc_econ_balance|+2] bn per month.",
        "Click to open or close the budget window."))
    key("WOC_ECON_CLOSE_TOOLTIP", "Close the budget window.")
    key("WOC_ECON_STATUS_TEXT", "[GetWocEconLock]")
    key("WOC_ECON_STATUS_TOOLTIP", block(
        f"After you apply a budget, the next one is locked for {LOCK_MONTHS} months. On Budget Day, every {BUDGET_MONTHS} months, the lock is lifted at once.",
        "", "Budget Day in §Y[?woc_econ_bd_left|0]§! mo."))
    key("WOC_ECON_HELP_TOOLTIP", "A short guide to the budget: what the tiles, bars and buttons do. Click again to close it.")
    # ---- плитки
    key("WOC_ECON_TILE_GDP_VALUE", "§Y[?woc_econ_gdp|1]§! bn")
    key("WOC_ECON_TILE_GDP_SUB", "growth [?woc_econ_growth_year|+=1]% a year")
    key("WOC_ECON_TREASURY_TEXT", "Treasury")
    key("WOC_ECON_TREASURY_TOOLTIP", block(
        "£woc_ico_treasury §YTreasury§!: [?woc_econ_treasury|1] bn",
        "Money you can spend now: programs are paid from it.",
        "If it is below zero at the end of a month, the shortfall becomes §Rdebt§!; spare money repays the debt first. Printing money fills it."))
    key("WOC_ECON_TILE_TREASURY_VALUE", "§Y[?woc_econ_treasury|1]§! bn")
    key("WOC_ECON_TILE_TREASURY_SUB", "[GetWocEconTreasuryNote]")
    key("WOC_ECON_TILE_DEBT_VALUE", "§Y[?woc_econ_debt|1]§! bn")
    key("WOC_ECON_TILE_DEBT_SUB", "[?woc_econ_debt_ratio|%0] of GDP")
    key("WOC_ECON_TILE_BALANCE_VALUE", "[?woc_econ_balance|+=2] bn/mo")
    key("WOC_ECON_TILE_BALANCE_SUB", "with draft: [?woc_econ_pv_balance|+=2]")
    key("WOC_ECON_TILE_INFLATION_VALUE", "§Y[?woc_econ_infl|1]%§!")
    key("WOC_ECON_TILE_INFLATION_SUB", "usual [?woc_econ_infl_base|1]%")
    key("WOC_ECON_LIGHT_GRW_TEXT", "GDP")
    key("WOC_ECON_LIGHT_GRW_TOOLTIP", block(
        "£woc_ico_gdp §YGDP§!: §Y[?woc_econ_gdp|1]§! bn a year",
        "The size of your economy (purchasing power parity, 1988 data at the start). Every share in the lists is a share of it.",
        f"Factories in controlled states: [?woc_econ_fac|0], last month from them [?woc_econ_bld_gain|+=2] bn (1% more factories is about {g(FAC_ELASTICITY)}% of GDP).",
        "",
        "§YGrowth§!: [?woc_econ_growth_year|+=1]% a year, with your draft [?woc_econ_pv_growth|+=1]%",
        f"{g(GROWTH_BASE)}% with all bars at 50; investment and taxes, the business cycle ([?woc_econ_cycle|+1]), inflation, the policy rate and debt above {int(DEBT_GROWTH_FROM * 100)}% of GDP change it.",
        f"£mil_factory Each point of growth above (below) {g(GROWTH_BASE)}% gives factory output {g(OUT_PER_GROWTH)}% more (less).",
        "",
        f"Light: §Ggreen§! from {g(LIGHT_GROWTH_GREEN)}%, §Yyellow§! from {g(LIGHT_GROWTH_RED)}%, §Rred§! below."))
    key("WOC_ECON_LIGHT_DEBT_TEXT", "Debt")
    key("WOC_ECON_LIGHT_DEBT_TOOLTIP", block(
        "£woc_ico_debt §YDebt§!: §R[?woc_econ_debt|1]§! bn, [?woc_econ_debt_ratio|%0] of GDP",
        f"Interest is §Y[?woc_econ_interest_rate|1]%§! a year: 4% plus 4 points per 100% of debt to GDP, plus {g(RATE_INTEREST)} points per point of the policy rate above neutral ([?woc_econ_rate_n|1]%). A positive treasury repays the debt every month.",
        f"§RDebt ceiling§!: [?woc_econ_debt_cap|%0] of GDP. Above it at the end of a quarter the country defaults: the debt is cut by {int((1 - DEFAULT_HAIRCUT) * 100)}%, but for {DEFAULT_QUARTERS} quarters interest is +{DEFAULT_INTEREST} points, stability {dp['stab']}%, construction speed {dp['build']}%, political power {dp['pp']}% and yearly growth -{DEFAULT_GROWTH} point. Reserve-currency issuers have a higher ceiling.",
        "Default aftermath left: §R[?woc_econ_default_q|0]§! quarters.",
        "",
        f"Light: §Ggreen§! up to {int(DEBT_TIERS[0][0] * 100)}% of GDP, §Yyellow§! up to {int(DEBT_TIERS[1][0] * 100)}%, §Rred§! above."))
    key("WOC_ECON_LIGHT_BAL_TEXT", "Balance")
    month = ["£woc_ico_balance §YBalance§!: [?woc_econ_balance|+=2] bn a month, with your draft [?woc_econ_pv_balance|+=2]", ""]
    month += [f"£woc_ico_{law['id']} {law['title']}: §G+[?{money_var(law)}|2]§!" for law in LAWS if law["kind"] == "income"]
    month.append("£woc_ico_admin Administration: §R-[?woc_econ_exp_admin|2]§!")
    month += [f"£woc_ico_{law['id']} {law['title']}: §R-[?{money_var(law)}|2]§!" for law in LAWS if law["kind"] == "expense"]
    month += ["£woc_ico_interest Interest on debt: §R-[?woc_econ_interest|2]§!", "",
              "Light: §Ggreen§! in a surplus, §Yyellow§! in a deficit, §Rred§! when the deficit is above about 1% of GDP a year."]
    key("WOC_ECON_LIGHT_BAL_TOOLTIP", block(*month))
    key("WOC_ECON_LIGHT_INFL_TEXT", "Inflation")
    key("WOC_ECON_LIGHT_INFL_TOOLTIP", block(
        "£woc_ico_inflation §YInflation§!: §Y[?woc_econ_infl|1]%§! a year, usual level §Y[?woc_econ_infl_base|1]%§!",
        f"Price growth (in planned economies: shortages and the money overhang), recalculated every {QUARTER_MONTHS} months. It moves toward the usual level of the country, plus {g(DEFICIT_INFL)} points per point of deficit (percent of GDP), minus {g(RATE_INFL)} points per point of the policy rate above neutral.",
        f"More than {INFL_FREE} points above the usual level, per point (up to {INFL_CAP}): growth -{g(INFL_GROWTH_PENALTY)}, £stability_texticon stability -{g(INFL_STAB_PENALTY)}%, £civ_factory construction -{g(INFL_BUILD_PENALTY)}%, £pol_power political power -{g(PP_INFL)}%, £consumer_goods_texticon consumer goods +{g(INFL_CG)}%.",
        "",
        f"Light: §Ggreen§! up to {INFL_FREE} points above the usual level, §Yyellow§! up to {LIGHT_INFL_RED}, §Rred§! above."))
    # ---- разделы и столбцы
    key("WOC_ECON_INCOME_HEAD", "§GIncome§!")
    key("WOC_ECON_SPEND_HEAD", "§RSpending§!")
    key("WOC_ECON_COL_SHARE", "§H% GDP§!")
    key("WOC_ECON_COL_SHARE_TOOLTIP", "How much of GDP the line brings in (taxes) or costs (spending) with your draft.")
    key("WOC_ECON_COL_MONEY", "§Hbn/mo§!")
    key("WOC_ECON_COL_MONEY_TOOLTIP", "The same in billions of USD per month with your draft.")
    key("WOC_ECON_COL_INST", "§HLevel§!")
    key("WOC_ECON_COL_INST_TOOLTIP", "Social spending, healthcare, education and security services are institutions: their level (L0 to L5) and the arrow show where the institution is heading.")
    key("WOC_ECON_INC_TOTAL_TEXT", "§YTotal income§!")
    key("WOC_ECON_INC_TOTAL_SHARE", "§Y[?woc_econ_pv_inc_share|1]%§!")
    key("WOC_ECON_INC_TOTAL_MONEY", "§G[?woc_econ_pv_inc|1]§!")
    key("WOC_ECON_INC_TOTAL_TOOLTIP", block(
        "£woc_ico_income §YTotal income§! with your draft",
        "§G+[?woc_econ_pv_inc|2]§! bn a month, [?woc_econ_pv_inc_share|1]% of GDP.",
        "In force now: §G+[?woc_econ_income|2]§!."))
    key("WOC_ECON_ADMIN_TEXT", "Administration")
    key("WOC_ECON_ADMIN_NOTE", "§Hfixed§!")
    key("WOC_ECON_ADMIN_SHARE", f"{ADMIN_PCT:.1f}%")
    key("WOC_ECON_ADMIN_MONEY", "§R[?woc_econ_exp_admin|2]§!")
    key("WOC_ECON_ADMIN_TOOLTIP", block(
        "£woc_ico_admin §YAdministration§!",
        "Salaries and running costs of the state.",
        f"Always {ADMIN_PCT}% of GDP: §R-[?woc_econ_exp_admin|2]§! bn a month. It cannot be changed."))
    key("WOC_ECON_INTEREST_TEXT", "Debt interest")
    key("WOC_ECON_INTEREST_NOTE", "§Hrate [?woc_econ_interest_rate|1]%§!")
    key("WOC_ECON_INTEREST_SHARE", "[?woc_econ_pv_int_share|1]%")
    key("WOC_ECON_INTEREST_MONEY", "§R[?woc_econ_interest|2]§!")
    key("WOC_ECON_INTEREST_TOOLTIP", block(
        "£woc_ico_interest §YInterest on debt§!: §R-[?woc_econ_interest|2]§! bn a month",
        "[?woc_econ_interest_rate|1]% a year on a debt of [?woc_econ_debt|1] bn. The Debt tile explains how the rate is set."))
    key("WOC_ECON_SPEND_TOTAL_TEXT", "§YTotal spending§!")
    key("WOC_ECON_SPEND_TOTAL_SHARE", "§Y[?woc_econ_pv_exp_share|1]%§!")
    key("WOC_ECON_SPEND_TOTAL_MONEY", "§R[?woc_econ_pv_exp|1]§!")
    key("WOC_ECON_SPEND_TOTAL_TOOLTIP", block(
        "£woc_ico_spend §YTotal spending§! with your draft",
        "§R-[?woc_econ_pv_exp|2]§! bn a month, [?woc_econ_pv_exp_share|1]% of GDP, administration and interest included.",
        "In force now: §R-[?woc_econ_expense|2]§!."))
    key("WOC_ECON_TOTALS_TEXT", "§YYour draft§!: balance [?woc_econ_pv_balance|+=2] bn/mo, growth [?woc_econ_pv_growth|1]% [GetWocEconDraftState]")
    key("WOC_ECON_TOTALS_TOOLTIP", block(
        "§YYour draft§! compared with what is in force",
        "£woc_ico_balance Balance (bn a month): [?woc_econ_balance|+=2] » [?woc_econ_pv_balance|+=2]",
        "£woc_ico_income Income: [?woc_econ_income|2] » [?woc_econ_pv_inc|2]",
        "£woc_ico_spend Spending: [?woc_econ_expense|2] » [?woc_econ_pv_exp|2]",
        "£woc_ico_gdp Yearly growth: [?woc_econ_growth_year|1]% » [?woc_econ_pv_growth|1]%",
        "",
        f"Press §YApply§! and the levels in force move toward the draft by {INERTIA} points a month."))
    key("WOC_ECON_ARROWS_TOOLTIP", "Click: §Y1§!  Shift: §Y5§!  Ctrl: §Y10§! points of the bar")
    # ---- строки бюджета
    for law in LAWS:
        lid, up, t, c = law["id"], law["id"].upper(), law["title"], law["code"]
        lo, hi = law["base"], law["base"] + law["span"]
        sign, col = ("+", "G") if law["kind"] == "income" else ("-", "R")
        money_pv = f"§{col}{sign}[?woc_econ_pv_money_{lid}|2]§!"
        money_now = f"§{col}{sign}[?{money_var(law)}|2]§!"
        inst = is_inst(law)
        effects_head = ("§YEffects§! (now » when the institution catches up with your draft):" if inst
                        else "§YEffects§! (now » with your draft):")
        key(f"WOC_ECON_{up}_TEXT", f"§{c}{t}§!")
        key(f"WOC_ECON_{up}_LEVEL_TEXT", f"§{c}[?woc_econ_pv_share_{lid}|1]%§!")
        key(f"WOC_ECON_{up}_MONEY_TEXT", f"§{c}[?woc_econ_pv_money_{lid}|2]§!")
        tip = [f"£woc_ico_{lid} §{c}{t}§!", LAW_NOTE_EN[lid], "",
               f"With your draft: §Y[?woc_econ_pv_share_{lid}|1]%§! of GDP, {money_pv} bn a month",
               f"In force: §Y[?woc_econ_share_{lid}|1]%§!, {money_now} bn a month",
               f"Bar: draft §Y[?woc_econ_tgt_{lid}|0]§!, goal §Y[?woc_econ_goal_{lid}|0]§!, in force §Y[?woc_econ_pct_{lid}|0]§!"]
        if inst:
            tip.append(f"£woc_ico_{lid} Institution level §YL[?woc_econ_il_{lid}|0]§!, [GetWocEconInst{lid.capitalize()}Trend]")
        tip += ["", effects_head] + line_effects(law, names, "Yearly GDP growth")
        tip += ["", "50 is the usual level: no bonus, no penalty. Click the bar to set the draft, then press Apply."]
        key(f"WOC_ECON_{up}_TOOLTIP", block(*tip))
        verb = "take" if law["kind"] == "income" else "cost"
        extra_unit = "+10 of the effect level" if inst else "+10% of level"
        extra = f" Each {extra_unit} gives: {mods_text(law)}." if law["mods"] else ""
        war = f" While the country is at war the cost is x{g(law['war'])}." if law.get("war") else ""
        solo = " Only human players have this line, other countries keep it at 50%." if not law.get("core", True) else ""
        if inst:
            inst_text = (f" An institution: the budget level sets a target stock ({INST_SLOPE} points of stock for every 1% away from 50%, "
                         f"counted from the expected stock of the country, never above the administrative cap). The stock moves toward it by at "
                         f"most {INST_UP} points a month up and {INST_DOWN} down, so it takes years. Effects follow the stock, not the budget level.")
            key(f"WOC_ECON_{up}_TOOLTIP_DELAYED", f"{t} {verb} {lo:g}% of GDP at 0% and {hi:g}% at 100%.{inst_text} {growth_text(law)}{extra}{war}{solo}")
            key(f"WOC_ECON_{up}_INST_TEXT", f"§HL[?woc_econ_il_{lid}|0]§!")
            key(f"WOC_ECON_{up}_INST_TOOLTIP", block(
                f"£woc_ico_{lid} §{c}{t}§!: institution",
                f"Level §YL[?woc_econ_il_{lid}|0]§! of 5, [GetWocEconInst{lid.capitalize()}Trend] (stock §Y[?woc_econ_stk_{lid}|0]§! of {INST_MAX}, a level every {INST_LEVEL}).",
                f"Expected for this country: [?woc_econ_e_{lid}|0]. Heading to: §Y[?woc_econ_tstk_{lid}|0]§!. Administrative cap: [?woc_econ_cap|0].",
                "", effects_head, *line_effects(law, names, "Yearly GDP growth"), "",
                f"The stock grows at most {INST_UP} points a month and falls at most {INST_DOWN}; focuses and decisions add to it directly."))
        else:
            key(f"WOC_ECON_{up}_TOOLTIP_DELAYED", f"{t} {verb} {lo:g}% of GDP at 0% and {hi:g}% at 100%. {growth_text(law)}{extra}{war}{solo}")
    # ---- кнопки и ставка
    key("WOC_ECON_APPLY_TEXT", "Apply budget")
    key("WOC_ECON_APPLY_TOOLTIP", block(
        "£woc_ico_apply §YApply the budget§!", "Your draft becomes the goal.", "",
        "§YRequirements§!:", "[GetWocEconReqLock]", "[GetWocEconReqDiff]", "",
        "§YConsequences§!:",
        "£woc_ico_balance Balance (bn a month): [?woc_econ_balance|+=2] » [?woc_econ_pv_balance|+=2]",
        "£woc_ico_gdp Yearly growth: [?woc_econ_growth_year|1]% » [?woc_econ_pv_growth|1]%",
        f"Levels in force move {INERTIA} points a month; the next change is locked for {LOCK_MONTHS} months. Budget Day (in [?woc_econ_bd_left|0] mo) lifts the lock."))
    key("WOC_ECON_RESET_TEXT", "Reset")
    key("WOC_ECON_RESET_TOOLTIP", block("§YReset the draft§!", "Puts the bars back to the goal you applied last.", "", "[GetWocEconReqDiff]"))
    key("WOC_ECON_PRINT_TEXT", "Print money")
    key("WOC_ECON_PRINT_TOOLTIP", block(
        "£woc_ico_print §YPrint money§!", "The central bank creates money for the treasury.", "",
        "§YRequirements§!:", "[GetWocEconReqPrint]", "",
        "§YConsequences§!:",
        f"£woc_ico_treasury Treasury: §G+[?woc_econ_print_amt|1]§! bn ({g(PRINT_PCT_GDP)}% of GDP)",
        f"£woc_ico_inflation Inflation: §R+{g(PRINT_INFL)}§! points at once",
        f"While you have debt, the money repays it first. Once in {PRINT_LOCK} months."))
    key("WOC_ECON_RATE_LABEL", "§YPolicy rate§!")
    key("WOC_ECON_RATE_VALUE", "§Y[?woc_econ_rate|1]%§!")
    key("WOC_ECON_RATE_ARROWS_TOOLTIP", block("§YPolicy rate§!: change by 1 point", "", "§YRequirements§!:", "[GetWocEconReqRate]"))
    key("WOC_ECON_RATE_TOOLTIP", block(
        "§YPolicy rate§!: §Y[?woc_econ_rate|1]%§! (neutral [?woc_econ_rate_n|1]%)", "The rate at which the central bank lends.", "",
        "§YRequirements§!:", "[GetWocEconReqRate]", "",
        "§YEach point above neutral§!:",
        f"£woc_ico_inflation Inflation target: §G-{g(RATE_INFL)}§!",
        f"£woc_ico_interest Interest on debt: §R+{g(RATE_INTEREST)}§!",
        f"£woc_ico_gdp Yearly GDP growth: §R-{g(RATE_GROWTH)}§!",
        "Below neutral the effects are reversed."))
    # ---- «Действует сейчас»
    key("WOC_ECON_EFFECTS_TEXT", "§YIn force now§!")
    inst_summary = [f"£woc_ico_{law['id']} {law['title']}: L[?woc_econ_il_{law['id']}|0] ([?woc_econ_stk_{law['id']}|0])" for law in inst_laws()]
    key("WOC_ECON_EFFECTS_TOOLTIP", block(
        "§YIn force now§!", "What the budget gives your country now (not the draft). Hover a line to see where it comes from.", "",
        "§YInstitutions§! (level, stock)", *inst_summary,
        f"Administrative capacity [?woc_econ_cap|0] of {INST_MAX}: no institution grows above it."))
    tiers = "; ".join(f"debt above {int(thr * 100)}% of GDP: " + ", ".join(
        f"{n} {v:+g}%" for k, n, _ in MODS for kk, v in eff.items() if kk == k) for thr, eff in DEBT_TIERS)
    key("WOC_ECON_EFFECTS_TOOLTIP_DELAYED", block(
        "§YBesides the bars§!",
        f"£woc_ico_debt {tiers}.",
        f"£woc_ico_debt Default aftermath: Stability {dp['stab']:+g}%, Construction speed {dp['build']:+g}%, Political power {dp['pp']:+g}%.",
        f"£woc_ico_inflation Inflation more than {INFL_FREE} points above the usual level, per point (up to {INFL_CAP}): Stability -{g(INFL_STAB_PENALTY)}%, Construction speed -{g(INFL_BUILD_PENALTY)}%, Political power -{g(PP_INFL)}%, Consumer goods +{g(INFL_CG)}%.",
        f"£mil_factory Factory output follows GDP growth: {g(OUT_PER_GROWTH)}% per point of yearly growth above (below) {g(GROWTH_BASE)}%, at most {OUT_CAP}% either way.",
        f"£woc_ico_ind Programs add their effects for {PROGRAM_MONTHS} months.",
        "Countries that are not human or major powers have only the numeric budget."))
    for fx, icon in FX_LINES:
        up = fx.upper()
        key(f"WOC_ECON_FX_{up}_TEXT", f"£{icon} {names[fx]}")
        key(f"WOC_ECON_FX_{up}_VALUE", fx_value(f"woc_econ_m_{fx}_pp", fx))
        tip = [f"£{icon} §Y{names[fx]}§!: {fx_value(f'woc_econ_m_{fx}_pp', fx)}", FX_NOTE_EN[fx]]
        sources = fx_sources(fx, law_names)
        if sources:
            tip += ["", "§YFrom the budget§! (now » with your draft):"] + sources
        if fx in OTHER_KEYS:
            tip.append(f"£woc_ico_debt Debt, default and inflation: {fx_value(f'woc_econ_fx_other_{fx}', fx)}")
        if fx == "out":
            tip += ["", f"£woc_ico_gdp GDP growth: {fx_value('woc_econ_fx_growth_out', fx)}",
                    f"£woc_ico_ind Programs (limit {OUT_CAP}% either way): {fx_value('woc_econ_fx_other_out', fx)}"]
        if fx == "pp":
            tip += ["", "It comes from high inflation, a default and the Reform program."]
        key(f"WOC_ECON_FX_{up}_TOOLTIP", block(*tip))
    # ---- тексты, зависящие от состояния (common/scripted_localisation)
    key("WOC_ECON_SL_LOCKED", "£trigger_no Budget locked: §Y[?woc_econ_apply_cd|0]§! mo")
    key("WOC_ECON_SL_UNLOCKED", "£trigger_yes You can change the budget")
    key("WOC_ECON_SL_TREASURY_DEBT", "debt is repaid first")
    key("WOC_ECON_SL_TREASURY_FREE", "free to spend")
    key("WOC_ECON_SL_DRAFT_NEW", "(§Ynot applied§!)")
    key("WOC_ECON_SL_DRAFT_MOVING", "(applied, phasing in)")
    key("WOC_ECON_SL_DRAFT_SAME", "(in force)")
    key("WOC_ECON_SL_REQ_LOCK_NO", "£trigger_no The budget is locked: [?woc_econ_apply_cd|0] mo left")
    key("WOC_ECON_SL_REQ_LOCK_YES", "£trigger_yes The budget is not locked")
    key("WOC_ECON_SL_REQ_DIFF_YES", "£trigger_yes The draft differs from the goal")
    key("WOC_ECON_SL_REQ_DIFF_NO", "£trigger_no The draft is the same as the goal")
    key("WOC_ECON_SL_REQ_PRINT_NO", "£trigger_no Money was printed recently: [?woc_econ_print_cd|0] mo left")
    key("WOC_ECON_SL_REQ_PRINT_YES", "£trigger_yes Money can be printed now")
    key("WOC_ECON_SL_REQ_RATE_PLANNED", "£trigger_no Planned economy: there is no policy rate")
    key("WOC_ECON_SL_REQ_RATE_NO", "£trigger_no The rate was changed recently: [?woc_econ_rate_cd|0] mo left")
    key("WOC_ECON_SL_REQ_RATE_YES", "£trigger_yes The rate can be changed now")
    for pr in PROGRAMS:
        pid, up = pr["id"], pr["id"].upper()
        cost, left, cd = f"[?woc_econ_prog_{pid}_cost|1]", f"[?woc_econ_prog_{pid}_left|0]", f"[?woc_econ_prog_{pid}_cd|0]"
        key(f"WOC_ECON_SL_{up}_WORKING", f"§Gactive§!: {left} mo")
        key(f"WOC_ECON_SL_{up}_PAUSE", f"pause: {cd} mo")
        key(f"WOC_ECON_SL_{up}_SHORT", f"§Yneed§! {cost} bn")
        key(f"WOC_ECON_SL_{up}_READY", f"§Gready§!: {cost} bn")
        key(f"WOC_ECON_SL_{up}_REQ_MONEY_NO", f"£trigger_no The treasury needs {cost} bn (it has [?woc_econ_treasury|1])")
        key(f"WOC_ECON_SL_{up}_REQ_MONEY_YES", f"£trigger_yes The treasury can pay {cost} bn (it has [?woc_econ_treasury|1])")
        key(f"WOC_ECON_SL_{up}_REQ_FREE_WORKING", f"£trigger_no Already running: {left} mo left")
        key(f"WOC_ECON_SL_{up}_REQ_FREE_PAUSE", f"£trigger_no On pause: {cd} mo left")
        key(f"WOC_ECON_SL_{up}_REQ_FREE_YES", "£trigger_yes Not running and not on pause")
    key("WOC_ECON_SL_TREND_DOWN", "§Rshrinking§!")
    key("WOC_ECON_SL_TREND_UP", "§Ggrowing§!")
    key("WOC_ECON_SL_TREND_FLAT", "steady")
    # ---- автопилот
    for aid, label in AUTOS:
        key(f"WOC_ECON_AUTO_{aid.upper()}_TEXT", label)
    common = "\\n\\nClick to switch it on or off. It works once every quarter (%d months); while it is on, your own changes to these lines are overwritten." % QUARTER_MONTHS
    for aid, body in (
        ("tax", "The income tax goal moves by 5 points each quarter: up while there is a deficit or the debt is above 60% of GDP, back down to 50% when the surplus is large enough. The draft bar follows the goal."),
        ("war", f"While the country is at war the military spending goal rises by 5 points each quarter, up to {AI_WAR_MILITARY_MAX}%. In peace it falls back by 5 points each quarter, down to {AI_PEACE_MILITARY}%. The draft bar follows the goal."),
        ("rate", f"The policy rate moves one point each quarter toward the neutral rate plus 1.5 points per point of inflation above the usual level (0 to {RATE_MAX}%). Planned economies have no policy rate."),
        ("apply", f"On Budget Day (every {BUDGET_MONTHS} months) the draft is applied at once, so you do not have to press Apply. Nothing happens when the draft equals the goal."),
    ):
        title = dict(AUTOS)[aid]
        key(f"WOC_ECON_AUTO_{aid.upper()}_TOOLTIP", f"§Y{title}§!\\nState: §Y[?woc_econ_auto_{aid}|0]§! (1 is on, 0 is off).\\n{body}{common}")
    key("woc_econ.1.t", "Default on the national debt")
    key("woc_econ.1.d", f"The debt has grown beyond what the creditors will carry. The government has announced that it cannot meet its obligations.\\n\\nHalf of the debt is written off. For the next {DEFAULT_QUARTERS} quarters lenders charge §R{DEFAULT_INTEREST}§! points more, stability is §R{dp['stab']}%§!, construction speed §R{dp['build']}%§!, political power §R{dp['pp']}%§! and yearly growth §R-{DEFAULT_GROWTH}§! point. The Debt tile of the budget window shows how long it lasts.")
    key("woc_econ.1.a", "The books are cleaner, the bill comes later.")
    # ---- правый блок: пресеты и программы
    key("WOC_ECON_SIDE_TITLE", "§YQuick budget§!")
    key("WOC_ECON_SIDE_TOOLTIP", "Presets fill the draft bars in one click. Programs are paid from the treasury and give effects that the budget bars do not give.")
    key("WOC_ECON_PRESETS_HEAD", "§HPresets§!")
    key("WOC_ECON_PRESETS_HEAD_TOOLTIP", "A preset sets all nine draft bars at once. You still decide when to press Apply, and any bar can be changed afterwards.")
    for p in PRESETS:
        up = p["id"].upper()
        key(f"WOC_ECON_PRESET_{up}_TEXT", p["title"])
        key(f"WOC_ECON_PRESET_{up}_TOOLTIP", preset_tip(p))
    key("WOC_ECON_PROGS_HEAD", "§HPrograms§!")
    key("WOC_ECON_PROGS_HEAD_TOOLTIP", block(
        f"A program costs a share of the annual GDP, taken from the treasury at once, works for {PROGRAM_MONTHS} months and then pauses for {PROGRAM_COOLDOWN} months.",
        "Light: §Ggreen§! ready, §Yyellow§! not enough money, blue working, grey pause.",
        "A country with debt has an empty treasury (debt is repaid first): repay it before buying. Printing money also fills the treasury."))
    for pr in PROGRAMS:
        pid, up = pr["id"], pr["id"].upper()
        name = pid.capitalize()
        key(f"WOC_ECON_PROG_{up}_TEXT", pr["title"])
        key(f"WOC_ECON_PROG_{up}_INFO", f"[GetWocEconProg{name}Status]")
        key(f"WOC_ECON_PROG_{up}_TOOLTIP", block(
            f"£woc_ico_{pid} §Y{pr['title']}§! program", PROG_NOTE_EN[pid], "",
            "§YRequirements§!:", f"[GetWocEconProg{name}Money]", f"[GetWocEconProg{name}Free]", "",
            "§YConsequences§!:",
            f"£woc_ico_treasury Treasury: §R-[?woc_econ_prog_{pid}_cost|1]§! bn ({g(pr['cost'])}% of the annual GDP)",
            f"For {PROGRAM_MONTHS} months:", *prog_effects(pr, names),
            f"Then a pause of {PROGRAM_COOLDOWN} months."))
    # ---- гайд
    key("WOC_ECON_HELP_BACK", "Back")
    key("WOC_ECON_HELP_NEXT", "Next")
    key("WOC_ECON_HELP_CLOSE", "Close")
    for n, (title, text) in enumerate(help_pages(), 1):
        key(f"WOC_ECON_HELP_{n}_TITLE", f"§Y{title}§!")
        key(f"WOC_ECON_HELP_{n}_TEXT", text)
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- textures

def icon_art():
    """Рисунки значков на холсте 72x72 (ICON_SIZE * ICON_DRAW): {id: функция(ImageDraw)}. Свои, простые, без чужих картинок."""
    gold, gold_d = (235, 195, 70, 255), (150, 115, 30, 255)
    green, red, blue = (105, 210, 105, 255), (222, 82, 70, 255), (80, 170, 240, 255)
    white, dark, clear = (240, 240, 240, 255), (30, 26, 18, 255), (0, 0, 0, 0)
    law_rgb = {law["id"]: tuple(law["rgb"]) + (255,) for law in LAWS}

    def star(d, cx, cy, r, r2, fill):
        import math
        pts = []
        for k in range(10):
            a = math.radians(-90 + 36 * k)
            rr = r if k % 2 == 0 else r2
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        d.polygon(pts, fill=fill)

    def letter_s(d, cx, cy, fill, width):
        d.arc((cx - 11, cy - 17, cx + 11, cy + 1), 90, 330, fill=fill, width=width)
        d.arc((cx - 11, cy - 1, cx + 11, cy + 17), 270, 150, fill=fill, width=width)

    def budget(d):
        d.ellipse((3, 3, 69, 69), fill=gold, outline=gold_d, width=5)
        letter_s(d, 36, 36, dark, 7)
        d.line((36, 14, 36, 58), fill=dark, width=5)

    def gdp(d):
        d.rectangle((8, 42, 22, 62), fill=blue)
        d.rectangle((29, 28, 43, 62), fill=green)
        d.rectangle((50, 8, 64, 62), fill=gold)
        d.line((4, 67, 68, 67), fill=white, width=5)

    def treasury(d):
        d.polygon([(22, 6), (50, 6), (44, 24), (28, 24)], fill=gold)
        d.ellipse((8, 22, 64, 70), fill=gold)
        d.rectangle((24, 20, 48, 27), fill=gold_d)
        letter_s(d, 36, 47, dark, 6)

    def debt(d):
        d.rounded_rectangle((3, 22, 44, 50), radius=13, outline=red, width=9)
        d.rounded_rectangle((28, 22, 69, 50), radius=13, outline=(170, 55, 46, 255), width=9)

    def balance(d):
        d.line((36, 8, 36, 62), fill=gold, width=6)
        d.line((12, 18, 60, 18), fill=gold, width=6)
        d.rectangle((20, 60, 52, 68), fill=gold)
        for cx in (14, 58):
            d.line((cx, 18, cx - 11, 40), fill=gold, width=3)
            d.line((cx, 18, cx + 11, 40), fill=gold, width=3)
            d.chord((cx - 13, 30, cx + 13, 52), 0, 180, fill=gold)
        d.ellipse((30, 3, 42, 15), fill=gold)

    def inflation(d):
        col = (242, 135, 50, 255)
        d.line([(5, 62), (25, 40), (39, 49), (56, 26)], fill=col, width=9, joint="curve")
        d.polygon([(42, 14), (68, 7), (63, 34)], fill=col)

    def income(d):
        d.rectangle((28, 4, 44, 30), fill=green)
        d.polygon([(14, 28), (58, 28), (36, 52)], fill=green)
        d.line([(7, 46), (7, 65), (65, 65), (65, 46)], fill=white, width=7)

    def spend(d):
        d.rectangle((28, 26, 44, 52), fill=red)
        d.polygon([(14, 30), (58, 30), (36, 5)], fill=red)
        d.line([(7, 46), (7, 65), (65, 65), (65, 46)], fill=white, width=7)

    def tax(d):
        col = law_rgb["tax"]
        d.ellipse((12, 6, 38, 32), fill=col)
        d.chord((3, 36, 47, 92), 180, 360, fill=col)
        d.ellipse((36, 36, 70, 70), fill=gold, outline=dark, width=4)
        d.line((53, 44, 53, 62), fill=dark, width=5)

    def corp(d):
        col = law_rgb["corp"]
        d.rectangle((52, 4, 62, 36), fill=col)
        for x in (6, 26, 46):
            d.polygon([(x, 38), (x, 20), (x + 20, 38)], fill=col)
        d.rectangle((6, 36, 66, 66), fill=col)
        for x in (14, 31, 48):
            d.rectangle((x, 46, x + 10, 56), fill=dark)

    def vat(d):
        col = law_rgb["vat"]
        d.arc((22, 4, 50, 42), 180, 360, fill=col, width=7)
        d.polygon([(13, 23), (59, 23), (65, 68), (7, 68)], fill=col)
        d.line((14, 34, 58, 34), fill=dark, width=3)

    def social(d):
        col, col2 = law_rgb["social"], (150, 225, 150, 255)
        for x, c in ((2, col2), (36, col)):
            d.ellipse((x + 7, 8, x + 29, 30), fill=c)
            d.chord((x, 34, x + 36, 78), 180, 360, fill=c)
            d.rectangle((x, 55, x + 36, 66), fill=c)

    def health(d):
        d.rounded_rectangle((4, 4, 68, 68), radius=15, fill=(52, 165, 100, 255))
        d.rectangle((28, 14, 44, 58), fill=white)
        d.rectangle((14, 28, 58, 44), fill=white)

    def edu(d):
        col = law_rgb["edu"]
        d.polygon([(18, 36), (54, 36), (54, 56), (36, 65), (18, 56)], fill=col)
        d.polygon([(2, 27), (36, 10), (70, 27), (36, 44)], fill=col)
        d.line((62, 30, 62, 54), fill=gold, width=4)
        d.ellipse((56, 50, 68, 64), fill=gold)

    def police(d):
        col = (205, 125, 110, 255)
        d.polygon([(36, 3), (65, 13), (62, 42), (36, 69), (10, 42), (7, 13)], fill=col)
        star(d, 36, 32, 18, 8, white)

    def military(d):
        star(d, 36, 39, 36, 15, law_rgb["military"])

    def invest(d):
        col = law_rgb["invest"]
        d.rectangle((16, 8, 27, 66), fill=col)
        d.rectangle((6, 8, 68, 18), fill=col)
        d.line((27, 34, 46, 18), fill=col, width=5)
        d.line((55, 18, 55, 40), fill=white, width=3)
        d.rectangle((45, 40, 65, 56), fill=gold)
        d.rectangle((6, 62, 40, 70), fill=col)

    def admin(d):
        col = (208, 194, 152, 255)
        d.polygon([(36, 3), (69, 24), (3, 24)], fill=col)
        for x in (9, 30, 51):
            d.rectangle((x, 29, x + 12, 55), fill=col)
        d.rectangle((4, 58, 68, 69), fill=col)

    def interest(d):
        col = (242, 142, 62, 255)
        d.ellipse((5, 5, 31, 31), outline=col, width=8)
        d.ellipse((41, 41, 67, 67), outline=col, width=8)
        d.line((59, 9, 13, 63), fill=col, width=9)

    def apply(d):
        d.line([(9, 38), (28, 57), (63, 16)], fill=white, width=13, joint="curve")

    def print_(d):
        col = (205, 205, 210, 255)
        d.rectangle((19, 4, 53, 24), fill=white)
        d.rounded_rectangle((5, 21, 67, 52), radius=7, fill=col)
        d.ellipse((52, 27, 62, 37), fill=green)
        d.rectangle((18, 40, 54, 68), fill=white, outline=dark, width=3)
        for y in (50, 59):
            d.line((25, y, 47, y), fill=dark, width=3)

    def gear(d):
        import math
        col = (238, 164, 62, 255)
        for k in range(8):
            a = math.radians(45 * k)
            px, py = 36 + 25 * math.cos(a), 36 + 25 * math.sin(a)
            qx, qy = -math.sin(a) * 8, math.cos(a) * 8
            ex, ey = math.cos(a) * 10, math.sin(a) * 10
            d.polygon([(px + qx, py + qy), (px + qx + ex, py + qy + ey), (px - qx + ex, py - qy + ey), (px - qx, py - qy)],
                      fill=col)
        d.ellipse((11, 11, 61, 61), fill=col)
        d.ellipse((26, 26, 46, 46), fill=clear)

    def rsc(d):
        col = (92, 188, 178, 255)
        d.rounded_rectangle((15, 4, 57, 68), radius=13, fill=col)
        for y in (20, 46):
            d.rectangle((11, y, 61, y + 7), fill=dark)

    def arm(d):
        col = (188, 182, 92, 255)
        for x in (7, 29, 51):
            d.polygon([(x, 30), (x + 7, 6), (x + 14, 30)], fill=col)
            d.rectangle((x, 30, x + 14, 56), fill=col)
            d.rectangle((x - 2, 59, x + 16, 66), fill=col)

    def adm(d):
        d.rectangle((8, 3, 50, 68), fill=white)
        for y in (15, 27, 39):
            d.line((16, y, 42, y), fill=(90, 90, 115, 255), width=4)
        d.line((43, 60, 66, 24), fill=blue, width=11)
        d.polygon([(36, 70), (39, 56), (49, 62)], fill=dark)

    def ws(d):
        d.line((12, 3, 12, 69), fill=white, width=7)
        d.polygon([(16, 7), (66, 15), (52, 27), (66, 39), (16, 45)], fill=red)

    def morale(d):
        col = (232, 82, 112, 255)
        d.ellipse((5, 9, 39, 43), fill=col)
        d.ellipse((33, 9, 67, 43), fill=col)
        d.polygon([(7, 33), (65, 33), (36, 68)], fill=col)

    def train(d):
        d.ellipse((4, 4, 68, 68), fill=(150, 200, 240, 255), outline=white, width=6)
        d.line((36, 36, 36, 15), fill=dark, width=7)
        d.line((36, 36, 53, 45), fill=dark, width=7)

    art = {"budget": budget, "gdp": gdp, "treasury": treasury, "debt": debt, "balance": balance, "inflation": inflation,
           "income": income, "spend": spend, "tax": tax, "corp": corp, "vat": vat, "social": social, "health": health,
           "edu": edu, "police": police, "military": military, "invest": invest, "admin": admin, "interest": interest,
           "apply": apply, "print": print_, "ind": gear, "rsc": rsc, "arm": arm, "adm": adm, "ws": ws, "morale": morale,
           "train": train}
    assert list(art) == ICON_IDS
    return art


def write_textures():
    from PIL import Image, ImageDraw
    d = os.path.join(ROOT, "gfx", "interface", "woc_economy")
    os.makedirs(d, exist_ok=True)
    for old in os.listdir(d):
        if old.startswith("slider_"):
            os.remove(os.path.join(d, old))

    def arrow(direction, path):
        # треугольник цвета заголовка на тёмной кнопке 22x22
        im = Image.new("RGBA", (ARROW_W, BAR_H), (43, 36, 24, 255))
        px = im.load()
        for x in range(ARROW_W):
            for y in range(BAR_H):
                if x in (0, ARROW_W - 1) or y in (0, BAR_H - 1):
                    px[x, y] = (107, 90, 58, 255)
        cx, cy = ARROW_W // 2, BAR_H // 2
        for dx in range(-4, 5):
            n = (dx + 4) if direction == "left" else (4 - dx)   # 0 у острия, 8 у основания
            half = min(6, n * 6 // 8 + (1 if n else 0))
            for dy in range(-half, half + 1):
                px[cx + dx, cy + dy] = (217, 188, 106, 255)
        im.save(path, format="TGA")

    arrow("left", os.path.join(d, "arrow_left.tga"))
    arrow("right", os.path.join(d, "arrow_right.tga"))

    # кнопка «?» HELP_SIZE x HELP_SIZE: та же плашка, что у стрелок, и знак вопроса 5x7 пикселей, увеличенный вдвое
    im = Image.new("RGBA", (HELP_SIZE, HELP_SIZE), (43, 36, 24, 255))
    px = im.load()
    for x in range(HELP_SIZE):
        for y in range(HELP_SIZE):
            if x in (0, HELP_SIZE - 1) or y in (0, HELP_SIZE - 1):
                px[x, y] = (107, 90, 58, 255)
    glyph = [".XXX.", "X...X", "....X", "...X.", "..X..", ".....", "..X.."]
    ox, oy = (HELP_SIZE - 10) // 2, (HELP_SIZE - 14) // 2
    for gy, row in enumerate(glyph):
        for gx, ch in enumerate(row):
            if ch == "X":
                for dx in range(2):
                    for dy in range(2):
                        px[ox + gx * 2 + dx, oy + gy * 2 + dy] = (217, 188, 106, 255)
    im.save(os.path.join(d, "help.tga"), format="TGA")

    # кнопка закрыть HELP_SIZE x HELP_SIZE: та же плашка и крестик 7x7 пикселей, увеличенный вдвое
    im = Image.new("RGBA", (HELP_SIZE, HELP_SIZE), (43, 36, 24, 255))
    px = im.load()
    for x in range(HELP_SIZE):
        for y in range(HELP_SIZE):
            if x in (0, HELP_SIZE - 1) or y in (0, HELP_SIZE - 1):
                px[x, y] = (107, 90, 58, 255)
    ox = oy = (HELP_SIZE - 14) // 2
    for gy in range(7):
        for gx in range(7):
            if gx == gy or gx + gy == 6:
                for dx in range(2):
                    for dy in range(2):
                        px[ox + gx * 2 + dx, oy + gy * 2 + dy] = (217, 188, 106, 255)
    im.save(os.path.join(d, "close.tga"), format="TGA")

    # кнопка открытия OPEN_W x OPEN_H: плашка с двойной рамкой и знак доллара 5x9 пикселей, увеличенный втрое
    im = Image.new("RGBA", (OPEN_W, OPEN_H), (43, 36, 24, 255))
    px = im.load()
    for x in range(OPEN_W):
        for y in range(OPEN_H):
            if x in (0, OPEN_W - 1) or y in (0, OPEN_H - 1):
                px[x, y] = (107, 90, 58, 255)
            elif x in (2, OPEN_W - 3) or y in (2, OPEN_H - 3):
                if 2 <= x <= OPEN_W - 3 and 2 <= y <= OPEN_H - 3:
                    px[x, y] = (62, 52, 34, 255)
    glyph = ["..X..", ".XXXX", "X.X..", "X.X..", ".XXX.", "..X.X", "..X.X", "XXXX.", "..X.."]
    ox, oy = (OPEN_W - 15) // 2, (OPEN_H - 27) // 2
    for gy, row in enumerate(glyph):
        for gx, ch in enumerate(row):
            if ch == "X":
                for dx in range(3):
                    for dy in range(3):
                        px[ox + gx * 3 + dx, oy + gy * 3 + dy] = (217, 188, 106, 255)
    im.save(os.path.join(d, "open.tga"), format="TGA")

    # жёлоб полоски 204x22: рамка, тёмное дно, риски каждые 5%, длинная риска на 50%
    im = Image.new("RGBA", (TRACK_W, BAR_H), (24, 24, 24, 240))
    px = im.load()
    for x in range(TRACK_W):
        for y in range(BAR_H):
            if x in (0, TRACK_W - 1) or y in (0, BAR_H - 1):
                px[x, y] = (110, 110, 110, 255)
    for b in range(1, BLOCKS):
        x = TRACK_PAD + b * BLOCK_W - 1
        length = 9 if b == 10 else 4
        for y in range(BAR_H - 1 - length, BAR_H - 1):
            px[x, y] = (90, 90, 90, 255)
    im.save(os.path.join(d, "track.tga"), format="TGA")

    # прозрачная кнопка-зона 4x22: почти невидимая, чтобы клики попадали в неё
    im = Image.new("RGBA", (ZONE_W, BAR_H), (255, 255, 255, 3))
    im.save(os.path.join(d, "hit.tga"), format="TGA")

    # маленькая кнопка BTN_W x BTN_H: та же тёмная плашка с рамкой цвета заголовка, что у стрелок
    im = Image.new("RGBA", (BTN_W, BTN_H), (43, 36, 24, 255))
    px = im.load()
    for x in range(BTN_W):
        for y in range(BTN_H):
            if x in (0, BTN_W - 1) or y in (0, BTN_H - 1):
                px[x, y] = (107, 90, 58, 255)
            elif y == 1:
                px[x, y] = (62, 52, 34, 255)         # светлая полоска под верхней рамкой
    im.save(os.path.join(d, "btn.tga"), format="TGA")

    # кнопки строки действий и программ: та же плашка с рамкой, что у маленькой кнопки, у «Применить» зелёная
    def plate(path, width, height, fill, border, shine=None, accent=None, top=None):
        im = Image.new("RGBA", (width, height), fill)
        px = im.load()
        if top:                         # мягкий градиент сверху вниз от top к fill
            for y in range(height):
                k = y / max(1, height - 1)
                col = tuple(round(top[i] * (1 - k) + fill[i] * k) for i in range(4))
                for x in range(width):
                    px[x, y] = col
        for x in range(width):
            for y in range(height):
                if x in (0, width - 1) or y in (0, height - 1):
                    px[x, y] = border
                elif accent and x <= 4:
                    px[x, y] = accent
                elif shine and y == 1:
                    px[x, y] = shine
        im.save(os.path.join(d, path), format="TGA")

    plate("btn_apply.tga", APPLY_W, BIG_BTN_H, (34, 62, 34, 255), (112, 172, 90, 255), shine=(74, 120, 62, 255))
    plate("btn_reset.tga", RESET_W, BIG_BTN_H, (43, 36, 24, 255), (107, 90, 58, 255), shine=(62, 52, 34, 255))
    plate("btn_print.tga", PRINT_W, BIG_BTN_H, (43, 36, 24, 255), (107, 90, 58, 255), shine=(62, 52, 34, 255))
    plate("btn_prog.tga", PROG_BTN_W, PROG_BTN_H, (43, 36, 24, 255), (107, 90, 58, 255), shine=(62, 52, 34, 255))
    # плашки: заголовок окна, плитки с числами, полосы разделов (слева цветной край: зелёный доходы, красный расходы)
    plate("title.tga", TOTAL_W - 12, TITLE_BAR_H, (28, 23, 15, 245), (150, 126, 76, 255), top=(62, 52, 32, 245))
    plate("tile.tga", TILE_W, TILE_H, (22, 22, 24, 235), (107, 90, 58, 255), shine=(52, 46, 34, 235))
    plate("sec_income.tga", PANEL_W - 10, SECTION_H, (34, 30, 22, 235), (84, 72, 46, 255), accent=(95, 185, 90, 255))
    plate("sec_spend.tga", PANEL_W - 10, SECTION_H, (34, 30, 22, 235), (84, 72, 46, 255), accent=(205, 82, 70, 255))
    plate("sec_side.tga", SIDE_W - 8, SECTION_H, (34, 30, 22, 235), (84, 72, 46, 255), accent=(200, 168, 92, 255))
    for iid, art in icon_art().items():
        big = Image.new("RGBA", (ICON_SIZE * ICON_DRAW, ICON_SIZE * ICON_DRAW), (0, 0, 0, 0))
        art(ImageDraw.Draw(big))
        big.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS).save(os.path.join(d, f"ico_{iid}.tga"), format="TGA")

    # прозрачные области для кликов и подсказок: поверх чекбокса автопилота и поверх значка тренда
    Image.new("RGBA", (AUTO_HIT_W, AUTO_HIT_H), (255, 255, 255, 3)).save(os.path.join(d, "hit_wide.tga"), format="TGA")
    Image.new("RGBA", (LIGHT_SIZE, LIGHT_SIZE), (255, 255, 255, 3)).save(os.path.join(d, "hit_small.tga"), format="TGA")

    # значок тренда института: TREND_FRAMES кадров 14x14, состояние s занимает кадры 2s и 2s+1: 0 ровно (чёрточка),
    # 1 растёт (стрелка вверх, зелёная), 2 падает (стрелка вниз, красная)
    im = Image.new("RGBA", (LIGHT_SIZE * TREND_FRAMES, LIGHT_SIZE), (0, 0, 0, 0))
    px = im.load()
    for f in range(TREND_FRAMES):
        st = f // 2
        col = [(150, 150, 150, 255), (110, 220, 110, 255), (225, 90, 80, 255)][st]
        ox = f * LIGHT_SIZE
        if st == TREND_FLAT:
            for x in range(3, 11):
                for y in (6, 7):
                    px[ox + x, y] = col
        else:
            for row in range(7):
                half = row if st == TREND_UP else 6 - row
                for dx in range(-half, half + 1):
                    px[ox + 6 + dx, 3 + row] = col
    im.save(os.path.join(d, "trend.tga"), format="TGA")

    # чекбокс: CHECK_FRAMES кадров 18x18 подряд, состояние s занимает кадры 2s и 2s+1: 0 пустой, 1 с галочкой
    im = Image.new("RGBA", (CHECK_SIZE * CHECK_FRAMES, CHECK_SIZE), (0, 0, 0, 0))
    px = im.load()
    for f in range(CHECK_FRAMES):
        for x in range(CHECK_SIZE):
            for y in range(CHECK_SIZE):
                edge = x in (0, CHECK_SIZE - 1) or y in (0, CHECK_SIZE - 1)
                px[f * CHECK_SIZE + x, y] = (150, 150, 150, 255) if edge else (24, 24, 24, 255)
    tick = [(4, 9), (5, 10), (6, 11), (7, 12), (8, 11), (9, 10), (10, 9), (11, 8), (12, 7), (13, 6)]
    for f in range(CHECK_FRAMES):
        if f // 2 != 1:
            continue
        for x, y in tick:
            for dy in (0, 1):
                px[f * CHECK_SIZE + x, y + dy] = (110, 220, 110, 255)
    im.save(os.path.join(d, "check.tga"), format="TGA")

    # светофор: LIGHT_FRAMES кадров 14x14 подряд (круг с тёмной каймой), состояние s занимает кадры 2s и 2s+1:
    # 0 зелёный, 1 жёлтый, 2 красный, 3 синий, 4 серый
    colors = [(70, 200, 70), (235, 200, 50), (220, 60, 50), (70, 140, 235), (120, 120, 120)]
    im = Image.new("RGBA", (LIGHT_SIZE * LIGHT_FRAMES, LIGHT_SIZE), (0, 0, 0, 0))
    px = im.load()
    c = (LIGHT_SIZE - 1) / 2
    for f in range(LIGHT_FRAMES):
        r, g_, b = colors[f // 2]
        for x in range(LIGHT_SIZE):
            for y in range(LIGHT_SIZE):
                dist = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
                if dist <= LIGHT_SIZE / 2 - 0.5:
                    px[f * LIGHT_SIZE + x, y] = (r // 3, g_ // 3, b // 3, 255) if dist > LIGHT_SIZE / 2 - 2 else (r, g_, b, 255)
    im.save(os.path.join(d, "light.tga"), format="TGA")

    # заливка: полоса из FRAMES кадров 10x20; состояние s (кадры 2s и 2s+1) закрашивает s процентов (2 px на процент)
    for law in LAWS:
        r, g, b = law["rgb"]
        im = Image.new("RGBA", (BLOCK_W * FRAMES, BAR_H - 2), (0, 0, 0, 0))
        px = im.load()
        for f in range(FRAMES):
            for x in range((f // 2) * STEP_PX):
                for y in range(BAR_H - 2):
                    col = (r, g, b, 255)
                    if y in (0, BAR_H - 3):
                        col = (min(255, r + 30), min(255, g + 30), min(255, b + 30), 255)
                    px[f * BLOCK_W + x, y] = col
            if f // 2 == FILL_STATES - 1:      # полный блок: тёмная черта справа, видны границы по 5%
                for y in range(BAR_H - 2):
                    px[f * BLOCK_W + BLOCK_W - 1, y] = (r // 2, g // 2, b // 2, 255)
        im.save(os.path.join(d, f"fill_{law['id']}.tga"), format="TGA")


def sprites():
    """Все спрайты окна: (имя, файл, кадров, это кнопка). Значки получают legacy_lazy_load = no, чтобы работали в тексте."""
    plates = [("GFX_woc_title", "title.tga"), ("GFX_woc_tile", "tile.tga"), ("GFX_woc_sec_income", "sec_income.tga"),
              ("GFX_woc_sec_spend", "sec_spend.tga"), ("GFX_woc_sec_side", "sec_side.tga")]
    buttons = [("GFX_woc_arrow_left", "arrow_left.tga"), ("GFX_woc_arrow_right", "arrow_right.tga"), ("GFX_woc_help", "help.tga"),
               ("GFX_woc_close", "close.tga"), ("GFX_woc_open", "open.tga"), ("GFX_woc_btn", "btn.tga"),
               ("GFX_woc_btn_apply", "btn_apply.tga"), ("GFX_woc_btn_reset", "btn_reset.tga"),
               ("GFX_woc_btn_print", "btn_print.tga"), ("GFX_woc_btn_prog", "btn_prog.tga")]
    other = [("GFX_woc_hit_wide", "hit_wide.tga", 1), ("GFX_woc_hit_small", "hit_small.tga", 1),
             ("GFX_woc_trend", "trend.tga", TREND_FRAMES), ("GFX_woc_track", "track.tga", 1), ("GFX_woc_hit", "hit.tga", 1),
             ("GFX_woc_check", "check.tga", CHECK_FRAMES), ("GFX_woc_light", "light.tga", LIGHT_FRAMES)]
    return ([(n, f, 1, False) for n, f in plates] + [(n, f, 1, True) for n, f in buttons]
            + [(n, f, fr, False) for n, f, fr in other]
            + [(f"GFX_woc_fill_{law['id']}", f"fill_{law['id']}.tga", FRAMES, False) for law in LAWS]
            + [(f"GFX_woc_ico_{i}", f"ico_{i}.tga", 1, False) for i in ICON_IDS])


def gen_gfx():
    o = ["# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.", "spriteTypes = {", ""]
    for n, f, frames, button in sprites():
        o += ["\tspriteType = {", f'\t\tname = "{n}"', f'\t\ttexturefile = "gfx/interface/woc_economy/{f}"']
        if frames > 1:
            o.append(f"\t\tnoOfFrames = {frames}")
        if button:
            o.append(f'\t\teffectFile = "{BUTTON_FX}"')
        if n.startswith("GFX_woc_ico_"):
            o.append("\t\tlegacy_lazy_load = no")
        o += ["\t}", ""]
    o.append("}")
    return "\n".join(o) + "\n"


def _load_gdp_data():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "woc_gdp_1988.py")
    spec = importlib.util.spec_from_file_location("woc_gdp_1988", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def gen_gdp_effects():
    """Стартовый ВВП страны по тегу (млрд долларов по ППС, 1988): effect woc_econ_seed_gdp, один раз при инициализации."""
    d = _load_gdp_data()
    o = ["# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.",
         "# Starting GDP by tag, billions of USD at purchasing power parity, 1988. Data and sources: tools/woc_gdp_1988.py.",
         f"# Tags that are not listed keep the old placeholder ({d.GDP_STUB}); the floor is {d.GDP_FLOOR} (variable precision, about three decimals).",
         "", "woc_econ_seed_gdp = {"]
    first = True
    for tag, (val, src, _) in sorted(d.GDP_1988.items(), key=lambda kv: -kv[1][0]):
        o.append(f"\t{'if' if first else 'else_if'} = {{ limit = {{ original_tag = {tag} }} "
                 f"set_variable = {{ var = woc_econ_gdp value = {g(max(val, d.GDP_FLOOR))} }} }}")
        first = False
    o += ["}", ""]
    o += gen_factory_effects()
    return "\n".join(o)


def gen_factory_effects():
    """ВВП от зданий: раз в месяц двигаем ВВП на долю изменения числа фабрик в контролируемых штатах. Без циклов по провинциям."""
    return [
        "# GDP and buildings (version 13). One country-scope game variable, no state loops.",
        "# num_of_controlled_factories counts civilian, military and naval factories in controlled states, so trade deals do not move GDP.",
        f"#   d GDP = GDP * {g(FAC_ELASTICITY)} * (now - previous) / (previous + {g(FAC_SMOOTH)}), capped at {g(FAC_MAX_SHARE * 100)}% of GDP a month.",
        "",
        "woc_econ_gdp_buildings = {",
        "\tset_temp_variable = { t_cd = num_of_controlled_factories }",
        "\tsubtract_from_temp_variable = { t_cd = woc_econ_fac }",
        f"\tclamp_temp_variable = {{ var = t_cd min = -{g(FAC_MAX_DELTA)} max = {g(FAC_MAX_DELTA)} }}",
        f"\tmultiply_temp_variable = {{ t_cd = {g(FAC_ELASTICITY)} }}",
        "\tmultiply_temp_variable = { t_cd = woc_econ_gdp }",
        "\tset_temp_variable = { t_cn = woc_econ_fac }",
        f"\tadd_to_temp_variable = {{ t_cn = {g(FAC_SMOOTH)} }}",
        "\tdivide_temp_variable = { t_cd = t_cn }",
        "\tset_temp_variable = { t_cl = woc_econ_gdp }",
        f"\tmultiply_temp_variable = {{ t_cl = {g(FAC_MAX_SHARE)} }}",
        "\tset_temp_variable = { t_cm = t_cl }",
        "\tmultiply_temp_variable = { t_cm = -1 }",
        "\tif = { limit = { check_variable = { t_cd > t_cl } } set_temp_variable = { t_cd = t_cl } }",
        "\tif = { limit = { check_variable = { t_cd < t_cm } } set_temp_variable = { t_cd = t_cm } }",
        "\tadd_to_variable = { woc_econ_gdp = t_cd }",
        "\tset_variable = { var = woc_econ_bld_gain value = t_cd }",
        "\tset_variable = { var = woc_econ_fac value = num_of_controlled_factories }",
        "}",
        "",
    ]


def gen_yml_ru():
    """Русская локализация: текст в tools/woc_economy_ru.py, числа из констант этого модуля."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "woc_economy_ru.py")
    spec = importlib.util.spec_from_file_location("woc_economy_ru", path)
    ru = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ru)
    return ru.build(sys.modules[__name__] if __name__ in sys.modules else _self_module())


def _self_module():
    import types
    m = types.ModuleType("woc_economy_gui_gen_self")
    m.__dict__.update(globals())
    return m


OUTPUTS = {
    "interface/woc_economy.gui": (gen_gui, "ascii"),
    "interface/woc_economy.gfx": (gen_gfx, "ascii"),
    "common/scripted_guis/woc_economy_scripted_gui.txt": (gen_scripted_gui, "ascii"),
    "common/scripted_effects/woc_economy_law_effects.txt": (gen_law_effects, "ascii"),
    "common/scripted_effects/woc_economy_calc_effects.txt": (gen_calc_effects, "ascii"),
    "common/scripted_effects/woc_economy_quick_effects.txt": (gen_quick_effects, "ascii"),
    "common/scripted_effects/woc_economy_inst_effects.txt": (gen_inst_effects, "ascii"),
    "common/scripted_effects/woc_economy_gdp_effects.txt": (gen_gdp_effects, "ascii"),
    "common/dynamic_modifiers/woc_economy_dynamic_modifiers.txt": (gen_dynamic_modifiers, "ascii"),
    "common/scripted_localisation/woc_economy_scripted_loc.txt": (gen_scripted_loc, "ascii"),
    "localisation/english/woc_economy_l_english.yml": (gen_yml, "utf-8-sig"),
    "localisation/russian/woc_economy_l_russian.yml": (gen_yml_ru, "utf-8-sig"),
}
HAND_EFFECTS = "common/scripted_effects/woc_economy_effects.txt"
HAND_EVENTS = "events/woc_economy_events.txt"
SCRIPT_FILES = [HAND_EFFECTS, "common/on_actions/woc_economy_on_actions.txt", HAND_EVENTS]


def _all_text():
    t = {rel: fn() for rel, (fn, _) in OUTPUTS.items() if rel.endswith(".txt") or rel.endswith(".yml")}
    for rel in SCRIPT_FILES:
        with open(os.path.join(ROOT, rel), encoding="ascii") as fh:
            t[rel] = fh.read()
    return t


def check_effects():
    """Статическая сверка: вызовы woc_econ_* определены, константы рукописного файла совпадают с генератором,
    переменные из локализации и модификатора где-то задаются."""
    import re
    texts = _all_text()
    bad = []
    defined = set()
    for rel in list(texts):
        if "/scripted_effects/" in rel:
            defined |= set(re.findall(r"^(woc_econ_\w+) = \{", texts[rel], re.M))
    for rel, t in texts.items():
        if rel.endswith(".yml") or "dynamic_modifiers" in rel:
            continue
        for call in re.findall(r"\b(woc_econ_\w+) = yes", t):
            if call not in defined:
                bad.append(f"{rel}: effect {call} is not defined")
    hand = texts[HAND_EFFECTS]
    need = [
        f"limit = {{ check_variable = {{ woc_econ_q > {QUARTER_MONTHS - 1} }} }}",
        f"limit = {{ check_variable = {{ woc_econ_budget_month > {BUDGET_MONTHS - 1} }} }}",
        f"set_variable = {{ var = woc_econ_bd_left value = {BUDGET_MONTHS} }}",
        f"add_to_variable = {{ woc_econ_infl = t_t }}",
        f"multiply_temp_variable = {{ t_t = {g(DEFICIT_INFL)} }}",
        f"multiply_temp_variable = {{ t_r = {g(RATE_INFL)} }}",
        f"multiply_temp_variable = {{ t_t = {g(INFL_SMOOTH)} }}",
        f"max = {RATE_MAX} }}",
        f"set_variable = {{ var = woc_econ_rate_cd value = {LOCK_MONTHS} }}",
        f"subtract_from_variable = {{ woc_econ_cycle = {g(CYCLE_DECAY)} }}",
        f"set_variable = {{ var = woc_econ_debt_cap value = {g(DEBT_CAP)} }}",
        f"set_variable = {{ var = woc_econ_debt_cap value = {g(DEBT_CAP_RESERVE)} }}",
        f"multiply_variable = {{ woc_econ_debt = {g(DEFAULT_HAIRCUT)} }}",
        f"multiply_variable = {{ woc_econ_debt_ratio = {g(DEFAULT_HAIRCUT)} }}",
        "check_variable = { woc_econ_goal_tax > 50 }",
        "set_temp_variable = { t_b = woc_econ_balance }",
        "multiply_temp_variable = { t_b = 1000 }",
        "set_temp_variable = { t_g = woc_econ_gdp }",
        f"multiply_temp_variable = {{ t_g = {g(AI_TAX_RELAX_PERMILLE)} }}",
        "check_variable = { t_b > t_g }",
        "clamp_variable = { var = woc_econ_goal_tax min = 50 max = 75 }",
        f"set_variable = {{ var = woc_econ_default_q value = {DEFAULT_QUARTERS} }}",
        f"set_variable = {{ var = woc_econ_print_cd value = {PRINT_LOCK} }}",
        f"add_to_variable = {{ woc_econ_infl = {g(PRINT_INFL)} }}",
        f"multiply_temp_variable = {{ t_p = {g(AI_PRINT_DEBT)} }}",
        f"check_variable = {{ t_a < {AI_PRINT_EXCESS} }}",
        f"check_variable = {{ woc_econ_goal_military < {AI_WAR_MILITARY_MAX} }}",
        f"clamp_variable = {{ var = woc_econ_goal_military min = 0 max = {AI_WAR_MILITARY_MAX} }}",
        f"check_variable = {{ woc_econ_goal_military > {AI_PEACE_MILITARY} }}",
        f"clamp_variable = {{ var = woc_econ_goal_military min = {AI_PEACE_MILITARY} max = {AI_WAR_MILITARY_MAX} }}",
        "woc_econ_rule_war = yes",
        "woc_econ_rule_rate = yes",
        "woc_econ_auto_quarter = yes",
        "woc_econ_ai_quarter = yes",
        "limit = { check_variable = { woc_econ_auto_apply = 1 } }",
        "woc_econ_apply = yes",
        "set_variable = { var = woc_econ_tgt_military value = woc_econ_goal_military }",
        "set_variable = { var = woc_econ_tgt_tax value = woc_econ_goal_tax }",
        "woc_econ_fill_military = yes",
        "woc_econ_fill_tax = yes",
        "woc_econ_calc_quick = yes",
        "woc_econ_progs_month = yes",
    ]
    for pr in PROGRAMS:
        for k in ("left", "cd"):
            need.append(f"set_variable = {{ var = woc_econ_prog_{pr['id']}_{k} value = 0 }}")
    for auto_id, _ in AUTOS:
        need.append(f"set_variable = {{ var = woc_econ_auto_{auto_id} value = 0 }}")
        need.append(f"set_variable = {{ var = woc_econ_autof_{auto_id} value = {frame_value(0)} }}")
    for auto_id in ("tax", "war", "rate"):
        need.append(f"limit = {{ check_variable = {{ woc_econ_auto_{auto_id} = 1 }} }}")
    for n in need:
        if n not in hand:
            bad.append(f"hand effects: no '{n}'")
    # событие «дефолт»: пространство имён, id, is_triggered_only, вызов из эффекта, ключи локализации
    ev = texts[HAND_EVENTS]
    for n in ("add_namespace = woc_econ", "id = woc_econ.1", "is_triggered_only = yes"):
        if n not in ev:
            bad.append(f"events: no '{n}'")
    if "country_event = { id = woc_econ.1 }" not in hand:
        bad.append("hand effects: no call of event woc_econ.1")
    yml = OUTPUTS["localisation/english/woc_economy_l_english.yml"][0]()
    for key in ("woc_econ.1.t", "woc_econ.1.d", "woc_econ.1.a"):
        if f" {key}:0 " not in yml:
            bad.append(f"localisation: no key {key}")
    # переменные, которые читает локализация и модификатор, должны где-то задаваться
    setters = "\n".join(texts[r] for r in texts if r.endswith(".txt") and "scripted_effects" in r)
    used = set()
    for rel in OUTPUTS:
        if rel.endswith(".yml") or "dynamic_modifiers" in rel:
            used |= set(re.findall(r"\[\?(woc_econ_\w+)\|", OUTPUTS[rel][0]()))
            used |= set(re.findall(r"= (woc_econ_\w+)$", OUTPUTS[rel][0](), re.M))
        if "/scripted_localisation/" in rel:        # триггеры текстов в квадратных скобках
            used |= set(re.findall(r"check_variable = \{ (woc_econ_\w+) [<>]", OUTPUTS[rel][0]()))
            used |= set(re.findall(r"[<>] (woc_econ_\w+) \}", OUTPUTS[rel][0]()))
    for v in sorted(used):
        if not re.search(rf"(var = {v} |\b{v} = |\b{v} =)", setters):
            bad.append(f"variable {v} is read but never set")
    return bad


def main(argv):
    if "--textures" in argv:
        write_textures()
        print("textures written")
    if "--write" in argv:
        for rel, (fn, enc) in OUTPUTS.items():
            os.makedirs(os.path.dirname(os.path.join(ROOT, rel)), exist_ok=True)
            with open(os.path.join(ROOT, rel), "w", encoding=enc, newline="\n") as f:
                f.write(fn())
        print("written:", ", ".join(OUTPUTS))
    if "--check" in argv:
        bad = []
        for rel, (fn, enc) in OUTPUTS.items():
            p = os.path.join(ROOT, rel)
            cur = open(p, encoding=enc).read() if os.path.exists(p) else None
            if cur != fn():
                bad.append(rel)
        bad += ["effects: " + b for b in check_effects()]
        if bad:
            print("расхождения:", *bad, sep="\n  ")
            return 1
        print("woc_economy: файлы совпадают с генератором")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
