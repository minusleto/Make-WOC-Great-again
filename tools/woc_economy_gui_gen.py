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
Заливку рисуют 20 иконок-блоков по 5% (10 px); кадр иконки (0..5) берётся из переменной
woc_econ_fr_<закон>_<блок> через properties = { frame = ... }, то есть шаг заливки 1%.
"""
import os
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
FRAMES = 6                  # кадры заливки: 0 пусто, 1..5 = 1..5 шагов блока
ARROW_W = 22
PANEL_W = 600
BAR_W = 680
# колонки таблицы (x внутри панели)
COL_NAME_X, COL_NAME_W = 12, 170
COL_ARL_X = 186
TRACK_X = 214
COL_ARR_X = TRACK_X + TRACK_W + 4          # 422
COL_SHARE_X, COL_SHARE_W = 448, 52
COL_MONEY_X, COL_MONEY_W = 516, 76
ROW_Y0, ROW_STEP = 62, 40
CHECK_SIZE = 18             # чекбокс автопилота: кадр 18x18, два кадра (0 пусто, 1 с галочкой)
AUTO_X0, AUTO_STEP = 10, 146
# автопилот игрока: id (переменная woc_econ_auto_<id>, 0/1), подпись на кнопке
AUTOS = [("tax", "Auto taxes"), ("war", "War footing"), ("rate", "Auto rate"), ("apply", "Auto apply")]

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
    dict(id="corp", title="Corporate tax", code="O", rgb=(235, 135, 45), base=2, span=8, kind="income",
         growth=-0.02, mods={"build": -0.1}),
    dict(id="vat", title="Consumption tax", code="O", rgb=(190, 150, 90), base=1.75, span=6, kind="income",
         growth=-0.005, mods={"stab": -0.04, "cg": -0.05}, core=False),
    dict(id="social", title="Social spending", code="G", rgb=(80, 200, 90), base=4, span=8, kind="expense",
         growth=0, mods={"stab": 0.05, "cg": 0.03}),
    dict(id="health", title="Healthcare", code="G", rgb=(120, 215, 160), base=1, span=3, kind="expense",
         growth=0.005, mods={"stab": 0.03}, core=False),
    dict(id="edu", title="Education and science", code="C", rgb=(150, 130, 235), base=0.5, span=1.5, kind="expense",
         growth=0.01, mods={"res": 0.2}, core=False),
    dict(id="police", title="Security services", code="R", rgb=(160, 110, 110), base=0.5, span=1, kind="expense",
         growth=-0.01, mods={"stab": 0.06}, core=False),
    dict(id="military", title="Military spending", code="R", rgb=(210, 70, 60), base=2, span=4, kind="expense",
         growth=0, mods={"ws": 0.08, "morale": 0.1, "train": -0.1}, war=WAR_COST),
    dict(id="invest", title="Investment", code="C", rgb=(80, 170, 240), base=0, span=8, kind="expense",
         growth=0.03, mods={"build": 0.2, "res": 0.1}),
]


def core_laws():
    """Законы, которые считаются у всех стран. Остальные (core=False) есть только у игрока, ИИ держит их на 50%:
    на 50% они в сумме не дают ни дефицита, ни профицита (проверяется тестом), поэтому ИИ их просто не считает."""
    return [law for law in LAWS if law.get("core", True)]


def money_var(law):
    return f"woc_econ_inc_{law['id']}" if law["kind"] == "income" else f"woc_econ_exp_{law['id']}"


def g(x):
    """Число без хвоста нулей для скрипта."""
    return f"{x:g}"


def growth_text(law):
    gr = law["growth"]
    if not gr:
        return "It has no direct effect on GDP growth."
    if gr > 0:
        return f"Each 1% above 50% adds {g(gr)} points to yearly GDP growth, each 1% below subtracts the same."
    return f"Each 1% above 50% takes {g(-gr)} points from yearly GDP growth, each 1% below adds the same."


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
    dict(id="ind", title="Industry plan", cost=1.5, mods={"eff": 10, "out": 2}),
    dict(id="rsc", title="Resource plan", cost=1.0, mods={"loc": 10}),
    dict(id="arm", title="Arms plan", cost=1.5, mods={"conv": -20}),
    dict(id="adm", title="Reform plan", cost=1.0, mods={"pp": 10}),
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
    dict(id="war", title="War economy", note="Heavy military, high taxes",
         levels=_lv(tax=60, corp=55, vat=55, social=35, health=40, edu=45, police=60, military=80, invest=55)),
]


def preset_stats(levels, war=False):
    """Баланс (процентов ВВП в год, до процентов по долгу), рост ВВП и модификаторы (пункты) при уровнях levels:
    то же, что считают скрипты при уровнях в силе, без инфляции, ставки, долга и цикла."""
    inc, exp = 0.0, 5.0         # администрация 5% ВВП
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
    """Две строки под кнопкой пресета: описание и числа (в мирное время, до процентов по долгу)."""
    bal, growth, _ = preset_stats(p["levels"])
    return f"§H{p['note']}§!\\nBalance §Y{bal:+.1f}%§! of GDP, growth §Y{growth:.1f}%§!"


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
    lines += ["", "Fills the draft bars only. Nothing changes until you press Apply budget."]
    return "\\n".join(lines)


# Светофоры (человеческие страны): переменная woc_econ_lt_<id> = кадр иконки (0 зелёный, 1 жёлтый, 2 красный).
# Статус программы woc_econ_pl_<id> тоже кадр: 0 зелёный (можно купить), 1 жёлтый (не хватает казны), 3 синий (работает),
# 4 серый (пауза). Пороги: Гипотеза.
LIGHTS = [("debt", "int"), ("infl", "inf"), ("bal", "bal"), ("grw", "grw")]   # id, строка панели, у которой стоит свет
LIGHT_SIZE = 14
LIGHT_FRAMES = 5
LIGHT_X = 192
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


def _btn(w, name, sprite, x, y, tip=None, text=None, font=None):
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
    """Вертикальная раскладка панели: возвращает словарь y-координат и высоту."""
    y = ROW_Y0 + ROW_STEP * len(LAWS) + 4
    L = {}
    for key, step in (("adm", 24), ("int", 24), ("inf", 24), ("rate", 26), ("bal", 26), ("grw", 26), ("eff", 64),
                      ("auto", 40), ("btn1", 40), ("sum", 30)):
        L[key] = y
        y += step
    L["height"] = y + 4
    return L


# Боковое окно «Quick budget» справа от таблицы: пресеты (заполняют черновик) и программы (платит казна).
SIDE_X, SIDE_Y, SIDE_W = 628, 90, 400
SIDE_BTN_X = 12             # кнопки GFX_button_148x34 (148x34)
SIDE_TEXT_X = 172
SIDE_ROW = 38               # шаг строк пресетов
SIDE_PROG_ROW = 44          # шаг строк программ
SIDE_PROG_LIGHT_X = 166


def side_layout():
    """y-координаты бокового окна: заголовок пресетов, строки пресетов, заголовок программ, строки программ, высота."""
    L = {"ph": 34}
    L["p0"] = L["ph"] + 24
    L["gh"] = L["p0"] + SIDE_ROW * len(PRESETS) + 8
    L["g0"] = L["gh"] + 24
    L["height"] = L["g0"] + SIDE_PROG_ROW * len(PROGRAMS) + 10
    return L


def gen_gui():
    o = []
    w = o.append
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# WOC economy GUI, layout B (budget table): top bar and a movable panel.")
    w("# Level bars edit a DRAFT: a click anywhere on the bar sets the draft level in %d%% steps (%d transparent %d px" % (ZONE_PCT, ZONES, ZONE_W))
    w("# buttons); the fill is 20 icons whose frame comes from variables (properties in the scripted GUI).")
    w("# Apply makes the draft the target; levels in force move toward it 5 points per month.")
    w("# Wired in common/scripted_guis/woc_economy_scripted_gui.txt.")
    w("")
    w("guiTypes = {")
    w("")
    w("\tcontainerWindowType = {")
    w('\t\tname = "woc_economy_bar"')
    w("\t\tposition = { x = 20 y = 56 }")
    w(f"\t\tsize = {{ width = {BAR_W} height = 30 }}")
    w("")
    w("\t\tbackground = {")
    w('\t\t\tname = "Background"')
    w('\t\t\tquadTextureSprite = "GFX_tiled_plain_bg"')
    w("\t\t}")
    w("")
    _tb(w, "woc_econ_bar_text", 8, 6, BAR_W - 40, 22, "WOC_ECON_BAR_TEXT",
        tip="WOC_ECON_BAR_TOOLTIP", delayed="WOC_ECON_BAR_TOOLTIP_DELAYED")
    _btn(w, "woc_econ_toggle", "GFX_arrow_down_small", BAR_W - 32, 4, tip="WOC_ECON_TOGGLE_TOOLTIP")
    w("\t}")
    w("")
    L = panel_layout()
    w("\tcontainerWindowType = {")
    w('\t\tname = "woc_economy_panel"')
    w("\t\tposition = { x = 20 y = 90 }")
    w(f"\t\tsize = {{ width = {PANEL_W} height = {L['height']} }}")
    w("\t\tmoveable = yes")
    w("")
    w("\t\tbackground = {")
    w('\t\t\tname = "Background"')
    w('\t\t\tquadTextureSprite = "GFX_tiled_plain_bg"')
    w("\t\t}")
    w("")
    _tb(w, "woc_econ_panel_title", 12, 8, 150, 24, "WOC_ECON_PANEL_TITLE", tip="WOC_ECON_PANEL_TOOLTIP")
    _tb(w, "woc_econ_status", 150, 10, PANEL_W - 162, 22, "WOC_ECON_STATUS_TEXT", fmt="right",
        tip="WOC_ECON_STATUS_TOOLTIP")
    # заголовки колонок
    _tb(w, "woc_econ_head_item", COL_NAME_X, 36, COL_NAME_W, 22, "WOC_ECON_HEAD_ITEM")
    _tb(w, "woc_econ_head_level", TRACK_X, 36, TRACK_W, 22, "WOC_ECON_HEAD_LEVEL")
    _tb(w, "woc_econ_head_share", COL_SHARE_X - 12, 36, COL_SHARE_W + 12, 22, "WOC_ECON_HEAD_SHARE", fmt="right")
    _tb(w, "woc_econ_head_money", COL_MONEY_X - 20, 36, COL_MONEY_W + 20, 22, "WOC_ECON_HEAD_MONEY", fmt="right")
    for i, law in enumerate(LAWS):
        y = ROW_Y0 + ROW_STEP * i
        lid, up = law["id"], law["id"].upper()
        ty = y + 9
        w("")
        w(f"\t\t# --- {law['title']} ---")
        _tb(w, f"woc_econ_{lid}_label", COL_NAME_X, y, COL_NAME_W, 38, f"WOC_ECON_{up}_TEXT",
            tip=f"WOC_ECON_{up}_TOOLTIP", delayed=f"WOC_ECON_{up}_TOOLTIP_DELAYED")
        _btn(w, f"woc_econ_{lid}_minus", "GFX_woc_arrow_left", COL_ARL_X, ty, tip="WOC_ECON_ARROWS_TOOLTIP")
        _icon(w, f"woc_econ_{lid}_track", "GFX_woc_track", TRACK_X, ty, transparent=True)
        for b in range(BLOCKS):
            _icon(w, f"woc_econ_{lid}_fill_{b}", f"GFX_woc_fill_{lid}",
                  TRACK_X + TRACK_PAD + b * BLOCK_W, ty + 1, transparent=True)
        for k in range(ZONES):
            _btn(w, f"woc_econ_{lid}_z_{k}", "GFX_woc_hit", zone_x(k), ty, tip=f"WOC_ECON_{up}_TOOLTIP")
        _btn(w, f"woc_econ_{lid}_plus", "GFX_woc_arrow_right", COL_ARR_X, ty, tip="WOC_ECON_ARROWS_TOOLTIP")
        _tb(w, f"woc_econ_{lid}_share", COL_SHARE_X, y + 12, COL_SHARE_W, 22, f"WOC_ECON_{up}_SHARE_TEXT", fmt="right")
        _tb(w, f"woc_econ_{lid}_money", COL_MONEY_X, y + 12, COL_MONEY_W, 22, f"WOC_ECON_{up}_MONEY_TEXT", fmt="right")
    w("")
    w("\t\t# --- Administration, interest, inflation, policy rate ---")
    _tb(w, "woc_econ_admin_label", COL_NAME_X, L["adm"], COL_NAME_W, 22, "WOC_ECON_ADMIN_LABEL")
    _tb(w, "woc_econ_admin_note", TRACK_X, L["adm"], 280, 22, "WOC_ECON_ADMIN_NOTE")
    _tb(w, "woc_econ_admin_share", COL_SHARE_X, L["adm"], COL_SHARE_W, 22, "WOC_ECON_ADMIN_SHARE", fmt="right")
    _tb(w, "woc_econ_admin_money", COL_MONEY_X, L["adm"], COL_MONEY_W, 22, "WOC_ECON_ADMIN_MONEY", fmt="right")
    _tb(w, "woc_econ_interest_label", COL_NAME_X, L["int"], COL_NAME_W, 22, "WOC_ECON_INTEREST_LABEL",
        tip="WOC_ECON_INTEREST_TOOLTIP")
    _tb(w, "woc_econ_interest_note", TRACK_X, L["int"], 280, 22, "WOC_ECON_INTEREST_NOTE")
    _tb(w, "woc_econ_interest_money", COL_MONEY_X, L["int"], COL_MONEY_W, 22, "WOC_ECON_INTEREST_MONEY", fmt="right")
    _tb(w, "woc_econ_infl_label", COL_NAME_X, L["inf"], COL_NAME_W, 22, "WOC_ECON_INFL_LABEL",
        tip="WOC_ECON_INFL_TOOLTIP")
    _tb(w, "woc_econ_infl_note", TRACK_X, L["inf"], 370, 22, "WOC_ECON_INFL_NOTE", tip="WOC_ECON_INFL_TOOLTIP")
    _tb(w, "woc_econ_rate_label", COL_NAME_X, L["rate"], COL_NAME_W, 22, "WOC_ECON_RATE_LABEL",
        tip="WOC_ECON_RATE_TOOLTIP")
    _btn(w, "woc_econ_rate_minus", "GFX_woc_arrow_left", TRACK_X, L["rate"] - 1, tip="WOC_ECON_RATE_ARROWS_TOOLTIP")
    _tb(w, "woc_econ_rate_value", TRACK_X + 24, L["rate"], 64, 22, "WOC_ECON_RATE_VALUE", fmt="center",
        tip="WOC_ECON_RATE_TOOLTIP")
    _btn(w, "woc_econ_rate_plus", "GFX_woc_arrow_right", TRACK_X + 90, L["rate"] - 1, tip="WOC_ECON_RATE_ARROWS_TOOLTIP")
    _tb(w, "woc_econ_rate_note", TRACK_X + 120, L["rate"], 290, 22, "WOC_ECON_RATE_NOTE", tip="WOC_ECON_RATE_TOOLTIP")
    w("")
    w("\t\t# --- Balance, growth, effects in force ---")
    _tb(w, "woc_econ_balance_label", COL_NAME_X, L["bal"], COL_NAME_W, 24, "WOC_ECON_BALANCE_LABEL",
        tip="WOC_ECON_BAR_TOOLTIP")
    _tb(w, "woc_econ_balance_note", TRACK_X, L["bal"], 290, 24, "WOC_ECON_BALANCE_NOTE")
    _tb(w, "woc_econ_balance_money", COL_MONEY_X - 20, L["bal"], COL_MONEY_W + 20, 24, "WOC_ECON_BALANCE_MONEY",
        fmt="right")
    _tb(w, "woc_econ_growth_label", COL_NAME_X, L["grw"], COL_NAME_W, 24, "WOC_ECON_GROWTH_LABEL",
        tip="WOC_ECON_GROWTH_TOOLTIP")
    _tb(w, "woc_econ_growth_note", TRACK_X, L["grw"], 370, 24, "WOC_ECON_GROWTH_NOTE", tip="WOC_ECON_GROWTH_TOOLTIP")
    _tb(w, "woc_econ_effects", COL_NAME_X, L["eff"], PANEL_W - 24, 62, "WOC_ECON_EFFECTS_TEXT",
        tip="WOC_ECON_EFFECTS_TOOLTIP", font="hoi_16mbs")
    w("")
    w("\t\t# --- Traffic lights (debt, inflation, balance, growth): frame from woc_econ_lt_<id>, set in the scripted GUI ---")
    for lid, row in LIGHTS:
        _icon(w, f"woc_econ_light_{lid}", "GFX_woc_light", LIGHT_X, L[row] + 4, transparent=True)
    w("")
    w("\t\t# --- Autopilot: the box shows the state (frame 0 empty, 1 ticked), the button under it takes the click ---")
    for i, (aid, _) in enumerate(AUTOS):
        x = AUTO_X0 + i * AUTO_STEP
        up = aid.upper()
        _btn(w, f"woc_econ_auto_{aid}", "GFX_button_148x34", x, L["auto"], tip=f"WOC_ECON_AUTO_{up}_TOOLTIP",
             text=f"WOC_ECON_AUTO_{up}_TEXT", font="hoi_16mbs")
        _icon(w, f"woc_econ_auto_{aid}_box", "GFX_woc_check", x + 8, L["auto"] + 8, transparent=True)
    w("")
    w("\t\t# --- Buttons ---")
    _btn(w, "woc_econ_apply", "GFX_button_148x34", 12, L["btn1"], tip="WOC_ECON_APPLY_TOOLTIP",
         text="WOC_ECON_APPLY_TEXT", font="hoi_16mbs")
    _btn(w, "woc_econ_reset", "GFX_button_148x34", 168, L["btn1"], tip="WOC_ECON_RESET_TOOLTIP",
         text="WOC_ECON_RESET_TEXT", font="hoi_16mbs")
    _btn(w, "woc_econ_print", "GFX_button_148x34", 324, L["btn1"], tip="WOC_ECON_PRINT_TOOLTIP",
         text="WOC_ECON_PRINT_TEXT", font="hoi_16mbs")
    _tb(w, "woc_econ_summary", COL_NAME_X, L["sum"], PANEL_W - 24, 24, "WOC_ECON_SUMMARY_TEXT",
        tip="WOC_ECON_SUMMARY_TOOLTIP", font="hoi_16mbs")
    w("\t}")
    # боковое окно: пресеты и программы
    S = side_layout()
    w("")
    w("\tcontainerWindowType = {")
    w('\t\tname = "woc_economy_side"')
    w(f"\t\tposition = {{ x = {SIDE_X} y = {SIDE_Y} }}")
    w(f"\t\tsize = {{ width = {SIDE_W} height = {S['height']} }}")
    w("\t\tmoveable = yes")
    w("")
    w("\t\tbackground = {")
    w('\t\t\tname = "Background"')
    w('\t\t\tquadTextureSprite = "GFX_tiled_plain_bg"')
    w("\t\t}")
    w("")
    _tb(w, "woc_econ_side_title", 12, 8, 220, 24, "WOC_ECON_SIDE_TITLE", tip="WOC_ECON_SIDE_TOOLTIP")
    w("")
    w("\t\t# --- Presets: fill the draft bars of the budget table ---")
    _tb(w, "woc_econ_presets_head", 12, S["ph"], SIDE_W - 24, 22, "WOC_ECON_PRESETS_HEAD", tip="WOC_ECON_PRESETS_HEAD_TOOLTIP")
    for i, p in enumerate(PRESETS):
        y = S["p0"] + SIDE_ROW * i
        up = p["id"].upper()
        _btn(w, f"woc_econ_preset_{p['id']}", "GFX_button_148x34", SIDE_BTN_X, y, tip=f"WOC_ECON_PRESET_{up}_TOOLTIP",
             text=f"WOC_ECON_PRESET_{up}_TEXT", font="hoi_16mbs")
        _tb(w, f"woc_econ_preset_{p['id']}_note", SIDE_TEXT_X, y, SIDE_W - SIDE_TEXT_X - 10, 34, f"WOC_ECON_PRESET_{up}_NOTE",
            tip=f"WOC_ECON_PRESET_{up}_TOOLTIP", font="hoi_16mbs")
    w("")
    w("\t\t# --- Programs: bought from the treasury, the light shows the status (frame from woc_econ_pl_<id>) ---")
    _tb(w, "woc_econ_progs_head", 12, S["gh"], SIDE_W - 24, 22, "WOC_ECON_PROGS_HEAD", tip="WOC_ECON_PROGS_HEAD_TOOLTIP")
    for i, pr in enumerate(PROGRAMS):
        y = S["g0"] + SIDE_PROG_ROW * i
        up = pr["id"].upper()
        _btn(w, f"woc_econ_prog_{pr['id']}", "GFX_button_148x34", SIDE_BTN_X, y, tip=f"WOC_ECON_PROG_{up}_TOOLTIP",
             text=f"WOC_ECON_PROG_{up}_TEXT", font="hoi_16mbs")
        _icon(w, f"woc_econ_pl_{pr['id']}_light", "GFX_woc_light", SIDE_PROG_LIGHT_X, y + 10, transparent=True)
        _tb(w, f"woc_econ_prog_{pr['id']}_info", SIDE_PROG_LIGHT_X + 22, y, SIDE_W - SIDE_PROG_LIGHT_X - 32, 40,
            f"WOC_ECON_PROG_{up}_INFO", tip=f"WOC_ECON_PROG_{up}_TOOLTIP", font="hoi_16mbs")
    w("\t}")
    w("}")
    return "\n".join(o) + "\n"


# ---------------------------------------------------------------- scripted gui

def gen_scripted_gui():
    o = []
    w = o.append
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# WOC economy GUI wiring. Windows are defined in interface/woc_economy.gui.")
    w("# Element name + _click = click handler; _shift_click and _control_click = with that key held.")
    w("# Bar button z_k sets the DRAFT of the law to 2k percent; fill_b takes its frame from woc_econ_fr_<law>_<b> (0..5).")
    w("# Autopilot boxes: auto_<id>_click flips woc_econ_auto_<id> (0/1), the box icon takes its frame from that variable.")
    w("scripted_gui = {")
    w("")
    w("\t# Always-visible bar (does not depend on variables): treasury / debt / balance / inflation. Arrow toggles the panel.")
    w("\twoc_economy_bar = {")
    w("\t\tcontext_type = player_context")
    w('\t\twindow_name = "woc_economy_bar"')
    w("\t\tdirty = global.woc_econ_ui")
    w("")
    w("\t\tvisible = {")
    w("\t\t\talways = yes")
    w("\t\t}")
    w("")
    w("\t\teffects = {")
    w("\t\t\twoc_econ_toggle_click = {")
    w("\t\t\t\tROOT = {")
    w("\t\t\t\t\twoc_econ_init = yes")
    w("\t\t\t\t\twoc_econ_fill_all = yes")
    w("\t\t\t\t\twoc_econ_calc_pv = yes")
    w("\t\t\t\t\tif = {")
    w("\t\t\t\t\t\tlimit = { has_country_flag = woc_econ_panel_open }")
    w("\t\t\t\t\t\tclr_country_flag = woc_econ_panel_open")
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
    w("\t# Panel: draft bars, apply/reset, policy rate, print money.")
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
    for law in LAWS:
        lid = law["id"]
        for b in range(BLOCKS):
            w(f"\t\t\twoc_econ_{lid}_fill_{b} = {{")
            w(f"\t\t\t\tframe = woc_econ_fr_{lid}_{b}")
            w("\t\t\t}")
    for aid, _ in AUTOS:
        w(f"\t\t\twoc_econ_auto_{aid}_box = {{")
        w(f"\t\t\t\tframe = woc_econ_auto_{aid}")
        w("\t\t\t}")
    for lid, _ in LIGHTS:
        w(f"\t\t\twoc_econ_light_{lid} = {{")
        w(f"\t\t\t\tframe = woc_econ_lt_{lid}")
        w("\t\t\t}")
    w("\t\t}")
    w("")
    w("\t\teffects = {")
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
        w("\t\t\t\t\t}")
        w("\t\t\t\t\telse = {")
        w(f"\t\t\t\t\t\tset_variable = {{ var = woc_econ_auto_{aid} value = 0 }}")
        w("\t\t\t\t\t}")
        w("\t\t\t\t\twoc_econ_ui_dirty = yes")
        w("\t\t\t\t}")
        w("\t\t\t}")
    for name, eff in (("apply", "woc_econ_apply"), ("reset", "woc_econ_reset_draft"), ("print", "woc_econ_print")):
        w(f"\t\t\twoc_econ_{name}_click = {{")
        w(f"\t\t\t\tROOT = {{ {eff} = yes }}")
        w("\t\t\t}")
    w("\t\t}")
    w("\t}")
    w("")
    w("\t# Side window: presets fill the draft, programs are bought from the treasury (light frame = status).")
    w("\twoc_economy_side = {")
    w("\t\tcontext_type = player_context")
    w('\t\twindow_name = "woc_economy_side"')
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
    w("\t\t}")
    w("")
    w("\t\teffects = {")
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
    w("# Fill variables woc_econ_fr_<law>_<block> (0..5) exist for human players only: they are UI data.")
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
        for b in range(BLOCKS):
            v = f"woc_econ_fr_{lid}_{b}"
            w(f"\t\tset_variable = {{ var = {v} value = woc_econ_tgt_{lid} }}")
            if b:
                w(f"\t\tsubtract_from_variable = {{ {v} = {b * BLOCK_PCT} }}")
            w(f"\t\tclamp_variable = {{ var = {v} min = 0 max = {BLOCK_PCT} }}")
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


def _growth(w, level_pfx, dst, laws=None):
    """Рост ВВП в год в пунктах: база + вклад законов + внешняя часть (цикл, инфляция, ставка)."""
    w(f"\tset_variable = {{ var = {dst} value = {g(GROWTH_BASE)} }}")
    for law in (laws or LAWS):
        if not law["growth"]:
            continue
        lid = law["id"]
        w(f"\tset_temp_variable = {{ t_g_{lid} = {level_pfx}{lid} }}")
        w(f"\tsubtract_from_temp_variable = {{ t_g_{lid} = 50 }}")
        w(f"\tmultiply_temp_variable = {{ t_g_{lid} = {g(abs(law['growth']))} }}")
        sign = "add_to" if law["growth"] > 0 else "subtract_from"
        w(f"\t{sign}_variable = {{ {dst} = t_g_{lid} }}")
    w(f"\tadd_to_variable = {{ {dst} = woc_econ_g_ext }}")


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
    w("\tmultiply_variable = { woc_econ_exp_admin = 0.05 }")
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
        _growth(w, "woc_econ_pct_", "woc_econ_growth_year", laws)
        w("}")
        w("")
    w("woc_econ_calc_pv = {")
    w("\tset_temp_variable = { t_m = woc_econ_gdp }")
    w("\tdivide_temp_variable = { t_m = 12 }")
    _shares(w, "woc_econ_tgt_", lambda i: f"woc_econ_pv_share_{i}", lambda law: f"woc_econ_pv_money_{law['id']}")
    inc = [law for law in LAWS if law["kind"] == "income"]
    w(f"\tset_variable = {{ var = woc_econ_pv_balance value = woc_econ_pv_money_{inc[0]['id']} }}")
    for law in inc[1:]:
        w(f"\tadd_to_variable = {{ woc_econ_pv_balance = woc_econ_pv_money_{law['id']} }}")
    w("\tsubtract_from_variable = { woc_econ_pv_balance = woc_econ_exp_admin }")
    w("\tsubtract_from_variable = { woc_econ_pv_balance = woc_econ_interest }")
    for law in LAWS:
        if law["kind"] == "expense":
            w(f"\tsubtract_from_variable = {{ woc_econ_pv_balance = woc_econ_pv_money_{law['id']} }}")
    _growth(w, "woc_econ_tgt_", "woc_econ_pv_growth")
    w("}")
    w("")
    w("# Modifier variables (only for countries that hold the dynamic modifier). *_pp are points shown in the UI,")
    w("# the variable the modifier reads is pp / 100.")
    for mods_name, laws in (("woc_econ_calc_mods", LAWS), ("woc_econ_calc_mods_lite", core_laws())):
        if mods_name.endswith("_lite"):
            w("")
            w("# The same for non-players: only the core laws.")
        lite = mods_name.endswith("_lite")
        w(f"{mods_name} = {{")
        for key, _, _ in MODS:
            if lite and key in PROGRAM_KEYS:
                continue        # у ИИ эти ключи всегда 0, ниже они обнуляются одной операцией
            v = f"woc_econ_m_{key}_pp"
            contrib = [(law["id"], law["mods"][key]) for law in laws if key in law["mods"]]
            first = True
            for lid, c in contrib:
                if first:
                    w(f"\tset_variable = {{ var = {v} value = woc_econ_pct_{lid} }}")
                    w(f"\tsubtract_from_variable = {{ {v} = 50 }}")
                    w(f"\tmultiply_variable = {{ {v} = {g(c)} }}")
                    first = False
                else:
                    w(f"\tset_temp_variable = {{ t_c = woc_econ_pct_{lid} }}")
                    w("\tsubtract_from_temp_variable = { t_c = 50 }")
                    w(f"\tmultiply_temp_variable = {{ t_c = {g(c)} }}")
                    w(f"\tadd_to_variable = {{ {v} = t_c }}")
            if first:
                w(f"\tset_variable = {{ var = {v} value = 0 }}")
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
    w("# are icon frames; woc_econ_calc_quick refreshes costs, statuses and lights after every recalc of a human country.")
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
    w("# Cost (share of annual GDP) and status of every program: 0 ready, 1 not enough in the treasury, 3 working, 4 pause.")
    w("woc_econ_calc_progs = {")
    for pr in PROGRAMS:
        pid = pr["id"]
        cost, pl = f"woc_econ_prog_{pid}_cost", f"woc_econ_pl_{pid}"
        w(f"\tset_variable = {{ var = {cost} value = woc_econ_gdp }}")
        w(f"\tmultiply_variable = {{ {cost} = {g(pr['cost'] / 100)} }}")
        w(f"\tset_variable = {{ var = {pl} value = 1 }}")
        w("\tif = {")
        w(f"\t\tlimit = {{ NOT = {{ check_variable = {{ woc_econ_treasury < {cost} }} }} }}")
        w(f"\t\tset_variable = {{ var = {pl} value = 0 }}")
        w("\t}")
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_prog_{pid}_cd > 0 }} }}")
        w(f"\t\tset_variable = {{ var = {pl} value = 4 }}")
        w("\t}")
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_prog_{pid}_left > 0 }} }}")
        w(f"\t\tset_variable = {{ var = {pl} value = 3 }}")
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
    w("# Traffic lights from the values in force: 0 green, 1 yellow, 2 red.")
    w("woc_econ_calc_lights = {")
    w("\t# debt to GDP: yellow above %s, red above %s (the first two debt tiers)" % (g(t_yel), g(t_red)))
    w("\tset_variable = { var = woc_econ_lt_debt value = 0 }")
    for thr, val in ((t_yel, 1), (t_red, 2)):
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ woc_econ_debt_ratio > {g(thr)} }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_lt_debt value = {val} }}")
        w("\t}")
    w("\t# inflation above the usual level: yellow above %d points, red above %d" % (INFL_FREE, LIGHT_INFL_RED))
    w("\tset_temp_variable = { t_x = woc_econ_infl }")
    w("\tsubtract_from_temp_variable = { t_x = woc_econ_infl_base }")
    w("\tset_variable = { var = woc_econ_lt_infl value = 0 }")
    for thr, val in ((INFL_FREE, 1), (LIGHT_INFL_RED, 2)):
        w("\tif = {")
        w(f"\t\tlimit = {{ check_variable = {{ t_x > {thr} }} }}")
        w(f"\t\tset_variable = {{ var = woc_econ_lt_infl value = {val} }}")
        w("\t}")
    w("\t# balance: yellow in a deficit, red when the deficit is above %s thousandths of GDP a month (about 1%% of GDP a year)"
      % g(LIGHT_BAL_RED_PERMILLE))
    w("\tset_variable = { var = woc_econ_lt_bal value = 0 }")
    w("\tif = {")
    w("\t\tlimit = { check_variable = { woc_econ_balance < 0 } }")
    w("\t\tset_variable = { var = woc_econ_lt_bal value = 1 }")
    w("\t}")
    w("\tset_temp_variable = { t_b = woc_econ_balance }")
    w("\tmultiply_temp_variable = { t_b = 1000 }")
    w("\tset_temp_variable = { t_g = woc_econ_gdp }")
    w(f"\tmultiply_temp_variable = {{ t_g = {g(LIGHT_BAL_RED_PERMILLE)} }}")
    w("\tadd_to_temp_variable = { t_b = t_g }")
    w("\tif = {")
    w("\t\tlimit = { check_variable = { t_b < 0 } }")
    w("\t\tset_variable = { var = woc_econ_lt_bal value = 2 }")
    w("\t}")
    w("\t# growth: green from %s, red below %s points a year" % (g(LIGHT_GROWTH_GREEN), g(LIGHT_GROWTH_RED)))
    w("\tset_variable = { var = woc_econ_lt_grw value = 0 }")
    for thr, val in ((LIGHT_GROWTH_GREEN, 1), (LIGHT_GROWTH_RED, 2)):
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


# ---------------------------------------------------------------- localisation

def gen_yml():
    L = []
    a = L.append
    a("l_english:")
    a(' WOC_ECON_BAR_TEXT:0 "Treasury §Y[?woc_econ_treasury|1]§!  Debt §R[?woc_econ_debt|1]§! ([?woc_econ_debt_ratio|%0] of GDP)  Balance [?woc_econ_balance|+1]/mo  Inflation §Y[?woc_econ_infl|1]%§!"')
    tip = ["§YMonthly budget§! (billion USD, levels in force)"]
    for law in LAWS:
        if law["kind"] == "income":
            tip.append(f"{law['title']}: §G+[?{money_var(law)}|2]§!")
    tip.append("Administration: §R-[?woc_econ_exp_admin|2]§!")
    for law in LAWS:
        if law["kind"] == "expense":
            tip.append(f"{law['title']}: §R-[?{money_var(law)}|2]§!")
    tip += ["Interest on debt: §R-[?woc_econ_interest|2]§!", "", "§YBalance§!: [?woc_econ_balance|+2]",
            "§YInflation§!: [?woc_econ_infl|1]% per year", "§YPolicy rate§!: [?woc_econ_rate|1]%", "",
            "Balance light: green in a surplus, yellow in a deficit, red when the deficit is above about 1% of GDP a year."]
    a(' WOC_ECON_BAR_TOOLTIP:0 "' + "\\n".join(tip) + '"')
    a(' WOC_ECON_BAR_TOOLTIP_DELAYED:0 "Treasury is what we can spend. If it is negative at the end of the month, the shortfall becomes debt; a positive treasury repays the debt first.\\n\\nClick the arrow to open the budget table. The table can be moved with the mouse."')
    a(' WOC_ECON_TOGGLE_TOOLTIP:0 "Open or close the budget table."')
    a(' WOC_ECON_PANEL_TITLE:0 "§YBudget§!"')
    a(f' WOC_ECON_PANEL_TOOLTIP:0 "Drag the window with the mouse. Click anywhere on a bar to set the §YDRAFT§! level from 0% to 100% in steps of {ZONE_PCT}% (the arrows change it by 1%). Nothing changes until you press Apply."')
    a(f' WOC_ECON_STATUS_TEXT:0 "Next change in §Y[?woc_econ_apply_cd|0]§! mo   Budget Day in §Y[?woc_econ_bd_left|0]§! mo"')
    a(f' WOC_ECON_STATUS_TOOLTIP:0 "After you apply a budget, the next one is locked for {LOCK_MONTHS} months (0 means you can apply now). On Budget Day, every {BUDGET_MONTHS} months, the lock is lifted at once."')
    a(' WOC_ECON_HEAD_ITEM:0 "§HITEM§!"')
    a(' WOC_ECON_HEAD_LEVEL:0 "§HDRAFT LEVEL§!"')
    a(' WOC_ECON_HEAD_SHARE:0 "§HGDP§!"')
    a(' WOC_ECON_HEAD_MONEY:0 "§HBN/MONTH§!"')
    a(' WOC_ECON_ARROWS_TOOLTIP:0 "Click: §Y1%§!  Shift: §Y5%§!  Ctrl: §Y10%§!"')
    for law in LAWS:
        lid, up, t, c = law["id"], law["id"].upper(), law["title"], law["code"]
        lo, hi = law["base"], law["base"] + law["span"]
        a(f' WOC_ECON_{up}_TEXT:0 "§{c}{t}§!\\n§{c}[?woc_econ_tgt_{lid}|0]%§! §H(now [?woc_econ_pct_{lid}|0]%)§!"')
        a(f' WOC_ECON_{up}_SHARE_TEXT:0 "§H[?woc_econ_pv_share_{lid}|1]%§!"')
        if law["kind"] == "income":
            a(f' WOC_ECON_{up}_MONEY_TEXT:0 "§G+[?woc_econ_pv_money_{lid}|2]§!"')
            money = "Income at the draft: §G+[?woc_econ_pv_money_%s|2]§! bn per month" % lid
        else:
            a(f' WOC_ECON_{up}_MONEY_TEXT:0 "§R-[?woc_econ_pv_money_{lid}|2]§!"')
            money = "Cost at the draft: §R-[?woc_econ_pv_money_%s|2]§! bn per month" % lid
        a(f' WOC_ECON_{up}_TOOLTIP:0 "§{c}{t}§!\\nDraft: §Y[?woc_econ_tgt_{lid}|0]%§!   Goal: §Y[?woc_econ_goal_{lid}|0]%§!   In force: §Y[?woc_econ_pct_{lid}|0]%§!\\nShare of GDP at the draft: §Y[?woc_econ_pv_share_{lid}|1]%§!\\n{money}\\n\\nClick anywhere on the bar to set the draft. Arrows: §Y1%§!, §YShift§! 5%, §YCtrl§! 10%.\\nThe draft takes effect after Apply."')
        verb = "take" if law["kind"] == "income" else "cost"
        extra = f" Each +10% of level gives: {mods_text(law)}." if law["mods"] else ""
        war = f" While the country is at war the cost is x{g(law['war'])}." if law.get("war") else ""
        solo = " Only human players have this line, other countries keep it at 50%." if not law.get("core", True) else ""
        a(f' WOC_ECON_{up}_TOOLTIP_DELAYED:0 "{t} {verb} {lo:g}% of GDP at 0% and {hi:g}% at 100%. {growth_text(law)}{extra}{war}{solo}"')
    a(' WOC_ECON_ADMIN_LABEL:0 "§RAdministration§!"')
    a(' WOC_ECON_ADMIN_NOTE:0 "fixed 5% of GDP"')
    a(' WOC_ECON_ADMIN_SHARE:0 "§H5.0%§!"')
    a(' WOC_ECON_ADMIN_MONEY:0 "§R-[?woc_econ_exp_admin|2]§!"')
    a(' WOC_ECON_INTEREST_LABEL:0 "§RInterest on debt§!"')
    a(' WOC_ECON_INTEREST_NOTE:0 "rate §Y[?woc_econ_interest_rate|1]%§! per year"')
    a(' WOC_ECON_INTEREST_MONEY:0 "§R-[?woc_econ_interest|2]§!"')
    a(f' WOC_ECON_INTEREST_TOOLTIP:0 "Interest is §Y[?woc_econ_interest_rate|1]%§! of the debt per year: 4% plus 4 points per 100% of debt to GDP ([?woc_econ_debt_ratio|%0] now), plus {g(RATE_INTEREST)} points per point of the policy rate above neutral ([?woc_econ_rate_n|1]%).\\nA positive treasury repays the debt every month.\\n§RDebt ceiling§!: [?woc_econ_debt_cap|%0] of GDP. If the debt is above it at the end of a quarter, the country defaults: the debt is cut by {int((1 - DEFAULT_HAIRCUT) * 100)}%, but for {DEFAULT_QUARTERS} quarters interest is +{DEFAULT_INTEREST} points, stability {DEFAULT_PENALTY["stab"]}%, construction speed {DEFAULT_PENALTY["build"]}%, political power {DEFAULT_PENALTY["pp"]}% and yearly growth -{DEFAULT_GROWTH} point. Reserve-currency issuers have a higher ceiling.\\n\\nDebt light: green up to {int(DEBT_TIERS[0][0] * 100)}% of GDP, yellow up to {int(DEBT_TIERS[1][0] * 100)}%, red above."')
    a(' WOC_ECON_INFL_LABEL:0 "§YInflation§!"')
    a(' WOC_ECON_INFL_NOTE:0 "§Y[?woc_econ_infl|1]%§! per year, usual level §Y[?woc_econ_infl_base|1]%§!"')
    a(f' WOC_ECON_INFL_TOOLTIP:0 "Price growth (in planned economies: shortages and the money overhang), recalculated every {QUARTER_MONTHS} months.\\nIt moves toward the usual level of the country, plus {g(DEFICIT_INFL)} points per point of deficit (percent of GDP), minus {g(RATE_INFL)} points per point of the policy rate above neutral.\\nMore than {INFL_FREE} points above the usual level, per point (up to {INFL_CAP} points): yearly growth -{g(INFL_GROWTH_PENALTY)}, stability -{g(INFL_STAB_PENALTY)}%, construction speed -{g(INFL_BUILD_PENALTY)}%, political power -{g(PP_INFL)}%, consumer goods +{g(INFL_CG)}%.\\n\\nInflation light: green up to {INFL_FREE} points above the usual level, yellow up to {LIGHT_INFL_RED}, red above."')
    a(' WOC_ECON_RATE_LABEL:0 "§YPolicy rate§!"')
    a(' WOC_ECON_RATE_VALUE:0 "§Y[?woc_econ_rate|1]%§!"')
    a(' WOC_ECON_RATE_NOTE:0 "next change in §Y[?woc_econ_rate_cd|0]§! mo"')
    a(f' WOC_ECON_RATE_ARROWS_TOOLTIP:0 "Changes the policy rate by §Y1§! point. After a change the next one is locked for {LOCK_MONTHS} months. Planned economies have no policy rate."')
    a(f' WOC_ECON_RATE_TOOLTIP:0 "The central bank rate, §Y[?woc_econ_rate|1]%§! (neutral [?woc_econ_rate_n|1]%). Each point above neutral: interest on debt +{g(RATE_INTEREST)}, yearly growth -{g(RATE_GROWTH)}, inflation target -{g(RATE_INFL)}. Below neutral the effects are reversed. Planned economies have no policy rate."')
    a(' WOC_ECON_BALANCE_LABEL:0 "§YBalance§!"')
    a(' WOC_ECON_BALANCE_NOTE:0 "now §Y[?woc_econ_balance|+2]§!   draft §Y[?woc_econ_pv_balance|+2]§!"')
    a(' WOC_ECON_BALANCE_MONEY:0 "[?woc_econ_pv_balance|+2]"')
    a(' WOC_ECON_GROWTH_LABEL:0 "§YGDP growth§!"')
    a(' WOC_ECON_GROWTH_NOTE:0 "now §Y[?woc_econ_growth_year|1]%§!   draft §Y[?woc_econ_pv_growth|1]%§!   (GDP §Y[?woc_econ_gdp|1]§! bn)"')
    a(f' WOC_ECON_GROWTH_TOOLTIP:0 "Yearly GDP growth: {g(GROWTH_BASE)}% at all levels of 50%, changed by investment and taxes, the business cycle ([?woc_econ_cycle|+1]), inflation, the policy rate and debt above {int(DEBT_GROWTH_FROM * 100)}% of GDP. Each point of growth above (below) {g(GROWTH_BASE)}% gives factory output {g(OUT_PER_GROWTH)}% more (less). The draft column assumes the draft is already in force.\\n\\nGrowth light: green from {g(LIGHT_GROWTH_GREEN)}%, yellow from {g(LIGHT_GROWTH_RED)}%, red below."')
    a(' WOC_ECON_EFFECTS_TEXT:0 "§HIn force:§! Stability §Y[?woc_econ_m_stab_pp|+1]%§!  Construction §Y[?woc_econ_m_build_pp|+1]%§!  Research §Y[?woc_econ_m_res_pp|+1]%§!  Morale §Y[?woc_econ_m_morale_pp|+1]%§!  Training time §Y[?woc_econ_m_train_pp|+1]%§!  War support §Y[?woc_econ_m_ws_pp|+1]%§!  Consumer goods §Y[?woc_econ_m_cg_pp|+1]%§!  Factory output §Y[?woc_econ_m_out_pp|+1]%§!  Political power §Y[?woc_econ_m_pp_pp|+1]%§!"')
    tiers = "; ".join(f"debt above {int(thr * 100)}% of GDP: " + ", ".join(
        f"{n} {v:+g}%" for k, n, _ in MODS for kk, v in eff.items() if kk == k) for thr, eff in DEBT_TIERS)
    a(f' WOC_ECON_EFFECTS_TOOLTIP:0 "Modifiers from the levels in force (not the draft): see each bar. Also: {tiers}; default aftermath: Stability {DEFAULT_PENALTY["stab"]:+g}%, Construction speed {DEFAULT_PENALTY["build"]:+g}%, Political power {DEFAULT_PENALTY["pp"]:+g}%; inflation more than {INFL_FREE} points above the usual level, per point (up to {INFL_CAP} points): Stability -{g(INFL_STAB_PENALTY)}%, Construction speed -{g(INFL_BUILD_PENALTY)}%, Political power -{g(PP_INFL)}%, Consumer goods +{g(INFL_CG)}%. Positive Consumer goods means more of industry goes to civilian needs. Factory output follows GDP growth: {g(OUT_PER_GROWTH)}% for every point of yearly growth above ({g(GROWTH_BASE)}%) or below it, at most {OUT_CAP}% either way. Programs from the side window add Factory efficiency gain, Local resources, Conversion cost, Political power and a little output for {PROGRAM_MONTHS} months. Countries that are not human or major powers have only the numeric budget."')
    a(' WOC_ECON_APPLY_TEXT:0 "Apply budget"')
    a(f' WOC_ECON_APPLY_TOOLTIP:0 "Makes the draft the new goal. Levels in force move toward the goal by {INERTIA} points a month.\\nAfter applying, the next change is locked for {LOCK_MONTHS} months (Budget Day unlocks it). Does nothing while locked or when the draft equals the goal.\\nNext change in: §Y[?woc_econ_apply_cd|0]§! mo."')
    a(' WOC_ECON_RESET_TEXT:0 "Reset draft"')
    a(' WOC_ECON_RESET_TOOLTIP:0 "Returns the draft bars to the goal that was applied last."')
    a(' WOC_ECON_PRINT_TEXT:0 "Print money"')
    a(f' WOC_ECON_PRINT_TOOLTIP:0 "Adds §Y[?woc_econ_print_amt|1]§! bn ({g(PRINT_PCT_GDP)}% of GDP) to the treasury at once and raises inflation by §R{g(PRINT_INFL)}§! points. While there is debt, the money repays it first.\\nOnce in {PRINT_LOCK} months. Next press in: §Y[?woc_econ_print_cd|0]§! mo.\\nUse it for a war or a crisis: the price is inflation (growth, stability, construction speed, consumer goods)."')
    for aid, label in AUTOS:
        a(f' WOC_ECON_AUTO_{aid.upper()}_TEXT:0 "{label}"')
    common = "\\n\\nClick to switch it on or off. It works once every quarter (%d months); while it is on, your own changes to these lines are overwritten." % QUARTER_MONTHS
    a(f' WOC_ECON_AUTO_TAX_TOOLTIP:0 "§YAuto taxes§!\\nThe income tax goal moves by 5 points each quarter: up while there is a deficit or the debt is above 60% of GDP, back down to 50% when the surplus is large enough. The draft bar follows the goal.{common}"')
    a(f' WOC_ECON_AUTO_WAR_TOOLTIP:0 "§YWar footing§!\\nWhile the country is at war the military spending goal rises by 5 points each quarter, up to {AI_WAR_MILITARY_MAX}%. In peace it falls back by 5 points each quarter, down to {AI_PEACE_MILITARY}%. The draft bar follows the goal.{common}"')
    a(f' WOC_ECON_AUTO_RATE_TOOLTIP:0 "§YAuto rate§!\\nThe policy rate moves one point each quarter toward the neutral rate plus 1.5 points per point of inflation above the usual level (0 to {RATE_MAX}%). Planned economies have no policy rate.{common}"')
    a(f' WOC_ECON_AUTO_APPLY_TOOLTIP:0 "§YAuto apply§!\\nOn Budget Day (every {BUDGET_MONTHS} months) the draft is applied at once, so you do not have to press Apply. Nothing happens when the draft equals the goal.{common}"')
    a(' WOC_ECON_SUMMARY_TEXT:0 "Treasury §Y[?woc_econ_treasury|1]§!   Debt §R[?woc_econ_debt|1]§! (ceiling [?woc_econ_debt_cap|%0] of GDP)   Default aftermath §R[?woc_econ_default_q|0]§! q"')
    a(' woc_econ.1.t:0 "Default on the national debt"')
    a(f' woc_econ.1.d:0 "The debt has grown beyond what the creditors will carry. The government has announced that it cannot meet its obligations.\\n\\nHalf of the debt is written off. For the next {DEFAULT_QUARTERS} quarters lenders charge §R{DEFAULT_INTEREST}§! points more, stability is §R{DEFAULT_PENALTY["stab"]}%§!, construction speed §R{DEFAULT_PENALTY["build"]}%§!, political power §R{DEFAULT_PENALTY["pp"]}%§! and yearly growth §R-{DEFAULT_GROWTH}§! point. The budget table shows how long it lasts."')
    a(' woc_econ.1.a:0 "The books are cleaner, the bill comes later."')
    a(' WOC_ECON_SUMMARY_TOOLTIP:0 "Treasury: money we can spend. Debt: borrowed money, interest is in the budget. Ceiling: above it, at the end of a quarter, the country defaults. Default aftermath: quarters of penalties left (0 means none)."')
    # версия 8: боковое окно (пресеты и программы)
    a(' WOC_ECON_SIDE_TITLE:0 "§YQuick budget§!"')
    a(' WOC_ECON_SIDE_TOOLTIP:0 "Presets fill the draft bars of the budget table in one click. Programs are paid from the treasury and give modifiers that the budget laws do not give. The window can be moved with the mouse."')
    a(' WOC_ECON_PRESETS_HEAD:0 "§HPRESETS§!  fill the draft, then Apply budget"')
    a(' WOC_ECON_PRESETS_HEAD_TOOLTIP:0 "A preset sets all nine draft bars at once. You still decide when to press Apply budget, and any bar can be changed afterwards."')
    for p in PRESETS:
        up = p["id"].upper()
        a(f' WOC_ECON_PRESET_{up}_TEXT:0 "{p["title"]}"')
        a(f' WOC_ECON_PRESET_{up}_NOTE:0 "{preset_text(p)}"')
        a(f' WOC_ECON_PRESET_{up}_TOOLTIP:0 "{preset_tip(p)}"')
    a(' WOC_ECON_PROGS_HEAD:0 "§HPROGRAMS§!  paid from the treasury"')
    a(f' WOC_ECON_PROGS_HEAD_TOOLTIP:0 "A program costs a share of the annual GDP, taken from the treasury at once, works for {PROGRAM_MONTHS} months and then pauses for {PROGRAM_COOLDOWN} months. Light: green ready, yellow not enough in the treasury, blue working, grey pause.\\nWhile the country has debt, the treasury is empty (debt is repaid first), so repay the debt before buying. Print money also fills the treasury.\\nPrograms give modifiers that the budget laws do not give."')
    names = {k: n for k, n, _ in MODS}
    for pr in PROGRAMS:
        pid, up = pr["id"], pr["id"].upper()
        eff = ", ".join(f"{names[k]} {v:+g}%" for k, v in pr["mods"].items())
        a(f' WOC_ECON_PROG_{up}_TEXT:0 "{pr["title"]}"')
        a(f' WOC_ECON_PROG_{up}_INFO:0 "cost §Y[?woc_econ_prog_{pid}_cost|1]§! bn ({g(pr["cost"])}% of GDP)\\nworking §B[?woc_econ_prog_{pid}_left|0]§! mo, pause §Y[?woc_econ_prog_{pid}_cd|0]§! mo"')
        a(f' WOC_ECON_PROG_{up}_TOOLTIP:0 "§Y{pr["title"]}§!\\nCost: §Y[?woc_econ_prog_{pid}_cost|1]§! bn ({g(pr["cost"])}% of the annual GDP), taken from the treasury now. Treasury: §Y[?woc_econ_treasury|1]§! bn.\\nFor {PROGRAM_MONTHS} months: {eff}.\\nThen a pause of {PROGRAM_COOLDOWN} months.\\n\\nWorking: §B[?woc_econ_prog_{pid}_left|0]§! mo left. Pause: §Y[?woc_econ_prog_{pid}_cd|0]§! mo left.\\nLight: green ready, yellow not enough in the treasury, blue working, grey pause. A country with debt has an empty treasury: repay the debt first."')
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- textures

def write_textures():
    from PIL import Image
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

    # чекбокс: два кадра 18x18 подряд, 0 пустой, 1 с галочкой
    im = Image.new("RGBA", (CHECK_SIZE * 2, CHECK_SIZE), (0, 0, 0, 0))
    px = im.load()
    for f in range(2):
        for x in range(CHECK_SIZE):
            for y in range(CHECK_SIZE):
                edge = x in (0, CHECK_SIZE - 1) or y in (0, CHECK_SIZE - 1)
                px[f * CHECK_SIZE + x, y] = (150, 150, 150, 255) if edge else (24, 24, 24, 255)
    tick = [(4, 9), (5, 10), (6, 11), (7, 12), (8, 11), (9, 10), (10, 9), (11, 8), (12, 7), (13, 6)]
    for x, y in tick:
        for dy in (0, 1):
            px[CHECK_SIZE + x, y + dy] = (110, 220, 110, 255)
    im.save(os.path.join(d, "check.tga"), format="TGA")

    # светофор: LIGHT_FRAMES кадров 14x14 подряд (круг с тёмной каймой): 0 зелёный, 1 жёлтый, 2 красный, 3 синий, 4 серый
    colors = [(70, 200, 70), (235, 200, 50), (220, 60, 50), (70, 140, 235), (120, 120, 120)]
    im = Image.new("RGBA", (LIGHT_SIZE * LIGHT_FRAMES, LIGHT_SIZE), (0, 0, 0, 0))
    px = im.load()
    c = (LIGHT_SIZE - 1) / 2
    for f, (r, g_, b) in enumerate(colors):
        for x in range(LIGHT_SIZE):
            for y in range(LIGHT_SIZE):
                dist = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
                if dist <= LIGHT_SIZE / 2 - 0.5:
                    px[f * LIGHT_SIZE + x, y] = (r // 3, g_ // 3, b // 3, 255) if dist > LIGHT_SIZE / 2 - 2 else (r, g_, b, 255)
    im.save(os.path.join(d, "light.tga"), format="TGA")

    # заливка: полоса из 6 кадров 10x20; кадр i закрашивает i процентов (2 px на процент)
    for law in LAWS:
        r, g, b = law["rgb"]
        im = Image.new("RGBA", (BLOCK_W * FRAMES, BAR_H - 2), (0, 0, 0, 0))
        px = im.load()
        for f in range(FRAMES):
            for x in range(f * STEP_PX):
                for y in range(BAR_H - 2):
                    col = (r, g, b, 255)
                    if y in (0, BAR_H - 3):
                        col = (min(255, r + 30), min(255, g + 30), min(255, b + 30), 255)
                    px[f * BLOCK_W + x, y] = col
            if f == FRAMES - 1:      # полный блок: тёмная черта справа, видны границы по 5%
                for y in range(BAR_H - 2):
                    px[f * BLOCK_W + BLOCK_W - 1, y] = (r // 2, g // 2, b // 2, 255)
        im.save(os.path.join(d, f"fill_{law['id']}.tga"), format="TGA")


def gen_gfx():
    o = ["# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.", "spriteTypes = {", ""]
    names = [("GFX_woc_arrow_left", "arrow_left.tga", 1), ("GFX_woc_arrow_right", "arrow_right.tga", 1),
             ("GFX_woc_track", "track.tga", 1), ("GFX_woc_hit", "hit.tga", 1), ("GFX_woc_check", "check.tga", 2),
             ("GFX_woc_light", "light.tga", LIGHT_FRAMES)] + [
        (f"GFX_woc_fill_{l['id']}", f"fill_{l['id']}.tga", FRAMES) for l in LAWS]
    for n, f, frames in names:
        o += ["\tspriteType = {", f'\t\tname = "{n}"', f'\t\ttexturefile = "gfx/interface/woc_economy/{f}"']
        if frames > 1:
            o.append(f"\t\tnoOfFrames = {frames}")
        o += ["\t}", ""]
    o.append("}")
    return "\n".join(o) + "\n"


OUTPUTS = {
    "interface/woc_economy.gui": (gen_gui, "ascii"),
    "interface/woc_economy.gfx": (gen_gfx, "ascii"),
    "common/scripted_guis/woc_economy_scripted_gui.txt": (gen_scripted_gui, "ascii"),
    "common/scripted_effects/woc_economy_law_effects.txt": (gen_law_effects, "ascii"),
    "common/scripted_effects/woc_economy_calc_effects.txt": (gen_calc_effects, "ascii"),
    "common/scripted_effects/woc_economy_quick_effects.txt": (gen_quick_effects, "ascii"),
    "common/dynamic_modifiers/woc_economy_dynamic_modifiers.txt": (gen_dynamic_modifiers, "ascii"),
    "localisation/english/woc_economy_l_english.yml": (gen_yml, "utf-8-sig"),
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
