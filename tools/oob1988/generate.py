#!/usr/bin/env python3
"""Write history/units/<TAG>_1988.txt and <TAG>_1988_nsb.txt, keep history/countries in step.

Run from anywhere: python3 -I tools/oob1988/generate.py
Edit armies.py / armies_extra.py / the tables below, never the generated files.
"""
import collections
import glob
import os
import re
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
def rd(p): return re.sub(r'#[^\n]*','',open(p,encoding='utf-8-sig',errors='replace').read())
def block(s,i):
    j=s.index('{',i);d=0
    for k in range(j,len(s)):
        d+={'{':1,'}':-1}.get(s[k],0)
        if not d: return s[j+1:k],k+1
def top(s):
    i=0
    for m in re.finditer(r'([\w.]+)\s*=\s*\{',s):
        if m.start()<i: continue
        b,i=block(s,m.start()); yield m[1],b
def equipments():
    arch,year={},{}
    for f in glob.glob(R+'common/units/equipment/*.txt'):
        for k,b in top(rd(f)):
            if k=='equipments':
                for n,e in top(b):
                    a=re.search(r'\barchetype\s*=\s*(\w+)',e); y=re.search(r'\byear\s*=\s*(\d+)',e)
                    if a: arch[n]=a[1]; year[n]=int(y[1]) if y else 0
    return arch,year
def enables():
    out=collections.defaultdict(set)
    for f in glob.glob(R+'common/technologies/*.txt'):
        for k,b in top(rd(f)):
            if k=='technologies':
                for n,t in top(b):
                    for kk,bb in top(t):
                        if kk=='enable_equipments': out[n]|=set(bb.split())
    return out
def techs(tag):
    s=rd(glob.glob(R+'history/countries/%s - *.txt'%tag)[0])
    return {t for m in re.finditer(r'set_technology\s*=\s*\{([^{}]*)\}',s) for t in re.findall(r'(\w+)\s*=\s*1',m[1])}


g = runpy.run_path(os.path.join(HERE, 'armies.py'), run_name='armies')
h = runpy.run_path(os.path.join(HERE, 'armies_extra.py'), run_name='armies_extra')
ARMIES = g['build']()
ARMIES.update(h['A'])

# ---------------------------------------------------------------- which tank each division gets
def seq(*pairs):
    return [t for t, n in pairs for _ in range(n)]

# SOV rows come in the order of the add() calls in oob.py. Only tank and motor rifle divisions have tanks.
SOV = (seq(('T-80U', 6), ('T-64', 4)) + seq(('T-64', 5), ('T-72', 4)) +            # GSFG
       seq(('T-72', 1), ('T-62', 1)) +                                             # Poland
       seq(('T-72', 2), ('T-72', 1), ('T-62', 2)) +                                # Czechoslovakia
       seq(('T-64', 2), ('T-64', 2)) +                                             # Hungary
       seq(('T-64', 9), ('T-72', 8)) + seq(('T-72', 3)) + seq(('T-62', 7)) +        # tank: west, north, centre
       seq(('T-55A', 3)) + seq(('T-72', 7)) +                                      # tank: ural, east
       seq(('T-64', 5), ('T-72', 5), ('T-62', 10)) + seq(('T-55A', 20)) +           # MR: west, west cadre
       seq(('T-72', 4), ('T-62', 8)) + seq(('T-55A', 20)) +                        # MR: north, centre cadre
       seq(('T-55A', 10), ('T-62', 10)) + seq(('T-62', 10)) + seq(('T-55A', 8)) +   # MR: south, asia, ural
       seq(('T-62', 15), ('T-55A', 10)) +                                          # MR: east
       seq(('T-55A', 2)))                                                          # coastal defence

BY_NAME = {
    'USA': {**{n: 'M1A1 Abrams' for n in ('1st Armored Division', '3rd Armored Division', '3rd Infantry Division',
                                          '8th Infantry Division', '2nd Armored Division', '1st Cavalry Division',
                                          '24th Infantry Division')},
            **{n: 'M60A3' for n in ('1st Infantry Division', '4th Infantry Division', '5th Infantry Division')},
            **{'%s Marine Division' % n: 'M60A1' for n in ('1st', '2nd', '3rd')}},
    'GER': {**{'%d. Panzerdivision' % n: 'Leopard 2A4' for n in (1, 3, 5)},
            **{'%d. Panzerdivision' % n: 'Leopard 2' for n in (7, 10, 12)},
            **{'%d. Panzergrenadierdivision' % n: 'Leopard 1' for n in (2, 4, 6, 11)}},
    'ENG': {'1st Armoured Division': 'Challenger 1', '3rd Armoured Division': 'Chieftain Mk 5',
            '4th Armoured Division': 'Chieftain Mk 5'},
    'FRA': {**{'%s Division Blindee' % n: 'AMX-30B (20 mm)' for n in ('1re', '3e', '5e')},
            **{'%s Division Blindee' % n: 'AMX-30B' for n in ('2e', '7e', '10e')}},
}
# (tank for the first N tank-carrying divisions of the list, tank for the rest)
FIRST = {'PRE': ('T-72', 1, 'T-55'), 'POL': ('T-72', 1, 'T-55'), 'CZE': ('T-72', 1, 'T-55'),
         'PRC': ('Type 69', 3, 'Type 59'), 'IRQ': ('T-55', 0, 'T-55'), 'PER': ('Chieftain', 0, 'Chieftain'),
         'YUG': ('T-55', 0, 'T-55')}


def has_tanks(tag, template):
    return any(b == 'medium_armor' for col in TEMPLATES[tag][template][0] for b in col)


def assign(tag, rows):
    tanked = [i for i, row in enumerate(rows) if has_tanks(tag, row[0])]
    if tag == 'SOV':
        assert len(SOV) == len(tanked), (len(SOV), len(tanked))
        return dict(zip(tanked, SOV))
    if tag in BY_NAME:
        return {i: BY_NAME[tag][rows[i][1]] for i in tanked}
    new, n, old = FIRST[tag]
    return {i: new if k < n else old for k, i in enumerate(tanked)}


# ---------------------------------------------------------------- designs
def country_file(tag):
    return glob.glob(R + 'history/countries/%s - *.txt' % tag)[0]


def designs_of(tag):
    """The designer variants of history/countries: tanks by name, IFVs and APCs by generation."""
    s = open(country_file(tag), encoding='utf-8-sig').read()
    found = re.findall(r'name = "([^"]+)"\s*\n\s*type = (mbt|ifv|mechanized)_chassis_(\d)', s)
    return ({name: int(n) for name, kind, n in found if kind == 'mbt'},
            {(kind + '_equipment', int(n)): name for name, kind, n in found if kind != 'mbt'})


# ---------------------------------------------------------------- equipment
ARCH, YEAR = equipments()
EN = enables()
NEED, MANPOWER = {}, {}
for f in glob.glob(R + 'common/units/*.txt'):
    for k, b in top(rd(f)):
        if k == 'sub_units':
            for n, u in top(b):
                m = re.search(r'\bmanpower\s*=\s*(\d+)', u)
                if m:
                    MANPOWER[n] = int(m[1])
                for kk, nb in top(u):
                    if kk == 'need':
                        NEED[n] = {a: int(v) for a, v in re.findall(r'(\w+)\s*=\s*(\d+)', nb)}
COST = {}
for f in glob.glob(R + 'common/units/equipment/*.txt'):
    for k, b in top(rd(f)):
        if k == 'equipments':
            for n, e in top(b):
                c = re.search(r'\bbuild_cost_ic\s*=\s*([\d.]+)', e)
                if c:
                    COST[n] = float(c[1])
FACTORIES = collections.Counter()
for f in glob.glob(R + 'history/states/*.txt'):
    t = rd(f)
    o = re.search(r'\bowner\s*=\s*(\w+)', t)
    m = re.search(r'\barms_factory\s*=\s*(\d+)', t)
    if o and m:
        FACTORIES[o[1]] += int(m[1])


def newest(tag, arch):
    have = set().union(*[EN.get(t, set()) for t in techs(tag)])
    c = [e for e in have if (ARCH.get(e) == arch or e == arch) and YEAR.get(e, 9999) <= 1988
         and not e.startswith('mbt_') and '_chassis_' not in e]
    if arch in have:  # the technology unlocks the archetype itself
        c += [e for e, a in ARCH.items() if a == arch and YEAR[e] <= 1988 and '_chassis_' not in e]
    return max(c, key=lambda e: YEAR[e]) if c else None


# Built in the tank designer with No Step Back: IFVs and APCs, as well as tanks.
DESIGNED = ('ifv_equipment', 'mechanized_equipment')


def design_of(tag, arch, designs):
    """(chassis, variant name) of the newest ready model the country has unlocked."""
    n = int(newest(tag, arch).rsplit('_', 1)[1])
    return '%s_chassis_%d' % (arch[:-len('_equipment')], n), designs[arch, n]


def split(total, weights):
    """Largest remainder: whole factories by weight."""
    if total <= 0 or not weights:
        return {}
    s = sum(weights.values())
    raw = {k: total * v / s for k, v in weights.items()}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: out[k] - raw[k])[:total - sum(out.values())]:
        out[k] += 1
    return {k: v for k, v in out.items() if v}


TANK_BUILDERS = {'SOV': ['T-80U', 'T-72'], 'USA': ['M1A1 Abrams'], 'GER': ['Leopard 2A4'],
                 'ENG': ['Challenger 1'], 'FRA': ['AMX-30B (20 mm)'], 'PRC': ['Type 69'],
                 'POL': ['T-72'], 'CZE': ['T-72'], 'YUG': ['T-55']}


def production(tag, need, factories, chassis):
    """Split the factories by what the army's equipment costs to build."""
    # IRQ and PER built no tanks or vehicles of their own in 1988
    local = tag not in ('IRQ', 'PER')
    cost = {}
    for arch, amount in need.items():
        if arch == 'mbt_equipment':
            if tag in TANK_BUILDERS:
                built = [COST['mbt_equipment_%d' % chassis[x]] for x in TANK_BUILDERS[tag]]
                cost['tank'] = amount * sum(built) / len(built)
        elif local or arch in ('infantry_equipment', 'artillery_equipment'):
            model = newest(tag, arch)
            if model:
                cost[arch] = amount * COST.get(model, COST.get(arch))
    # 30% of the military factories stay free for the player and for aircraft later
    total = max(1, round(factories * 0.7))
    # A country with twice as many factories as kinds of equipment builds every kind, a smaller
    # one only the kinds worth 2% of the army. Small arms also feed garrisons and new divisions,
    # so they get a tenth of the factories whatever their cost.
    order = sorted(cost, key=lambda k: (k != 'infantry_equipment', -cost[k]))
    floor = 0 if total >= 2 * len(cost) else 0.02 * sum(cost.values())
    lines = {k: 1 for k in order[:total] if k == 'infantry_equipment' or cost[k] >= floor}
    lines['infantry_equipment'] = max(1, round(total * 0.1))
    # each further factory goes where the army needs the most per factory
    for _ in range(total - sum(lines.values())):
        k = max(order, key=lambda k: cost[k] / (lines.get(k, 0) + 1))
        lines[k] = lines.get(k, 0) + 1
    return {k: lines[k] for k in order if k in lines}


def instant(tag, need, tanks, chassis, designs, lines, nsb):
    out = ['\ninstant_effect = {\n\t# Склад: 10% от штата всех дивизий страны.\n']
    for arch, v in sorted(need.items()):
        amount = int(round(v * 0.1, -1)) or 10
        if arch == 'mbt_equipment':
            name = collections.Counter(tanks).most_common(1)[0][0]
            eq = ('type = mbt_chassis_%d variant_name = "%s"' % (chassis[name], name) if nsb
                  else 'type = mbt_equipment_%d' % chassis[name])
        else:
            e = newest(tag, arch)
            if not e:
                continue
            if nsb and arch in DESIGNED:
                eq = 'type = %s variant_name = "%s"' % design_of(tag, arch, designs)
            else:
                eq = 'type = %s' % e
        out.append('\tadd_equipment_to_stockpile = { %s amount = %d producer = %s }\n' % (eq, amount, tag))
    out.append('\n\t# Линии на старте.\n')
    for arch, n in lines.items():
        if arch == 'tank':
            names = TANK_BUILDERS[tag]
            parts = split(n, {x: 1 for x in names})
            items = [(('type = mbt_chassis_%d creator = "%s" version_name = "%s"' % (chassis[x], tag, x)) if nsb
                      else 'type = mbt_equipment_%d creator = "%s"' % (chassis[x], tag), k)
                     for x, k in parts.items()]
        elif nsb and arch in DESIGNED:
            c, name = design_of(tag, arch, designs)
            items = [('type = %s creator = "%s" version_name = "%s"' % (c, tag, name), n)]
        else:
            items = [('type = %s creator = "%s"' % (newest(tag, arch), tag), n)]
        for eq, k in items:
            out.append('\tadd_equipment_production = {\n\t\tequipment = { %s }\n'
                       '\t\trequested_factories = %d\n\t\tefficiency = 50\n\t}\n' % (eq, k))
    out.append('}\n')
    return ''.join(out)


# ---------------------------------------------------------------- write
def rw(path, fn):
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = fn(raw.decode('utf-8-sig'))
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))


def sov_designs(t):
    if 'name = "T-55A"' in t:
        return t
    head = '\tlimit = { has_dlc = "No Step Back" }\n\tcreate_equipment_variant = {\n\t\tname = "T-64"'
    assert head in t
    return t.replace(head, head.replace('\tcreate_equipment_variant = {\n\t\tname = "T-64"', '')
                     + SOV_OLD + '\tcreate_equipment_variant = {\n\t\tname = "T-64"')


def hook(tag, manpower):
    def fn(t):
        t, n = re.subn(r'add_manpower = \d+(?=\noob = "%s_1988")' % tag, 'add_manpower = %d' % manpower, t)
        assert n == 1, tag
        if 'set_oob = "%s_1988_nsb"' % tag in t:
            return t
        line = 'oob = "%s_1988"\n' % tag
        assert t.count(line) == 1, tag
        return t.replace(line, line + 'if = {\n\tlimit = { has_dlc = "No Step Back" }\n'
                                      '\tset_oob = "%s_1988_nsb"\n}\n' % tag)
    return fn


for tag, army in ARMIES.items():
    ns = h['g'] if tag in h['A'] else g  # the module that knows this army's templates
    TEMPLATES = ns['TEMPLATES']
    ns['write_oob'](tag, army)
    base = open(R + 'history/units/%s_1988.txt' % tag, encoding='utf-8-sig').read()
    tank = assign(tag, army.rows)
    chassis, designs = designs_of(tag)
    assert set(tank.values()) <= set(chassis), (tag, set(tank.values()) - set(chassis))
    need = collections.Counter()
    needs = []  # what each division uses
    for template, *_ in army.rows:
        cols, sup = TEMPLATES[tag][template]
        needs.append(set())
        for b in [b for c in cols for b in c] + sup:
            need.update(NEED.get(b, {}))
            needs[-1].update(NEED.get(b, {}))
    lines = production(tag, need, FACTORIES[tag], chassis)
    for nsb in (False, True):
        it = iter(range(len(army.rows)))

        def add(m):
            i = next(it)
            v = []
            if i in tank:
                c = chassis[tank[i]]
                v.append('mbt_chassis_%d = { owner = "%s" version_name = "%s" }' % (c, tag, tank[i]) if nsb
                         else 'mbt_equipment_%d = { owner = "%s" }' % (c, tag))
            if nsb:
                for arch in DESIGNED:
                    if arch in needs[i] and newest(tag, arch):
                        c, name = design_of(tag, arch, designs)
                        v.append('%s = { owner = "%s" version_name = "%s" }' % (c, tag, name))
            if not v:
                return m[0]
            return m[1] + '\t\tforce_equipment_variants = { %s }\n' % ' '.join(v) + m[2]

        text = re.sub(r'(\tdivision = \{\n(?:\t\t[^\n]*\n)*?)(\t\}\n)', add, base)
        assert next(it, None) is None
        text += instant(tag, need, list(tank.values()), chassis, designs, lines, nsb)
        open(R + 'history/units/%s_1988%s.txt' % (tag, '_nsb' if nsb else ''), 'w',
             encoding='utf-8-sig', newline='\n').write(text)
    manpower = sum(MANPOWER[b] for row in army.rows
                   for part in (*TEMPLATES[tag][row[0]][0], TEMPLATES[tag][row[0]][1]) for b in part)
    rw(country_file(tag), hook(tag, manpower))
    print(tag, 'tanks', dict(collections.Counter(tank.values())), 'mil', FACTORIES[tag], 'lines', lines)
