"""Python-зеркало скриптов экономики WOC (рукописный woc_economy_effects.txt и сгенерированный расчёт) с усечением
до трёх знаков после каждой операции. Нужно для подбора чисел и тестов; это модель, написанная вручную по скриптам,
а не запуск игры: совпадение с игрой не проверено. Константы берутся из woc_economy_gui_gen.py.

Запуск из корня репозитория: python3 -I tools/woc_economy_sim.py
"""
import importlib.util
import math
import os

_spec = importlib.util.spec_from_file_location(
    "woc_economy_gui_gen", os.path.join(os.path.dirname(os.path.abspath(__file__)), "woc_economy_gui_gen.py"))
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)
def T(x): return math.trunc(x * 1000) / 1000
def clamp(x, lo, hi): return max(lo, min(hi, x))
LAWS = {l["id"]: l for l in gen.LAWS}

class C:
    def __init__(s, infl_base=3.0, planned=False, ai=True, major=True):
        s.gdp = 100.0; s.treasury = 0.0; s.debt = 0.0
        s.ai = ai; s.planned = planned; s.has_mod = ai is False or major
        s.infl_base = infl_base; s.infl = infl_base; s.cycle = 0.0
        s.rate = T(clamp(4 + T(T(infl_base - 2) * 1.5), 0, 20)) if not planned else 4.0
        s.rate_n = s.rate
        for k in LAWS: setattr(s, "pct_" + k, 50.0); setattr(s, "goal_" + k, 50.0); setattr(s, "tgt_" + k, 50.0)
        s.apply_cd = 0; s.rate_cd = 0; s.bm = 0; s.q = 0
        s.recalc()
    def lvl(s, p, k): return getattr(s, p + k)
    def shares(s, p):
        out = {}
        for k, l in LAWS.items():
            share = T(T(s.lvl(p, k) * (l["span"] / 100)) + l["base"])
            out[k] = (share, T(T(T(s.gdp / 12) * share) / 100))
        return out
    def growth(s, p):
        gy = gen.GROWTH_BASE
        for k, l in LAWS.items():
            if l["growth"]:
                t = T(T(s.lvl(p, k) - 50) * abs(l["growth"]))
                gy = T(gy + t) if l["growth"] > 0 else T(gy - t)
        return T(gy + s.g_ext)
    def recalc(s):
        s.dr = clamp(T(s.debt / s.gdp), 0, 1.5)
        ir = T(T(s.dr * 4) + 4)
        ir = T(ir + T(T(s.rate - s.rate_n) * gen.RATE_INTEREST))
        s.ir = clamp(ir, 0.5, 40)
        s.interest = T(T(s.debt * s.ir) / 1200)
        s.admin = T(T(s.gdp / 12) * 0.05)
        ge = s.cycle
        ge = T(ge - T(clamp(T(T(s.infl - s.infl_base) - gen.INFL_FREE), 0, gen.INFL_CAP) * gen.INFL_GROWTH_PENALTY))
        ge = T(ge - T((s.rate - s.rate_n) * gen.RATE_GROWTH))
        ge = T(ge - T(clamp(T(s.dr - gen.DEBT_GROWTH_FROM), 0, 0.9) * gen.DEBT_GROWTH))
        s.g_ext = ge
        sh = s.shares("pct_")
        s.income = T(sh["tax"][1] + sh["corp"][1])
        s.expense = T(s.admin + sh["social"][1] + sh["military"][1] + sh["invest"][1] + s.interest)
        s.balance = T(s.income - s.expense)
        s.growth_year = s.growth("pct_")
        s.sh = sh
        if s.has_mod: s.mods()
    def mods(s):
        m = {}
        for key, _, _ in gen.MODS:
            v = 0.0
            for k, l in LAWS.items():
                if key in l["mods"]: v = T(v + T(T(s.lvl("pct_", k) - 50) * l["mods"][key]))
            m[key] = v
        for thr, eff in gen.DEBT_TIERS:
            if s.dr > thr:
                for key, val in eff.items(): m[key] += val
        m["stab"] = T(m["stab"] - T(clamp(T(T(s.infl - s.infl_base) - gen.INFL_FREE), 0, gen.INFL_CAP) * gen.INFL_STAB_PENALTY))
        s.m = m
    def quarterly(s):
        d = clamp(T(T(-s.balance * 1200) / s.gdp), -10, 30)
        t = T(T(d * gen.DEFICIT_INFL) + s.infl_base)
        t = T(t - T((s.rate - s.rate_n) * gen.RATE_INFL))
        s.infl = clamp(T(s.infl + T(T(t - s.infl) * gen.INFL_SMOOTH)), 0, 1000)
        if s.cycle > .3: s.cycle = T(s.cycle - .3)
        elif s.cycle < -.3: s.cycle = T(s.cycle + .3)
        else: s.cycle = 0.0
        if s.ai:
            if s.dr > .6 or s.balance < 0: s.goal_tax = clamp(s.goal_tax + 5, 0, 75)
            elif s.balance > 0 and s.dr < .3: s.goal_invest = clamp(s.goal_invest + 5, 0, 70)
            if not s.planned:
                a = clamp(T(T(T(s.infl - s.infl_base) * 1.5) + s.rate_n), 0, 20)
                s.rate = T(s.rate + clamp(T(a - s.rate), -1, 1))
    def month(s):
        s.treasury += s.balance
        s.gdp = clamp(T(s.gdp + T(T(s.gdp * s.growth_year) / 1200)), 1, 1e6)
        if s.treasury < 0: s.debt += -s.treasury; s.treasury = 0.0
        if not s.ai:
            s.inertia(gen.INERTIA)
            s.apply_cd = max(0, s.apply_cd - 1); s.rate_cd = max(0, s.rate_cd - 1)
            s.bm += 1
            if s.bm > 11: s.bm = 0; s.apply_cd = 0; s.rate_cd = 0
        s.q += 1
        if s.q > 2:
            s.q = 0; s.quarterly()
            if s.ai:
                s.inertia(gen.INERTIA * gen.QUARTER_MONTHS); s.recalc()
        if not s.ai: s.recalc()
    def inertia(s, step):
        for k in LAWS:
            d = clamp(s.lvl("goal_", k) - s.lvl("pct_", k), -step, step)
            setattr(s, "pct_" + k, s.lvl("pct_", k) + d)

def run(name, c, years=12, tweak=None):
    print(f"--- {name}")
    for m in range(years * 12 + 1):
        if tweak: tweak(c, m)
        if m % 24 == 0:
            print(f"y{m//12:2d} gdp {c.gdp:9.1f} tr {c.treasury:8.2f} debt {c.debt:8.2f} dr {c.dr:5.2f} bal {c.balance:+7.3f} "
                  f"gr {c.growth_year:+5.2f} infl {c.infl:7.2f} rate {c.rate:5.2f} " + (f"stab {c.m['stab']:+.1f} build {c.m['build']:+.1f}" if c.has_mod else ""))
        c.month()
    return c

if __name__ == "__main__":
    run("human default (USA seed, no input)", C(4.1, ai=False))
    run("AI USA", C(4.1))
    run("AI BRA", C(554.2))
    run("AI SOV planned", C(3, planned=True))
    def spend(c, m):
        if m == 0:
            c.goal_social = 100; c.goal_military = 100; c.goal_invest = 100; c.goal_tax = 0; c.goal_corp = 0
    run("human deficit spiral (goals social/mil/inv 100, taxes 0)", C(4.1, ai=False), tweak=spend)
    def austerity(c, m):
        if m == 0: c.goal_tax = 100; c.goal_corp = 100; c.goal_social = 0; c.goal_military = 0
    run("human austerity", C(4.1, ai=False), tweak=austerity)
