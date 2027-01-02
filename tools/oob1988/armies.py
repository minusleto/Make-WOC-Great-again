#!/usr/bin/env python3
"""Templates and armies of 1988; generate.py writes the files."""
import glob, itertools, os, re

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'


def rd(p):
    return open(p, encoding='utf-8-sig', errors='replace').read()


# ------------------------------------------------------------------ map
loc = rd(glob.glob(R + 'localisation/**/victory_points_l_english.yml', recursive=True)[0])
VPNAME = {int(p): n for p, n in re.findall(r'VICTORY_POINTS_(\d+):\d*\s*"([^"]*)"', loc)}
CITY = {}   # (owner, name) -> province
PROVS = {}  # owner -> provinces with a victory point
# provinces someone else holds at game start (set_province_controller) are not used for garrisons
OCC = {p for f in glob.glob(R + 'history/states/*.txt') for p in re.findall(r'set_province_controller\s*=\s*(\d+)', rd(f))}
for f in glob.glob(R + 'history/states/*.txt'):
    t = rd(f)
    own = re.search(r'\bowner\s*=\s*(\w+)', t)
    if not own:
        continue
    own = own[1]
    inside = set(re.search(r'\bprovinces\s*=\s*\{([^}]*)\}', t)[1].split())
    for p, comment in re.findall(r'victory_points\s*=\s*\{\s*(\d+)\s+[\d.]+[ \t]*(?:#([^\n}]*))?\s*\}', t) + \
            re.findall(r'victory_points\s*=\s*\{\s*(\d+)[ \t]*#([^\n]*)\n\s*[\d.]+\s*\}', t):
        if p not in inside or p in OCC:
            continue
        PROVS.setdefault(own, set()).add(int(p))
        for n in (VPNAME.get(int(p)), comment.strip()):
            if n:
                CITY.setdefault((own, n), int(p))


def cities(owner, names):
    out, missing = [], []
    for n in names.split():
        n = n.replace('_', ' ')
        if (owner, n) in CITY:
            out.append(CITY[(owner, n)])
        else:
            missing.append(n)
    if missing:
        print('  not found', owner, missing)
    if not out:
        out = sorted(PROVS[owner])
        print('  fallback: all cities of', owner)
    return out


# ------------------------------------------------------------------ templates
# Notation of docs/design/divisions-design-1988.md, section 4.3: one column per "/", a column may mix
# battalions of one group only. Air assault, BMD and helicopter companies are not in the mod yet,
# so plain infantry and paratroopers stand in for them.
BATTALIONS = {
    'Т': 'medium_armor', 'ЛТ': 'light_armor', 'БМП': 'armored_infantry', 'БТР': 'mechanized',
    'МП': 'motorized', 'П': 'infantry', 'ПД': 'paratrooper', 'Г': 'mountaineers', 'МР': 'marine',
    'Опч': 'militia', 'Ирр': 'irregular_infantry',
    'А': 'mot_artillery_brigade', 'Абукс': 'artillery_brigade', 'РСЗО': 'mot_rocket_artillery_brigade',
    'ЗА': 'mot_anti_air_brigade', 'ЗАбукс': 'anti_air_brigade',
    'ПТ': 'mot_anti_tank_brigade', 'ПТбукс': 'anti_tank_brigade',
}
COMPANIES = {
    'разв': 'recon', 'разв(м)': 'mot_recon', 'сап': 'engineer', 'связь': 'signal_company',
    'снаб': 'logistics_company', 'рем': 'maintenance_company', 'мед': 'field_hospital',
}


def T(columns, support=''):
    cols = [[BATTALIONS[name] for n, name in re.findall(r'(\d+)(\S+)', col) for _ in range(int(n))]
            for col in columns.split('/')]
    return cols, [COMPANIES[c] for c in support.split()]


ARMY = 'разв(м) сап связь снаб рем'    # five companies of the big armies
PACT = 'разв(м) сап связь рем'
BERLIN = T('3П', 'сап')

# Warsaw Pact: one motor rifle and one tank division for the three smaller armies
MRD = T('4Т / 2БМП / 4БТР / 2А / 1РСЗО 1ЗА 1ПТ', PACT)
TD = T('3Т / 3Т / 2БМП / 3А / 1РСЗО 1ЗА', PACT)
AB = T('3ПД', 'разв сап')

TEMPLATES = {
    'SOV': {
        'Motor Rifle Division': T('4Т / 3БМП / 3БТР / 3А / 1РСЗО 1ПТ 1ЗА', ARMY),
        'Tank Division': T('3Т / 3Т / 4БМП / 3А / 1РСЗО 1ЗА', ARMY),
        'Airborne Division': T('3ПД / 3ПД / 1Абукс 1ПТбукс', 'разв сап связь мед'),
        'Defence Division': T('5П / 1Т / 3Абукс 1ПТбукс', 'разв сап'),
    },
    'USA': {
        'Mechanized Division': T('3Т / 2Т / 3БМП / 3БТР / 3А 1РСЗО 1ЗА', ARMY),
        'Armored Division': T('3Т / 3Т / 3БМП / 2БТР / 3А 1РСЗО 1ЗА', ARMY),
        'Light Infantry Division': T('3П / 3П / 2Абукс', 'разв сап связь мед снаб'),
        # The design has 4МР / 4МР. Three such divisions and the 82nd make 32 special forces
        # battalions, over the limit of 24, so the second regiment stays motorized.
        'Marine Division': T('4МР / 4МП / 1Т / 3БТР / 2А 1ЗА', 'разв(м) сап связь снаб мед'),
        'Motorized Infantry Division': T('4МП / 4МП / 2А 1ЗА', ARMY),
        'Air Assault Division': T('3П / 3П / 3П / 2Абукс 1ПТбукс', 'разв сап связь снаб'),
        'US Airborne Division': T('4ПД / 4ПД / 1ЛТ / 2Абукс 1ПТбукс', 'разв сап связь мед снаб'),
        'Allied Berlin Brigade': BERLIN,
    },
    'GER': {
        'Panzer Division': T('3Т / 3Т / 4БМП / 3А 1РСЗО 1ЗА', ARMY),
        'Panzergrenadier Division': T('4Т / 3БМП / 2БМП 1БТР / 3А 1РСЗО 1ЗА', ARMY),
        'Mountain Division': T('3Г / 3Г / 2Абукс 1ПТбукс', 'разв сап связь мед снаб'),
        'Parachute Division': T('4ПД / 4ПД / 2ПТбукс', 'разв сап связь мед'),
    },
    'PRE': {'Motor Rifle Division': MRD, 'Tank Division': TD},
    'POL': {'Motor Rifle Division': MRD, 'Tank Division': TD, 'Airborne Brigade': AB},
    'CZE': {'Tank Division': TD, 'Motor Rifle Division': MRD, 'Airborne Brigade': AB},
    'ENG': {
        'Armoured Division': T('4Т / 4БТР / 3А 1ЗА', ARMY),
        'Motorized Infantry Division': T('3МП / 3МП / 2А', 'разв(м) сап связь снаб мед'),
        'Parachute Brigade': T('2ПД 2П / 1Абукс', 'разв сап'),
        'Allied Berlin Brigade': BERLIN,
    },
    'FRA': {
        'Division Blindee': T('3Т / 2БМП 1МП / 2А 1ЗА', 'разв(м) сап связь снаб'),
        'Division d\'Infanterie': T('3МП / 1ЛТ / 2А', 'разв(м) сап связь'),
        'Parachute Division': T('3ПД / 3ПД / 1ЛТ / 1Абукс 1ПТбукс', 'разв сап связь мед'),
        'Mountain Division': T('3Г / 3Г / 2Абукс', 'разв сап связь мед'),
        'Motorized Infantry Division': T('3МП / 2МП / 1ЛТ / 2А', 'разв(м) сап связь'),
        'Division Legere Blindee': T('3ЛТ / 3МП / 1А 1ПТ', 'разв(м) сап связь'),
        'Division Aeromobile': T('3П / 2ПТбукс', 'разв сап связь'),
        'Allied Berlin Brigade': BERLIN,
    },
    'PRC': {
        'Army Infantry Division': T('3П / 3П / 3П / 1Т / 2Абукс 1ЗАбукс', 'разв сап'),
        'Regional Division': T('3Опч / 3Опч / 1Абукс', 'сап'),
        'Army Tank Division': T('3Т / 3Т / 3БТР / 2А 1ЗА', 'разв(м) сап'),
        'Airborne Division': T('3ПД', 'разв сап'),
    },
}


# ------------------------------------------------------------------ orders of battle
# (template, names, owner of the province, cities, experience, equipment)
def ordinal(n):
    return '%d%s' % (n, 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))


def numbered(n, suffix, start):
    return ['%s %s' % (ordinal(i), suffix) for i in range(start, start + n)]


class Army:
    def __init__(self):
        self.rows = []
        self.count = {}

    def add(self, template, n, owner, where, exp, eq=1.0, names=None, suffix=None):
        provs = cities(owner, where)
        if names is None:
            suffix = suffix or template
            start = self.count.get(suffix, 0) + 1
            self.count[suffix] = start + n - 1
            names = numbered(n, suffix, start)
        assert len(names) == n, (template, n, names)
        cyc = itertools.cycle(provs)
        self.rows += [(template, nm, next(cyc), exp, eq) for nm in names]


def build():
    A = {}

    # USSR: 52 tank, 150 motor rifle, 7 airborne, 2 defence divisions (early 1987)
    a = A['SOV'] = Army()
    GSFG = 'Magdeburg Dresden Leipzig Erfurt Weimar Jena Neustrelitz Stralsund Chemnitz Rostocj Seelow'
    a.add('Tank Division', 10, 'PRE', GSFG, 0.4, suffix='Guards Tank Division')
    a.add('Motor Rifle Division', 9, 'PRE', GSFG, 0.4, suffix='Guards Motor Rifle Division')
    a.add('Tank Division', 1, 'POL', 'Warsaw Łódź', 0.35)
    a.add('Motor Rifle Division', 1, 'POL', 'Łódź', 0.35)
    a.add('Tank Division', 2, 'CZE', 'Olomouc Liberec', 0.35)
    a.add('Motor Rifle Division', 3, 'CZE', 'Olomouc Liberec Aussig', 0.35)
    a.add('Tank Division', 2, 'HUN', 'Budapest Szekesfehervar Debrecen', 0.35)
    a.add('Motor Rifle Division', 2, 'HUN', 'Budapest Debrecen', 0.35)
    west = 'Minsk Brest Gomel Mogilev Vitebsk Kiev Lviv Lutsk Zhytomyr Vinnytsia Ternopil Kharkov Dnipropetrovsk Odessa'
    north = 'Leningrad Riga Tallinn Wilno Kaunas Pskov Novgorod'
    centre = 'Moscow Smolensk Kalinin Tula Ryazan Gorki Kazan Kursk Voronezh Saratov'
    south = 'Tbilisi Yerevan Baku Grozny Krasnodar Rostov Stavropol Chisinău'
    asia = 'Tashkent Alma-Ata Frunze Ashkhabad Stalinabad Samarkand'
    ural = 'Sverdlovsk Chelyabinsk Ufa Novosibirsk Omsk Krasnoyarsk'
    east = 'Irkutsk Chita Ulan-Ude Khabarovsk Vladivostok Blagoveshchensk'
    a.add('Tank Division', 17, 'SOV', west, 0.25)
    a.add('Tank Division', 3, 'SOV', north, 0.25)
    a.add('Tank Division', 7, 'SOV', centre, 0.15, 0.5)
    a.add('Tank Division', 3, 'SOV', ural, 0.1, 0.4)
    a.add('Tank Division', 7, 'SOV', east, 0.25)
    a.add('Motor Rifle Division', 20, 'SOV', west, 0.2)
    a.add('Motor Rifle Division', 20, 'SOV', west, 0.1, 0.4)
    a.add('Motor Rifle Division', 12, 'SOV', north, 0.2, 0.7)
    a.add('Motor Rifle Division', 20, 'SOV', centre, 0.1, 0.4)
    a.add('Motor Rifle Division', 20, 'SOV', south, 0.15, 0.6)
    a.add('Motor Rifle Division', 10, 'SOV', asia, 0.3, 0.9)
    a.add('Motor Rifle Division', 8, 'SOV', ural, 0.1, 0.35)
    a.add('Motor Rifle Division', 25, 'SOV', east, 0.2, 0.8)
    a.add('Airborne Division', 7, 'SOV', 'Pskov Tula Kaunas Vitebsk Ryazan Chisinău Baku', 0.5, suffix='Guards Airborne Division')
    a.add('Defence Division', 2, 'SOV', 'Murmansk Vladivostok', 0.15, 0.6)

    # USA: 4 armored, 6 mechanized, 2 infantry, 4 light, air assault, airborne, plus 3 Marine divisions
    a = A['USA'] = Army()
    home = 'USA'
    us_all = sorted(PROVS['USA'])
    def us(template, names, step, exp, eq=1.0):
        a.rows.extend((template, nm, us_all[(step + 5 * i) % len(us_all)], exp, eq) for i, nm in enumerate(names))
    a.add('Armored Division', 2, 'GER', 'Frankfurt Würtzburg Kassel Nuremberg', 0.5, names=['1st Armored Division', '3rd Armored Division'])
    a.add('Mechanized Division', 2, 'GER', 'Wiesbaden Mainz Würtzburg Coburg', 0.5, names=['3rd Infantry Division', '8th Infantry Division'])
    us('Armored Division', ['2nd Armored Division', '1st Cavalry Division'], 0, 0.4)
    us('Mechanized Division', ['1st Infantry Division', '4th Infantry Division', '5th Infantry Division', '24th Infantry Division'], 11, 0.4)
    us('Motorized Infantry Division', ['2nd Infantry Division', '9th Infantry Division'], 23, 0.4)
    us('Light Infantry Division', ['6th Light Infantry Division', '7th Light Infantry Division', '10th Mountain Division', '25th Light Infantry Division'], 31, 0.35)
    us('Air Assault Division', ['101st Airborne Division'], 41, 0.55)
    us('US Airborne Division', ['82nd Airborne Division'], 47, 0.6)
    us('Marine Division', ['1st Marine Division', '2nd Marine Division', '3rd Marine Division'], 53, 0.55)

    # West Germany: 12 divisions
    a = A['GER'] = Army()
    a.add('Panzer Division', 6, 'GER', 'Hannover Münster Koblenz Regensburg Ulm Hamm', 0.4,
          names=['1. Panzerdivision', '3. Panzerdivision', '5. Panzerdivision', '12. Panzerdivision', '10. Panzerdivision', '7. Panzerdivision'])
    a.add('Panzergrenadier Division', 4, 'GER', 'Lüneburg Augsburg Kiel Kassel', 0.4,
          names=['2. Panzergrenadierdivision', '4. Panzergrenadierdivision', '6. Panzergrenadierdivision', '11. Panzergrenadierdivision'])
    a.add('Mountain Division', 1, 'GER', 'Munich', 0.45, names=['1. Gebirgsdivision'])
    a.add('Parachute Division', 1, 'GER', 'Stuttgart', 0.45, names=['1. Luftlandedivision'])

    # East Germany: 2 tank, 4 motor rifle divisions
    a = A['PRE'] = Army()
    a.add('Tank Division', 2, 'PRE', 'Neustrelitz Dresden', 0.35, suffix='Panzerdivision')
    a.add('Motor Rifle Division', 4, 'PRE', 'Erfurt Leipzig Stralsund Magdeburg', 0.3, suffix='Motorised Rifle Division')

    # Britain: three armoured divisions in Germany, one infantry, one airborne brigade
    a = A['ENG'] = Army()
    a.add('Armoured Division', 3, 'GER', 'Hannover Münster Hamm', 0.55,
          names=['1st Armoured Division', '3rd Armoured Division', '4th Armoured Division'])
    a.add('Motorized Infantry Division', 1, 'ENG', 'Leeds', 0.4, names=['2nd Infantry Division'])
    a.add('Parachute Brigade', 1, 'ENG', 'Portsmouth', 0.55, names=['5th Airborne Brigade'])

    # France
    a = A['FRA'] = Army()
    a.add('Division Blindee', 3, 'GER', 'Trier Saarbrücken Freiburg', 0.45,
          names=['1re Division Blindee', '3e Division Blindee', '5e Division Blindee'])
    a.add('Division Blindee', 3, 'FRA', 'Metz Nancy Besancon', 0.4,
          names=['2e Division Blindee', '7e Division Blindee', '10e Division Blindee'])
    a.add('Division d\'Infanterie', 2, 'FRA', 'Amiens Limoges', 0.3, names=['8e Division d\'Infanterie', '15e Division d\'Infanterie'])
    a.add('Parachute Division', 1, 'FRA', 'Toulouse', 0.6, names=['11e Division Parachutiste'])
    a.add('Mountain Division', 1, 'FRA', 'Lyon', 0.5, names=['27e Division Alpine'])
    a.add('Motorized Infantry Division', 1, 'FRA', 'Nantes', 0.5, names=['9e Division d\'Infanterie de Marine'])
    a.add('Division Legere Blindee', 1, 'FRA', 'Marseille', 0.55, names=['6e Division Legere Blindee'])
    a.add('Division Aeromobile', 1, 'FRA', 'Nancy', 0.45, names=['4e Division Aeromobile'])

    # Poland: 5 tank, 8 motor rifle divisions (3 full, 5 cadre), two brigades
    a = A['POL'] = Army()
    a.add('Tank Division', 5, 'POL', 'Warsaw Łódź Katowice Lublin Białystok', 0.3, suffix='Armoured Division')
    a.add('Motor Rifle Division', 3, 'POL', 'Krakow Warsaw Radom', 0.3, suffix='Mechanised Division')
    a.add('Motor Rifle Division', 5, 'POL', 'Płock Kielce Tarnów Siedlce Suwałki', 0.1, 0.4, suffix='Mechanised Division')
    a.add('Airborne Brigade', 2, 'POL', 'Krakow Lublin', 0.45, names=['6th Airborne Brigade', '7th Coastal Assault Brigade'])

    # Czechoslovakia
    a = A['CZE'] = Army()
    a.add('Tank Division', 5, 'CZE', 'Plzen Tábor Budweis Brno Prague', 0.3)
    a.add('Motor Rifle Division', 5, 'CZE', 'Carlsbad Plzen Bratislava Žilina Kosice', 0.25)
    a.add('Airborne Brigade', 1, 'CZE', 'Prague', 0.45, names=['22nd Airborne Regiment'])

    # China: 13 tank, 80 infantry divisions of the group armies, 73 regional, 3 airborne
    a = A['PRC'] = Army()
    every = ' '.join(sorted({n.replace(' ', '_') for (o, n), p in CITY.items() if o == 'PRC'}))
    a.add('Army Tank Division', 13, 'PRC', every, 0.25, suffix='Tank Division')
    a.add('Army Infantry Division', 80, 'PRC', every, 0.2, 0.9, suffix='Infantry Division')
    a.add('Regional Division', 73, 'PRC', every, 0.05, 0.6, suffix='Garrison Division')
    a.add('Airborne Division', 3, 'PRC', every, 0.3, suffix='Airborne Division')
    # West Berlin (province 13395): the three Allied brigades. West German troops were not allowed there.
    for tag, nm, exp in (('USA', 'Berlin Brigade', 0.45), ('ENG', 'Berlin Infantry Brigade', 0.45),
                         ('FRA', 'Forces Francaises a Berlin', 0.4)):
        A[tag].rows.append(('Allied Berlin Brigade', nm, 13395, exp, 1.0))
    return A


def write_oob(tag, army):
    templates = TEMPLATES[tag]
    used = []
    for r in army.rows:
        if r[0] not in used:
            used.append(r[0])
    out = ['# Боёвка 1988: стартовые сухопутные войска. Один шаблон в игре — одно реальное соединение.\n'
           '# Числа по docs/research/forces-1988*.md и oob-1988.md, состав шаблонов и гарнизоны приблизительные.\n\n']
    for name in used:
        cols, sup = templates[name]
        out.append('division_template = {\n\tname = "%s"\n\tregiments = {\n' % name)
        out += ['\t\t%s = { x = %d y = %d }\n' % (b, x, y) for x, col in enumerate(cols) for y, b in enumerate(col)]
        out.append('\t}\n\tsupport = {\n')
        out += ['\t\t%s = { x = 0 y = %d }\n' % (b, y) for y, b in enumerate(sup)]
        out.append('\t}\n}\n\n')
    out.append('units = {\n')
    for template, nm, prov, exp, eq in army.rows:
        out.append('\tdivision = {\n\t\tname = "%s"\n\t\tlocation = %d\n\t\tdivision_template = "%s"\n'
                   '\t\tstart_experience_factor = %g\n\t\tstart_equipment_factor = %g\n\t}\n' % (nm, prov, template, exp, eq))
    out.append('}\n')
    open(R + 'history/units/%s_1988.txt' % tag, 'w', encoding='utf-8-sig', newline='\n').write(''.join(out))
