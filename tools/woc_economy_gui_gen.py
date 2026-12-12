#!/usr/bin/env python3
"""Генератор GUI экономики WOC (вариант B, таблица): полоски уровня с кликом в любую точку (шаг 1%).

Создаёт (из списка LAWS ниже):
  interface/woc_economy.gui
  interface/woc_economy.gfx
  common/scripted_guis/woc_economy_scripted_gui.txt
  common/scripted_effects/woc_economy_law_effects.txt   (set/step/fill для каждого закона)
  localisation/english/woc_economy_l_english.yml
  и по ключу --textures: gfx/interface/woc_economy/*.tga (нужен Pillow)

Ключи: --write (записать), --check (сравнить с файлами в репозитории, код 1 при расхождении),
--textures (перерисовать текстуры).
Править эти файлы руками не нужно: меняйте LAWS и шаблоны здесь.
Формулы в common/scripted_effects/woc_economy_effects.txt пишутся вручную;
--check проверяет, что в них есть константы base, span и рост каждого закона.

Как устроена полоска. Перетаскивания в scripted GUI нет (в документации только клики), поэтому
под полоской лежат 101 прозрачная кнопка шириной 2 px: клик по кнопке k ставит k процентов.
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
ZONES = 101                 # кнопки 0..100 процентов
TRACK_PAD = 2               # место слева под кнопку 0% и рамку
TRACK_W = TRACK_PAD + 100 * STEP_PX + 2   # 204
BAR_H = 22
FRAMES = 6                  # кадры заливки: 0 пусто, 1..5 = 1..5 шагов блока
ARROW_W = 22
PANEL_W = 600
BAR_W = PANEL_W
# колонки таблицы (x внутри панели)
COL_NAME_X, COL_NAME_W = 12, 170
COL_ARL_X = 186
TRACK_X = 214
COL_ARR_X = TRACK_X + TRACK_W + 4          # 422
COL_SHARE_X, COL_SHARE_W = 448, 52
COL_MONEY_X, COL_MONEY_W = 516, 76
ROW_Y0, ROW_STEP = 62, 46

# id, название, код цвета текста (§), цвет заливки RGB, доля ВВП при 0% (base) и размах до 100% (span) в
# процентных пунктах ВВП, kind: income или expense, growth: пункты роста ВВП в год на 1% уровня выше 50
# (Гипотеза, числа-заглушки).
LAWS = [
    dict(id="tax", title="Income tax", code="Y", rgb=(230, 200, 60), base=10, span=12, kind="income", growth=-0.02),
    dict(id="corp", title="Corporate tax", code="O", rgb=(235, 135, 45), base=2, span=8, kind="income", growth=-0.04),
    dict(id="social", title="Social spending", code="G", rgb=(80, 200, 90), base=4, span=8, kind="expense", growth=0),
    dict(id="military", title="Military spending", code="R", rgb=(210, 70, 60), base=2, span=4, kind="expense", growth=0),
    dict(id="invest", title="Investment", code="C", rgb=(80, 170, 240), base=0, span=8, kind="expense", growth=0.04),
]
GROWTH_BASE = 1.8           # рост ВВП в год при всех уровнях 50%, процентных пунктов


def money_var(law):
    return f"woc_econ_inc_{law['id']}" if law["kind"] == "income" else f"woc_econ_exp_{law['id']}"


def growth_text(law):
    g = law["growth"]
    if not g:
        return "It has no effect on GDP growth yet."
    if g > 0:
        return f"Each 1% above 50% adds {g:g} points to yearly GDP growth, each 1% below subtracts the same."
    return f"Each 1% above 50% takes {-g:g} points from yearly GDP growth, each 1% below adds the same."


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


def panel_layout():
    """Вертикальная раскладка панели: возвращает словарь y-координат и высоту."""
    laws_end = ROW_Y0 + ROW_STEP * len(LAWS)
    y_int = laws_end + 4
    y_adm = y_int + 26
    y_bal = y_adm + 30
    y_btn = y_bal + 38
    return dict(int=y_int, adm=y_adm, bal=y_bal, btn=y_btn, height=y_btn + 44)


def zone_x(k):
    """x кнопки k процентов внутри окна: кнопка 0 слева от полоски, кнопка k над k-м процентом."""
    return TRACK_X if k == 0 else TRACK_X + TRACK_PAD + (k - 1) * STEP_PX


def gen_gui():
    o = []
    w = o.append
    w("# GENERATED by tools/woc_economy_gui_gen.py, do not edit by hand.")
    w("# WOC economy GUI, layout B (budget table): top bar and a movable panel.")
    w("# Level bars: a click anywhere on the bar sets the level in 1% steps (101 transparent 2 px buttons);")
    w("# the fill is 20 icons whose frame comes from variables (properties in the scripted GUI).")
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
    _tb(w, "woc_econ_panel_title", 12, 8, 300, 24, "WOC_ECON_PANEL_TITLE", tip="WOC_ECON_PANEL_TOOLTIP")
    # заголовки колонок
    _tb(w, "woc_econ_head_item", COL_NAME_X, 36, COL_NAME_W, 22, "WOC_ECON_HEAD_ITEM")
    _tb(w, "woc_econ_head_level", TRACK_X, 36, TRACK_W, 22, "WOC_ECON_HEAD_LEVEL")
    _tb(w, "woc_econ_head_share", COL_SHARE_X - 12, 36, COL_SHARE_W + 12, 22, "WOC_ECON_HEAD_SHARE", fmt="right")
    _tb(w, "woc_econ_head_money", COL_MONEY_X - 20, 36, COL_MONEY_W + 20, 22, "WOC_ECON_HEAD_MONEY", fmt="right")
    for i, law in enumerate(LAWS):
        y = ROW_Y0 + ROW_STEP * i
        lid, up = law["id"], law["id"].upper()
        ty = y + 11
        w("")
        w(f"\t\t# --- {law['title']} ---")
        _tb(w, f"woc_econ_{lid}_label", COL_NAME_X, y, COL_NAME_W, 42, f"WOC_ECON_{up}_TEXT",
            tip=f"WOC_ECON_{up}_TOOLTIP", delayed=f"WOC_ECON_{up}_TOOLTIP_DELAYED")
        _btn(w, f"woc_econ_{lid}_minus", "GFX_woc_arrow_left", COL_ARL_X, ty, tip="WOC_ECON_ARROWS_TOOLTIP")
        _icon(w, f"woc_econ_{lid}_track", "GFX_woc_track", TRACK_X, ty, transparent=True)
        for b in range(BLOCKS):
            _icon(w, f"woc_econ_{lid}_fill_{b}", f"GFX_woc_fill_{lid}",
                  TRACK_X + TRACK_PAD + b * BLOCK_W, ty + 1, transparent=True)
        for k in range(ZONES):
            _btn(w, f"woc_econ_{lid}_z_{k}", "GFX_woc_hit", zone_x(k), ty, tip=f"WOC_ECON_{up}_TOOLTIP")
        _btn(w, f"woc_econ_{lid}_plus", "GFX_woc_arrow_right", COL_ARR_X, ty, tip="WOC_ECON_ARROWS_TOOLTIP")
        _tb(w, f"woc_econ_{lid}_share", COL_SHARE_X, y + 14, COL_SHARE_W, 22, f"WOC_ECON_{up}_SHARE_TEXT", fmt="right")
        _tb(w, f"woc_econ_{lid}_money", COL_MONEY_X, y + 14, COL_MONEY_W, 22, f"WOC_ECON_{up}_MONEY_TEXT", fmt="right")
    w("")
    w("\t\t# --- Interest, administration, balance ---")
    _tb(w, "woc_econ_interest_label", COL_NAME_X, L["int"], COL_NAME_W, 22, "WOC_ECON_INTEREST_LABEL",
        tip="WOC_ECON_INTEREST_TOOLTIP")
    _tb(w, "woc_econ_interest_note", TRACK_X, L["int"], 280, 22, "WOC_ECON_INTEREST_NOTE")
    _tb(w, "woc_econ_interest_money", COL_MONEY_X, L["int"], COL_MONEY_W, 22, "WOC_ECON_INTEREST_MONEY", fmt="right")
    _tb(w, "woc_econ_admin_label", COL_NAME_X, L["adm"], COL_NAME_W, 22, "WOC_ECON_ADMIN_LABEL")
    _tb(w, "woc_econ_admin_note", TRACK_X, L["adm"], 280, 22, "WOC_ECON_ADMIN_NOTE")
    _tb(w, "woc_econ_admin_share", COL_SHARE_X, L["adm"], COL_SHARE_W, 22, "WOC_ECON_ADMIN_SHARE", fmt="right")
    _tb(w, "woc_econ_admin_money", COL_MONEY_X, L["adm"], COL_MONEY_W, 22, "WOC_ECON_ADMIN_MONEY", fmt="right")
    _tb(w, "woc_econ_balance_label", COL_NAME_X, L["bal"], COL_NAME_W, 24, "WOC_ECON_BALANCE_LABEL",
        tip="WOC_ECON_BAR_TOOLTIP")
    _tb(w, "woc_econ_balance_note", TRACK_X, L["bal"], 290, 24, "WOC_ECON_BALANCE_NOTE")
    _tb(w, "woc_econ_balance_money", COL_MONEY_X - 20, L["bal"], COL_MONEY_W + 20, 24, "WOC_ECON_BALANCE_MONEY",
        fmt="right")
    w("")
    w("\t\t# --- Debt buttons ---")
    _btn(w, "woc_econ_borrow", "GFX_button_148x34", 12, L["btn"], tip="WOC_ECON_BORROW_TOOLTIP",
         text="WOC_ECON_BORROW_TEXT", font="hoi_16mbs")
    _btn(w, "woc_econ_repay", "GFX_button_148x34", 168, L["btn"], tip="WOC_ECON_REPAY_TOOLTIP",
         text="WOC_ECON_REPAY_TEXT", font="hoi_16mbs")
    _tb(w, "woc_econ_summary", 340, L["btn"] + 6, 252, 22, "WOC_ECON_SUMMARY_TEXT", fmt="right")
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
    w("# Bar button z_k sets the law to k percent; fill_b takes its frame from woc_econ_fr_<law>_<b> (0..5).")
    w("scripted_gui = {")
    w("")
    w("\t# Always-visible bar (does not depend on variables): treasury / debt / balance. Arrow toggles the panel.")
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
    w("\t# Panel: level bars and debt buttons.")
    w("\twoc_economy_panel = {")
    w("\t\tcontext_type = player_context")
    w('\t\twindow_name = "woc_economy_panel"')
    w("\t\tdirty = global.woc_econ_ui")
    w("")
    w("\t\tvisible = {")
    w("\t\t\tROOT = {")
    w(f"\t\t\t\thas_variable = woc_econ_pct_{LAWS[-1]['id']}")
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
    w("\t\t}")
    w("")
    w("\t\teffects = {")
    for law in LAWS:
        lid = law["id"]
        for k in range(ZONES):
            w(f"\t\t\twoc_econ_{lid}_z_{k}_click = {{")
            w("\t\t\t\tROOT = {")
            w(f"\t\t\t\t\tset_temp_variable = {{ woc_econ_value = {k} }}")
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
    w("\t\t\twoc_econ_borrow_click = {")
    w("\t\t\t\tROOT = { woc_econ_borrow = yes }")
    w("\t\t\t}")
    w("\t\t\twoc_econ_repay_click = {")
    w("\t\t\t\tROOT = { woc_econ_repay = yes }")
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
    w("# Per-law effects: set (temp woc_econ_value 0..100), step (temp woc_econ_step), fill (bar frames).")
    w("# Fill variables woc_econ_fr_<law>_<block> (0..5) exist for human players only: they are UI data.")
    w("")
    for law in LAWS:
        lid = law["id"]
        w(f"woc_econ_set_{lid} = {{")
        w(f"\tset_variable = {{ var = woc_econ_pct_{lid} value = woc_econ_value }}")
        w(f"\tclamp_variable = {{ var = woc_econ_pct_{lid} min = 0 max = 100 }}")
        w("\twoc_econ_recalc = yes")
        w(f"\twoc_econ_fill_{lid} = yes")
        w("\twoc_econ_ui_dirty = yes")
        w("}")
        w("")
        w(f"woc_econ_step_{lid} = {{")
        w(f"\tadd_to_variable = {{ woc_econ_pct_{lid} = woc_econ_step }}")
        w(f"\tclamp_variable = {{ var = woc_econ_pct_{lid} min = 0 max = 100 }}")
        w("\twoc_econ_recalc = yes")
        w(f"\twoc_econ_fill_{lid} = yes")
        w("\twoc_econ_ui_dirty = yes")
        w("}")
        w("")
        w(f"woc_econ_fill_{lid} = {{")
        w("\tif = {")
        w("\t\tlimit = { is_ai = no }")
        for b in range(BLOCKS):
            v = f"woc_econ_fr_{lid}_{b}"
            w(f"\t\tset_variable = {{ var = {v} value = woc_econ_pct_{lid} }}")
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
    return "\n".join(o) + "\n"


# ---------------------------------------------------------------- localisation

def gen_yml():
    L = []
    a = L.append
    a("l_english:")
    a(' WOC_ECON_BAR_TEXT:0 "Treasury §Y[?woc_econ_treasury|1]§! bn   Debt §R[?woc_econ_debt|1]§! bn ([?woc_econ_debt_ratio|%0] of GDP)   Balance [?woc_econ_balance|+1] per month"')
    tip = ["§YMonthly budget§! (billion USD)"]
    for law in LAWS:
        if law["kind"] == "income":
            tip.append(f"{law['title']}: §G+[?{money_var(law)}|2]§!")
    tip.append("Administration: §R-[?woc_econ_exp_admin|2]§!")
    for law in LAWS:
        if law["kind"] == "expense":
            tip.append(f"{law['title']}: §R-[?{money_var(law)}|2]§!")
    tip += ["Interest on debt: §R-[?woc_econ_interest|2]§!", "", "§YBalance§!: [?woc_econ_balance|+2]"]
    a(' WOC_ECON_BAR_TOOLTIP:0 "' + "\\n".join(tip) + '"')
    a(' WOC_ECON_BAR_TOOLTIP_DELAYED:0 "Treasury is what we can spend. If it is negative at the end of the month, the shortfall becomes debt.\\n\\nClick the arrow to open the budget table. The table can be moved with the mouse."')
    a(' WOC_ECON_TOGGLE_TOOLTIP:0 "Open or close the budget table."')
    a(' WOC_ECON_PANEL_TITLE:0 "§YBudget§!"')
    a(' WOC_ECON_PANEL_TOOLTIP:0 "Drag the window with the mouse. Click anywhere on a bar to set its level from 0% to 100%."')
    a(' WOC_ECON_HEAD_ITEM:0 "§HITEM§!"')
    a(' WOC_ECON_HEAD_LEVEL:0 "§HLEVEL§!"')
    a(' WOC_ECON_HEAD_SHARE:0 "§HGDP§!"')
    a(' WOC_ECON_HEAD_MONEY:0 "§HBN/MONTH§!"')
    a(' WOC_ECON_ARROWS_TOOLTIP:0 "Click: §Y1%§!  Shift: §Y5%§!  Ctrl: §Y10%§!"')
    for law in LAWS:
        lid, up, t, c = law["id"], law["id"].upper(), law["title"], law["code"]
        lo, hi = law["base"], law["base"] + law["span"]
        a(f' WOC_ECON_{up}_TEXT:0 "§{c}{t}§!\\n§{c}[?woc_econ_pct_{lid}|0]%§!"')
        a(f' WOC_ECON_{up}_SHARE_TEXT:0 "§H[?woc_econ_share_{lid}|1]%§!"')
        if law["kind"] == "income":
            a(f' WOC_ECON_{up}_MONEY_TEXT:0 "§G+[?{money_var(law)}|2]§!"')
            money = "Income: §G+[?%s|2]§! bn per month" % money_var(law)
        else:
            a(f' WOC_ECON_{up}_MONEY_TEXT:0 "§R-[?{money_var(law)}|2]§!"')
            money = "Cost: §R-[?%s|2]§! bn per month" % money_var(law)
        a(f' WOC_ECON_{up}_TOOLTIP:0 "§{c}{t}§!\\nLevel: §Y[?woc_econ_pct_{lid}|0]%§!\\nShare of GDP: §Y[?woc_econ_share_{lid}|1]%§!\\n{money}\\n\\nClick anywhere on the bar to set the level. Arrows: §Y1%§!, §YShift§! 5%, §YCtrl§! 10%."')
        verb = "take" if law["kind"] == "income" else "cost"
        a(f' WOC_ECON_{up}_TOOLTIP_DELAYED:0 "{t} {verb} {lo:g}% of GDP at 0% and {hi:g}% at 100%. {growth_text(law)}"')
    a(' WOC_ECON_INTEREST_LABEL:0 "§RInterest on debt§!"')
    a(' WOC_ECON_INTEREST_NOTE:0 "rate §Y[?woc_econ_interest_rate|1]%§! per year, grows with debt"')
    a(' WOC_ECON_INTEREST_MONEY:0 "§R-[?woc_econ_interest|2]§!"')
    a(' WOC_ECON_INTEREST_TOOLTIP:0 "Interest is §Y[?woc_econ_interest_rate|1]%§! of the debt per year, from 4% to 10% depending on debt to GDP ([?woc_econ_debt_ratio|%0] now)."')
    a(' WOC_ECON_ADMIN_LABEL:0 "§RAdministration§!"')
    a(' WOC_ECON_ADMIN_NOTE:0 "fixed 5% of GDP"')
    a(' WOC_ECON_ADMIN_SHARE:0 "§H5.0%§!"')
    a(' WOC_ECON_ADMIN_MONEY:0 "§R-[?woc_econ_exp_admin|2]§!"')
    a(' WOC_ECON_BALANCE_LABEL:0 "§YBalance§!"')
    a(' WOC_ECON_BALANCE_NOTE:0 "GDP §Y[?woc_econ_gdp|1]§! bn, growth §Y[?woc_econ_growth_year|1]%§! per year"')
    a(' WOC_ECON_BALANCE_MONEY:0 "[?woc_econ_balance|+2]"')
    a(' WOC_ECON_BORROW_TEXT:0 "Borrow 10 bn"')
    a(' WOC_ECON_BORROW_TOOLTIP:0 "Adds §Y10§! to the treasury and to the debt.\\nInterest rate now: §Y[?woc_econ_interest_rate|1]%§!\\nNot possible at a debt of 150% of GDP or more."')
    a(' WOC_ECON_REPAY_TEXT:0 "Repay 10 bn"')
    a(' WOC_ECON_REPAY_TOOLTIP:0 "Repays up to §Y10§! from the treasury, limited by the treasury and by the debt.\\nDebt: §R[?woc_econ_debt|1]§! bn, treasury: §Y[?woc_econ_treasury|1]§! bn."')
    a(' WOC_ECON_SUMMARY_TEXT:0 "Treasury §Y[?woc_econ_treasury|1]§!   Debt §R[?woc_econ_debt|1]§!"')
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

    # прозрачная кнопка-зона 2x22: почти невидимая, чтобы клики попадали в неё
    im = Image.new("RGBA", (STEP_PX, BAR_H), (255, 255, 255, 3))
    im.save(os.path.join(d, "hit.tga"), format="TGA")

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
             ("GFX_woc_track", "track.tga", 1), ("GFX_woc_hit", "hit.tga", 1)] + [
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
    "localisation/english/woc_economy_l_english.yml": (gen_yml, "utf-8-sig"),
}


def check_effects():
    """Константы base, span и роста в формулах эффектов должны совпадать с LAWS."""
    p = os.path.join(ROOT, "common/scripted_effects/woc_economy_effects.txt")
    t = open(p, encoding="ascii").read()
    bad = []
    for law in LAWS:
        lid = law["id"]
        coef = law["span"] / 100
        if f"multiply_variable = {{ woc_econ_share_{lid} = {coef:g} }}" not in t:
            bad.append(f"{lid}: span {coef:g}")
        if law["base"] and f"add_to_variable = {{ woc_econ_share_{lid} = {law['base']:g} }}" not in t:
            bad.append(f"{lid}: base {law['base']:g}")
        if law["growth"]:
            sign = "add_to" if law["growth"] > 0 else "subtract_from"
            if f"{sign}_variable = {{ woc_econ_growth_year = t_g_{lid} }}" not in t:
                bad.append(f"{lid}: growth sign")
            if f"multiply_temp_variable = {{ t_g_{lid} = {abs(law['growth']):g} }}" not in t:
                bad.append(f"{lid}: growth {abs(law['growth']):g}")
    if f"set_variable = {{ var = woc_econ_growth_year value = {GROWTH_BASE:g} }}" not in t:
        bad.append(f"growth base {GROWTH_BASE:g}")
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
