"""Python-зеркало скриптов экономики WOC (рукописный woc_economy_effects.txt и сгенерированный расчёт) с усечением
до трёх знаков после каждой операции. Нужно для подбора чисел и тестов; это модель, написанная вручную по скриптам,
а не запуск игры: совпадение с игрой не проверено. Константы берутся из woc_economy_gui_gen.py.

Что зеркалится: бюджет (доходы, расходы, проценты), рост ВВП, инфляция и ставка ЦБ раз в квартал, инерция уровней,
замки «Применить»/ставка/печать денег, автопогашение долга, потолок долга и дефолт, военная надбавка к расходам,
«Печать денег», простые правила ИИ, связи с игрой версии 8 (выпуск заводов от роста ВВП, политическая сила от
инфляции), программы за счёт казны, пресеты бюджета и светофоры, институты версии 10 (запас 0..5000, цель, потолок,
уровень эффектов eff). Событие «дефолт» и интерфейс не зеркалятся.

Запуск из корня репозитория: python3 -I tools/woc_economy_sim.py
"""
import importlib.util
import math
import os

_spec = importlib.util.spec_from_file_location(
    "woc_economy_gui_gen", os.path.join(os.path.dirname(os.path.abspath(__file__)), "woc_economy_gui_gen.py"))
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)


def T(x):
    return math.trunc(x * 1000) / 1000


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


LAWS = {law["id"]: law for law in gen.LAWS}
PROGS = {pr["id"]: pr for pr in gen.PROGRAMS}
PRESETS = {p["id"]: p for p in gen.PRESETS}
CORE = {law["id"]: law for law in gen.core_laws()}     # ИИ считает только их (облегчённый расчёт)


INSTS = {law["id"]: law for law in gen.inst_laws()}
TIERS = {t["id"]: t for t in gen.INST_TIERS + [gen.INST_DEFAULT]}


class C:
    """Одна страна. ai=False: игрок (месячный пересчёт, замки, черновик не моделируется: цели задаются напрямую).
    tier: ярус развития для институтов (rich, adv, mid, poor)."""

    def __init__(s, infl_base=3.0, planned=False, ai=True, major=True, debt_cap=gen.DEBT_CAP, war=False, tier="mid"):
        s.gdp = 100.0
        s.fac = (10.0, 5.0, 2.0)      # гражданские, военные, верфи (версия 12); меняется извне, как стройка и потери
        s.fcap = s.fac_cap()          # снимок мощностей прошлого месяца
        s.treasury = 0.0
        s.debt = 0.0
        s.ai = ai
        s.planned = planned
        s.has_mod = ai is False or major
        s.war = war
        s.debt_cap = debt_cap
        s.infl_base = infl_base
        s.infl = infl_base
        s.cycle = 0.0
        s.rate = T(clamp(4 + T(T(infl_base - 2) * 1.5), 0, 20)) if not planned else 4.0
        s.rate_n = s.rate
        for k in LAWS:
            setattr(s, "pct_" + k, 50.0)
            setattr(s, "goal_" + k, 50.0)
            setattr(s, "tgt_" + k, 50.0)
        # институты (у ИИ их нет, пока фокус не добавит запас: sim это не моделирует, кроме inst_add)
        s.tier = TIERS[tier]
        s.cap = float(s.tier["cap"])
        s.has_inst = ai is False
        s.stk = {k: float(s.tier["e"]) for k in INSTS}
        s.E = {k: float(s.tier["e"]) for k in INSTS}
        s.apply_cd = 0
        s.rate_cd = 0
        s.print_cd = 0
        s.default_q = 0
        s.auto_tax = s.auto_war = s.auto_rate = s.auto_apply = 0      # автопилот игрока (чекбоксы панели)
        s.prog_left = {k: 0 for k in PROGS}      # программы игрока: месяцев действия и месяцев паузы
        s.prog_cd = {k: 0 for k in PROGS}
        s.prog_cost = {k: 0.0 for k in PROGS}
        s.pl = {k: 0 for k in PROGS}             # кадр статуса программы: 0 готова, 1 мало казны, 3 работает, 4 пауза
        s.lt = {}                                # светофоры: 0 зелёный, 1 жёлтый, 2 красный
        s.defaults = 0          # счётчик дефолтов для тестов (в скриптах его нет)
        s.prints = 0
        s.bm = 0
        s.q = 0
        s.recalc()

    def elv(s, p, k):
        """Уровень строки для РОСТА и МОДИФИКАТОРОВ: у институтов eff (от запаса) вместо процента бюджета.
        p = "pct_" (в силе) или "tgt_" (черновик, как предпросмотр); деньги, инерция и замки берут процент бюджета (lvl)."""
        if k in INSTS and not (s.ai and not s.has_inst):
            return s.eff(k) if p == "pct_" else s.effp(k)
        if k in INSTS:
            return 50.0         # у ИИ без институтов эффект нулевой (уровень 50)
        return getattr(s, p + k)

    def lvl(s, p, k):
        return getattr(s, p + k)

    def eff_of(s, k, stock):
        return clamp(T(T(T(stock - s.E[k]) / gen.INST_SLOPE) + 50), 0, 100)

    def target(s, k, level):
        t = T(T(T(level - 50) * gen.INST_SLOPE) + s.E[k])
        return min(clamp(t, 0, gen.INST_MAX), s.cap)

    def eff(s, k):
        return s.eff_of(k, s.stk[k])

    def effp(s, k):
        """Предпросмотр: уровень эффектов при запасе, который дал бы черновик."""
        return s.eff_of(k, s.target(k, s.lvl("tgt_", k)))

    def il(s, k):
        return int(s.stk[k] // gen.INST_LEVEL)

    def inst_month(s):
        for k in INSTS:
            d = clamp(s.target(k, s.lvl("pct_", k)) - s.stk[k], -gen.INST_DOWN, gen.INST_UP)
            s.stk[k] += d

    def inst_add(s, k, pts):
        """Фокус или решение: woc_econ_inst_add_<k>. Запас остаётся в 0..потолок."""
        s.has_inst = True
        s.stk[k] = min(clamp(s.stk[k] + pts, 0, gen.INST_MAX), s.cap)
        s.recalc()

    def cap_add(s, pts):
        s.has_inst = True
        s.cap = clamp(s.cap + pts, 0, gen.INST_MAX)
        for k in INSTS:
            s.stk[k] = min(s.stk[k], s.cap)
        s.recalc()

    def laws(s):
        return CORE if s.ai else LAWS

    def shares(s, p):
        out = {}
        for k, law in s.laws().items():
            share = T(T(s.lvl(p, k) * (law["span"] / 100)) + law["base"])
            money = T(T(T(s.gdp / 12) * share) / 100)
            if law.get("war") and s.war:
                money = T(money * law["war"])
            out[k] = (share, money)
        return out

    def effect_laws(s):
        """Законы, чьи рост и модификаторы считаются: у игрока все, у ИИ основные без институтов,
        плюс институты, если у страны есть запас (фокус создал его)."""
        if not s.ai:
            return LAWS
        out = {k: v for k, v in CORE.items() if k not in INSTS}
        if s.has_inst:
            out.update(INSTS)
        return out

    def growth(s, p):
        gy = gen.GROWTH_BASE
        for k, law in s.effect_laws().items():
            if law["growth"]:
                t = T(T(s.elv(p, k) - 50) * abs(law["growth"]))
                gy = T(gy + t) if law["growth"] > 0 else T(gy - t)
        return T(gy + s.g_ext)

    def infl_excess(s):
        return clamp(T(T(s.infl - s.infl_base) - gen.INFL_FREE), 0, gen.INFL_CAP)

    def recalc(s):
        s.dr = clamp(T(s.debt / s.gdp), 0, gen.DEBT_RATIO_MAX)
        ir = T(T(s.dr * 4) + 4)
        ir = T(ir + T(T(s.rate - s.rate_n) * gen.RATE_INTEREST))
        if s.default_q > 0:
            ir = T(ir + gen.DEFAULT_INTEREST)
        s.ir = clamp(ir, 0.5, 40)
        s.interest = T(T(s.debt * s.ir) / 1200)
        s.admin = T(T(s.gdp / 12) * 0.05)
        s.print_amt = T(s.gdp * T(gen.PRINT_PCT_GDP / 100))
        ge = s.cycle
        ge = T(ge - T(s.infl_excess() * gen.INFL_GROWTH_PENALTY))
        ge = T(ge - T((s.rate - s.rate_n) * gen.RATE_GROWTH))
        ge = T(ge - T(clamp(T(s.dr - gen.DEBT_GROWTH_FROM), 0, 0.9) * gen.DEBT_GROWTH))
        if s.default_q > 0:
            ge = T(ge - gen.DEFAULT_GROWTH)
        s.g_ext = ge
        sh = s.shares("pct_")
        income = None
        for k, law in s.laws().items():
            if law["kind"] == "income":
                income = sh[k][1] if income is None else T(income + sh[k][1])
        expense = s.admin
        for k, law in s.laws().items():
            if law["kind"] == "expense":
                expense = T(expense + sh[k][1])
        s.income = income
        s.expense = T(expense + s.interest)
        s.balance = T(s.income - s.expense)
        s.growth_year = s.growth("pct_")
        s.sh = sh
        if not s.ai:
            s.quick()
        if s.has_mod:
            s.mods()

    def mods(s):
        m = {}
        for key, _, _ in gen.MODS:
            v = 0.0
            for k, law in s.effect_laws().items():
                if key in law["mods"]:
                    v = T(v + T(T(s.elv("pct_", k) - 50) * law["mods"][key]))
            m[key] = v
        for thr, eff in gen.DEBT_TIERS:
            if s.dr > thr:
                for key, val in eff.items():
                    m[key] += val
        if s.default_q > 0:
            for key, val in gen.DEFAULT_PENALTY.items():
                m[key] += val
        x = s.infl_excess()
        m["stab"] = T(m["stab"] - T(x * gen.INFL_STAB_PENALTY))
        m["build"] = T(m["build"] - T(x * gen.INFL_BUILD_PENALTY))
        m["cg"] = T(m["cg"] + T(x * gen.INFL_CG))
        m["pp"] = T(m["pp"] - T(x * gen.PP_INFL))
        # выпуск заводов идёт за ростом ВВП
        m["out"] = T(m["out"] + T(T(s.growth_year - gen.GROWTH_BASE) * gen.OUT_PER_GROWTH))
        if not s.ai:
            for pid, pr in PROGS.items():
                if s.prog_left[pid] > 0:
                    for key, val in pr["mods"].items():
                        m[key] = T(m[key] + val)
        m["out"] = clamp(m["out"], -gen.OUT_CAP, gen.OUT_CAP)
        if s.ai:
            for key in gen.PROGRAM_KEYS:
                m[key] = 0.0        # у ИИ (облегчённый расчёт) эти ключи всегда 0
        s.m = m

    # ---- версия 8: быстрый бюджет (только игрок)
    def quick(s):
        """woc_econ_calc_quick: цены и статусы программ, светофоры."""
        for pid, pr in PROGS.items():
            s.prog_cost[pid] = T(s.gdp * T(pr["cost"] / 100))
            pl = 1
            if not s.treasury < s.prog_cost[pid]:
                pl = 0
            if s.prog_cd[pid] > 0:
                pl = 4
            if s.prog_left[pid] > 0:
                pl = 3
            s.pl[pid] = pl
        lt = {}
        lt["debt"] = 2 if s.dr > gen.DEBT_TIERS[1][0] else 1 if s.dr > gen.DEBT_TIERS[0][0] else 0
        x = T(s.infl - s.infl_base)
        lt["infl"] = 2 if x > gen.LIGHT_INFL_RED else 1 if x > gen.INFL_FREE else 0
        t_b = T(T(s.balance * 1000) + T(s.gdp * gen.LIGHT_BAL_RED_PERMILLE))
        lt["bal"] = 2 if t_b < 0 else 1 if s.balance < 0 else 0
        lt["grw"] = 2 if s.growth_year < gen.LIGHT_GROWTH_RED else 1 if s.growth_year < gen.LIGHT_GROWTH_GREEN else 0
        s.lt = lt

    def preset(s, pid):
        """Кнопка пресета: заполняет только черновик."""
        for k, v in PRESETS[pid]["levels"].items():
            setattr(s, "tgt_" + k, float(v))

    def buy(s, pid):
        """Кнопка программы: цена из казны, если нет ни работы, ни паузы и хватает казны."""
        if s.prog_left[pid] < 1 and s.prog_cd[pid] < 1 and not s.treasury < s.prog_cost[pid]:
            s.treasury = T(s.treasury - s.prog_cost[pid])
            s.prog_left[pid] = gen.PROGRAM_MONTHS
            s.recalc()
            return True
        return False

    def progs_month(s):
        for pid in PROGS:
            if s.prog_left[pid] > 0:
                s.prog_left[pid] -= 1
                if s.prog_left[pid] < 1:
                    s.prog_cd[pid] = gen.PROGRAM_COOLDOWN
            elif s.prog_cd[pid] > 0:
                s.prog_cd[pid] -= 1

    # ---- эффекты из woc_economy_effects.txt
    def settle(s):
        if s.treasury < 0:
            s.debt += -s.treasury
            s.treasury = 0.0
        elif s.treasury > 0 and s.debt > 0:
            p = min(s.treasury, s.debt)
            s.debt = T(s.debt - p)
            s.treasury = T(s.treasury - p)

    def print_do(s):
        s.treasury += s.print_amt
        s.infl = clamp(T(s.infl + gen.PRINT_INFL), 0, 1000)
        s.prints += 1
        s.settle()

    def print_click(s):
        """Кнопка «Печать денег» у игрока."""
        if s.print_cd < 1:
            s.print_do()
            s.print_cd = gen.PRINT_LOCK
            s.recalc()
            return True
        return False

    def default(s):
        s.debt = T(s.debt * gen.DEFAULT_HAIRCUT)
        s.dr = T(s.dr * gen.DEFAULT_HAIRCUT)
        s.default_q = gen.DEFAULT_QUARTERS
        s.defaults += 1

    def quarterly(s):
        d = clamp(T(T(-s.balance * 1200) / s.gdp), -10, 30)
        t = T(T(d * gen.DEFICIT_INFL) + s.infl_base)
        t = T(t - T((s.rate - s.rate_n) * gen.RATE_INFL))
        s.infl = clamp(T(s.infl + T(T(t - s.infl) * gen.INFL_SMOOTH)), 0, 1000)
        if s.cycle > .3:
            s.cycle = T(s.cycle - .3)
        elif s.cycle < -.3:
            s.cycle = T(s.cycle + .3)
        else:
            s.cycle = 0.0
        q = T(s.debt / s.gdp)
        if s.default_q > 0:
            s.default_q -= 1
        elif q > s.debt_cap:
            s.default()
        if s.ai:
            s.ai_quarter()
        else:
            s.auto_quarter()

    # правила, общие для ИИ и автопилота игрока (woc_econ_rule_*)
    def rule_war(s):
        if s.war and s.goal_military < gen.AI_WAR_MILITARY_MAX:
            s.goal_military = clamp(s.goal_military + 5, 0, gen.AI_WAR_MILITARY_MAX)
        elif (not s.war) and s.goal_military > gen.AI_PEACE_MILITARY:
            s.goal_military = clamp(s.goal_military - 5, gen.AI_PEACE_MILITARY, gen.AI_WAR_MILITARY_MAX)

    def rule_tax(s):
        t_b = T(s.balance * 1000)
        t_g = T(s.gdp * gen.AI_TAX_RELAX_PERMILLE)
        if s.dr > .6 or s.balance < 0:
            s.goal_tax = clamp(s.goal_tax + 5, 0, 75)
        elif t_b > t_g and s.dr < .3 and s.goal_tax > 50:
            s.goal_tax = clamp(s.goal_tax - 5, 50, 75)

    def rule_rate(s):
        if not s.planned:
            a = clamp(T(T(T(s.infl - s.infl_base) * 1.5) + s.rate_n), 0, 20)
            s.rate = T(s.rate + clamp(T(a - s.rate), -1, 1))

    def auto_quarter(s):
        """Автопилот игрока: только отмеченные галочки; черновик следует за целью."""
        if s.auto_war:
            s.rule_war()
            s.tgt_military = s.goal_military
        if s.auto_tax:
            s.rule_tax()
            s.tgt_tax = s.goal_tax
        if s.auto_rate:
            s.rule_rate()

    def apply(s):
        """Кнопка «Применить»: черновик становится целью, если замок снят и что-то отличается."""
        if s.apply_cd < 1 and any(s.lvl("tgt_", k) != s.lvl("goal_", k) for k in LAWS):
            for k in LAWS:
                setattr(s, "goal_" + k, s.lvl("tgt_", k))
            s.apply_cd = gen.LOCK_MONTHS

    def ai_quarter(s):
        s.rule_war()
        t_b = T(s.balance * 1000)
        t_g = T(s.gdp * gen.AI_TAX_RELAX_PERMILLE)
        if s.dr > .6 or s.balance < 0:
            s.goal_tax = clamp(s.goal_tax + 5, 0, 75)
        elif t_b > t_g and s.dr < .3 and s.goal_tax > 50:
            s.goal_tax = clamp(s.goal_tax - 5, 50, 75)
        elif s.balance > 0 and s.dr < .3:
            s.goal_invest = clamp(s.goal_invest + 5, 0, 70)
        s.rule_rate()
        t_p = T(s.debt_cap * gen.AI_PRINT_DEBT)
        if s.dr > t_p and s.balance < 0 and T(s.infl - s.infl_base) < gen.AI_PRINT_EXCESS:
            s.print_do()

    def fac_cap(s):
        civ, mil, nav = s.fac
        return T(T(civ + T(mil * gen.FAC_W_MIL)) + T(nav * gen.FAC_W_NAV))

    def gdp_buildings(s):
        """Зеркало woc_econ_gdp_buildings: ВВП двигается на долю изменения фабричных мощностей за месяц."""
        now = s.fac_cap()
        d = clamp(T(now - s.fcap), -gen.FAC_MAX_DELTA, gen.FAC_MAX_DELTA)
        d = T(T(d * gen.FAC_ELASTICITY) * s.gdp)
        d = T(d / T(s.fcap + gen.FAC_SMOOTH))
        lim = T(s.gdp * gen.FAC_MAX_SHARE)
        d = clamp(d, -lim, lim)
        s.gdp += d
        s.bld_gain = d
        s.fcap = now

    def month(s):
        s.treasury += s.balance
        s.gdp = clamp(T(s.gdp + T(T(s.gdp * s.growth_year) / 1200)), 1, 1e6)
        s.gdp_buildings()
        s.gdp = clamp(s.gdp, 1, 1e6)
        s.settle()
        if not s.ai:
            s.inertia(gen.INERTIA)
            s.inst_month()
            s.progs_month()
            s.apply_cd = max(0, s.apply_cd - 1)
            s.rate_cd = max(0, s.rate_cd - 1)
            s.print_cd = max(0, s.print_cd - 1)
            s.bm += 1
            if s.bm > 11:
                s.bm = 0
                s.apply_cd = 0
                s.rate_cd = 0
                if s.auto_apply:
                    s.apply()
        s.q += 1
        if s.q > 2:
            s.q = 0
            s.quarterly()
            if s.ai:
                s.inertia(gen.INERTIA * gen.QUARTER_MONTHS)
                s.recalc()
        if not s.ai:
            s.recalc()

    def inertia(s, step):
        for k in s.laws():
            d = clamp(s.lvl("goal_", k) - s.lvl("pct_", k), -step, step)
            setattr(s, "pct_" + k, s.lvl("pct_", k) + d)


def run(name, c, years=12, tweak=None, step=24):
    print(f"--- {name}")
    for m in range(years * 12 + 1):
        if tweak:
            tweak(c, m)
        if m % step == 0:
            extra = ""
            if c.has_mod:
                extra = f"stab {c.m['stab']:+.1f} build {c.m['build']:+.1f} cg {c.m['cg']:+.1f}"
            print(f"y{m / 12:4.1f} gdp {c.gdp:9.1f} tr {c.treasury:7.2f} debt {c.debt:8.2f} dr {c.dr:5.2f} "
                  f"bal {c.balance:+7.3f} gr {c.growth_year:+5.2f} infl {c.infl:7.2f} rate {c.rate:5.2f} "
                  f"dflt {c.defaults}/{c.default_q} prints {c.prints} " + extra)
        c.month()
    return c


if __name__ == "__main__":
    run("human default (USA seed, no input)", C(4.1, ai=False))
    run("AI USA", C(4.1, debt_cap=gen.DEBT_CAP_RESERVE))
    run("AI BRA", C(554.2))
    run("AI SOV planned", C(3, planned=True))

    def spend(c, m):
        if m == 0:
            c.goal_social = 100
            c.goal_military = 100
            c.goal_invest = 100
            c.goal_tax = 0
            c.goal_corp = 0
    run("human deficit spiral (goals social/mil/inv 100, taxes 0)", C(4.1, ai=False), tweak=spend, years=20, step=12)

    def austerity(c, m):
        if m == 0:
            c.goal_tax = 100
            c.goal_corp = 100
            c.goal_social = 0
            c.goal_military = 0
    run("human austerity", C(4.1, ai=False), tweak=austerity)
    run("human at war, default budget", C(4.1, ai=False, war=True), years=6, step=12)
    run("AI at war", C(4.1, war=True), years=8, step=12)

    def printer(c, m):
        c.print_click()
    run("human prints money as often as allowed (default budget at war)", C(4.1, ai=False, war=True), tweak=printer,
        years=6, step=12)
