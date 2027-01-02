"""Static checks of the generated 1988 armies: history/units against common/ and history/."""
import collections
import glob
import os
import re
import unittest

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
TAGS = 'SOV USA GER PRE ENG FRA POL CZE PRC IRQ PER YUG'.split()
# Yugoslav mountain brigades were over the special forces limit before this test was written.
SPECIAL_FORCES_OVER_LIMIT = {'YUG': 27}
# Iraq and Iran build only small arms and artillery.
NO_VEHICLE_INDUSTRY = {'IRQ', 'PER'}


def read(path):
    with open(path, encoding='utf-8-sig') as f:
        return re.sub(r'#[^\n]*', '', f.read())


def blocks(text):
    """Yield (key, body) for every `key = { body }` on the top level of text."""
    end = 0
    for m in re.finditer(r'([\w.]+)\s*=\s*\{', text):
        if m.start() < end:
            continue
        depth = 0
        for k in range(m.end() - 1, len(text)):
            depth += {'{': 1, '}': -1}.get(text[k], 0)
            if not depth:
                end = k + 1
                yield m[1], text[m.end():k]
                break


def definitions(pattern, section):
    for path in glob.glob(R + pattern):
        for key, body in blocks(read(path)):
            if key == section:
                yield from blocks(body)


def value(body, key):
    m = re.search(r'\b%s\s*=\s*(\w+)' % key, body)
    return m[1] if m else None


UNITS = {}
for name, body in definitions('common/units/*.txt', 'sub_units'):
    need = dict(blocks(body)).get('need', '')
    UNITS[name] = dict(group=value(body, 'group'), active=value(body, 'active') == 'yes',
                       special=value(body, 'special_forces') == 'yes',
                       manpower=int(value(body, 'manpower') or 0),
                       need={k: int(v) for k, v in re.findall(r'(\w+)\s*=\s*(\d+)', need)})
ARCHETYPE = {name: value(body, 'archetype') or name
             for name, body in definitions('common/units/equipment/*.txt', 'equipments')}
COST = {name: float(m[1]) for name, body in definitions('common/units/equipment/*.txt', 'equipments')
        if (m := re.search(r'\bbuild_cost_ic\s*=\s*([\d.]+)', body))}
UNLOCKS = collections.defaultdict(set)
for name, body in definitions('common/technologies/*.txt', 'technologies'):
    for key, inner in blocks(body):
        if key in ('enable_subunits', 'enable_equipments'):
            UNLOCKS[name] |= set(inner.split())


def country(tag):
    return read(glob.glob(R + 'history/countries/%s - *.txt' % tag)[0])


def unlocked(tag):
    techs = {t for m in re.finditer(r'set_technology\s*=\s*\{([^{}]*)\}', country(tag))
             for t in re.findall(r'(\w+)\s*=\s*1', m[1])}
    return set().union(*[UNLOCKS[t] for t in techs])


def army(tag, suffix=''):
    text = read(R + 'history/units/%s_1988%s.txt' % (tag, suffix))
    templates, divisions = {}, []
    for key, body in blocks(text):
        if key == 'division_template':
            parts = dict(blocks(body))
            cells = {kind: [(n, int(x), int(y)) for n, x, y in
                            re.findall(r'(\w+)\s*=\s*\{\s*x\s*=\s*(\d+)\s+y\s*=\s*(\d+)', parts.get(kind, ''))]
                     for kind in ('regiments', 'support')}
            templates[re.search(r'name\s*=\s*"([^"]*)"', body)[1]] = cells
        elif key == 'units':
            divisions = [re.search(r'division_template\s*=\s*"([^"]*)"', d)[1]
                         for k, d in blocks(body) if k == 'division']
    effect = dict(blocks(text))['instant_effect']
    return templates, divisions, effect


def battalions(templates, divisions):
    """Every battalion and company of the whole army."""
    return [name for d in divisions for cells in templates[d].values() for name, _, _ in cells]


def cases():
    for tag in TAGS:
        for suffix in ('', '_nsb'):
            yield tag, suffix


class Armies1988(unittest.TestCase):
    def each(self, check):
        for tag, suffix in cases():
            with self.subTest(tag=tag, file=suffix or 'base'):
                check(tag, *army(tag, suffix))

    def test_template_grid(self):
        def check(tag, templates, divisions, _):
            self.assertEqual(set(templates), set(divisions))
            for name, cells in templates.items():
                columns = collections.defaultdict(list)
                for unit, x, y in cells['regiments']:
                    self.assertIn(unit, UNITS)
                    columns[x].append((y, unit))
                self.assertEqual(sorted(columns), list(range(len(columns))), name)
                self.assertLessEqual(len(columns), 5, name)
                for column in columns.values():
                    self.assertEqual(sorted(y for y, _ in column), list(range(len(column))), name)
                    self.assertLessEqual(len(column), 5, name)
                    self.assertEqual(len({UNITS[u]['group'] for _, u in column}), 1, (name, column))
                    self.assertNotIn('support', {UNITS[u]['group'] for _, u in column}, name)
                companies = [u for u, _, _ in cells['support']]
                self.assertLessEqual(len(companies), 5, name)
                self.assertEqual(len(companies), len(set(companies)), name)
                self.assertFalse({'recon', 'mot_recon'} <= set(companies), name)
                for unit in companies:
                    self.assertEqual(UNITS[unit]['group'], 'support', (name, unit))
        self.each(check)

    def test_units_are_unlocked(self):
        def check(tag, templates, divisions, _):
            have = unlocked(tag)
            for unit in set(battalions(templates, divisions)):
                self.assertTrue(UNITS[unit]['active'] or unit in have, unit)
        self.each(check)

    def test_special_forces_limit(self):
        # SPECIAL_FORCES_CAP_BASE and _MIN of common/defines, no modifiers
        def check(tag, templates, divisions, _):
            units = battalions(templates, divisions)
            special = sum(UNITS[u]['special'] for u in units)
            regular = sum(UNITS[u]['group'] != 'support' and not UNITS[u]['special'] for u in units)
            limit = max(24, int(regular * 0.05))
            self.assertLessEqual(special, SPECIAL_FORCES_OVER_LIMIT.get(tag, limit))
        self.each(check)

    def test_stockpile_and_production(self):
        owners = collections.Counter()
        for path in glob.glob(R + 'history/states/*.txt'):
            text = read(path)
            owner, mil = value(text, 'owner'), value(text, 'arms_factory')
            if owner and mil:
                owners[owner] += int(mil)

        def check(tag, templates, divisions, effect):
            need = collections.Counter()
            for unit in battalions(templates, divisions):
                need.update(UNITS[unit]['need'])
            stock, model, lines = {}, {}, collections.Counter()
            for key, body in blocks(effect):
                kind = value(body, 'type')
                arch = 'mbt_equipment' if kind.startswith('mbt_') else ARCHETYPE[kind]
                if key == 'add_equipment_to_stockpile':
                    self.assertNotIn(arch, stock)
                    stock[arch] = int(value(body, 'amount'))
                    model[arch] = kind.replace('_chassis_', '_equipment_')
                else:
                    lines[arch] += int(value(body, 'requested_factories'))
            self.assertEqual(stock, {k: int(round(v * 0.1, -1)) or 10 for k, v in need.items()})
            self.assertEqual(sum(lines.values()), max(1, round(owners[tag] * 0.7)))
            self.assertLessEqual(set(lines), set(need))
            built = set(need)
            if tag in NO_VEHICLE_INDUSTRY:
                built &= {'infantry_equipment', 'artillery_equipment'}
            if tag in ('PRE', 'IRQ', 'PER'):
                built.discard('mbt_equipment')
            cost = {k: need[k] * COST.get(model[k], COST.get(k)) for k in built}
            # small arms and everything worth 3% of the army is produced, while factories last
            major = {k for k in cost if k == 'infantry_equipment' or cost[k] >= 0.03 * sum(cost.values())}
            self.assertEqual(len(set(lines) & major), min(len(major), sum(lines.values())), sorted(major - set(lines)))
            total = sum(lines.values())
            if total >= 2 * len(cost):
                self.assertEqual(set(lines), built)
            self.assertGreaterEqual(lines['infantry_equipment'], max(1, round(total * 0.1)))
            # nothing gets more factories than the dearest kind, unless factories are too few to matter
            dearest = max(cost, key=cost.get)
            if sum(lines.values()) > len(lines):
                self.assertEqual(lines[dearest], max(lines.values()), dict(lines))
        self.each(check)

    def test_designs_are_buildable(self):
        """Every module of a history variant exists and fits its slot, required slots are filled."""
        modules = {name: value(body, 'category') for name, body in
                   definitions('common/units/equipment/modules/*.txt', 'equipment_modules')}
        adds = {name: re.findall(r'\w+', dict(blocks(body)).get('allowed_module_categories', ''))
                for name, body in definitions('common/units/equipment/modules/*.txt', 'equipment_modules')}
        equipment = dict(definitions('common/units/equipment/*.txt', 'equipments'))
        for tag in TAGS:
            for key, block in blocks(country(tag)):
                for kind, body in blocks(block) if key == 'if' else ():
                    if kind != 'create_equipment_variant' or '_chassis_' not in (value(body, 'type') or ''):
                        continue
                    chassis = value(body, 'type')
                    if chassis.split('_')[0] not in ('mbt', 'ifv', 'mechanized'):
                        continue
                    with self.subTest(tag=tag, variant=re.search(r'name = "([^"]*)"', body)[1]):
                        slots = dict(blocks(dict(blocks(equipment[ARCHETYPE[chassis]]))['module_slots']))
                        chosen = dict(re.findall(r'(\w+)\s*=\s*(\w+)', dict(blocks(body))['modules']))
                        self.assertLessEqual(set(chosen), set(slots))
                        extra = collections.defaultdict(set)
                        for slot, module in chosen.items():
                            self.assertIn(module, modules)
                            # a gun opens its kind of ammunition in the ammunition slot
                            extra['ammunition_load_slot'] |= set(adds.get(module, []))
                        for slot, rules in slots.items():
                            allowed = set(re.findall(
                                r'\w+', dict(blocks(rules)).get('allowed_module_categories', ''))) | extra[slot]
                            if value(rules, 'required') == 'yes':
                                self.assertIn(slot, chosen)
                            if slot in chosen:
                                self.assertIn(modules[chosen[slot]], allowed, slot)

    def test_technologies_give_modules_and_designs(self):
        modules = {name for name, _ in definitions('common/units/equipment/modules/*.txt', 'equipment_modules')}
        technologies = dict(definitions('common/technologies/*.txt', 'technologies'))
        enabled = set()
        for body in technologies.values():
            for key, inner in blocks(body):
                if key == 'enable_equipment_modules':
                    enabled |= set(inner.split())
        self.assertLessEqual({m for m in modules if m.startswith('woc_')}, enabled)
        self.assertLessEqual({m for m in enabled if m.startswith('woc_')}, modules)
        for n, name in enumerate(('motorised_infantry', 'motorised_infantry1',
                                  'motorised_infantry2', 'motorised_infantry3'), 1):
            done = dict(blocks(technologies[name]))['on_research_complete']
            self.assertRegex(done, r'\bwoc_armor_design_%d\s*=\s*yes' % n)

    def test_designs_of_the_armies(self):
        """The No Step Back files name only designs that history/countries creates."""
        for tag in TAGS:
            made = set(re.findall(r'name = "([^"]+)"\s*\n\s*type = (\w+_chassis_\d)', country(tag)))
            text = read(R + 'history/units/%s_1988_nsb.txt' % tag)
            used = re.findall(r'(\w+_chassis_\d) = \{ owner = "\w+" version_name = "([^"]+)"', text)
            used += re.findall(r'type = (\w+_chassis_\d)(?: creator = "\w+")? (?:variant|version)_name = "([^"]+)"', text)
            with self.subTest(tag=tag):
                self.assertTrue(used)
                self.assertLessEqual({(n, c) for c, n in used}, made)
                self.assertNotRegex(text, r'(?:mbt|ifv|mechanized)_equipment_\d')

    def test_designs_have_models(self):
        """Every armored variant names a 3D model whose entity and mesh file are in the mod."""
        entities, meshes = {}, {}
        for path in glob.glob(R + 'gfx/entities/*'):
            text = read(path)
            for m in re.finditer(r'\b(entity|pdxmesh)\s*=\s*\{', text):
                depth = 0
                for k in range(m.end() - 1, len(text)):
                    depth += {'{': 1, '}': -1}.get(text[k], 0)
                    if not depth:
                        break
                body = text[m.end():k]
                name = re.search(r'\bname\s*=\s*"([^"]+)"', body)
                if m[1] == 'pdxmesh' and name:
                    meshes[name[1]] = re.search(r'\bfile\s*=\s*"([^"]+)"', body)[1]
                elif name:
                    found = re.search(r'\bpdxmesh\s*=\s*"?([\w.-]+)', body)
                    parent = re.search(r'\bclone\s*=\s*"([^"]+)"', body)
                    entities[name[1]] = (found and found[1], parent and parent[1])
        files = [R + 'common/scripted_effects/woc_armor_designs.txt'] + glob.glob(R + 'history/countries/*.txt')
        for path in files:
            text = read(path)
            variants = len(re.findall(r'type = (?:mbt|ifv|mechanized)_chassis_\d', text))
            models = re.findall(r'type = (?:mbt|ifv|mechanized)_chassis_\d\s*\n\s*model = "([^"]+)"', text)
            with self.subTest(file=os.path.basename(path)):
                self.assertEqual(len(models), variants)
                for model in models:
                    self.assertIn(model, entities)
                    mesh, parent = entities[model]
                    while not mesh and parent:
                        mesh, parent = entities[parent]
                    self.assertIn(mesh, meshes, model)
                    self.assertTrue(os.path.isfile(R + meshes[mesh]), meshes[mesh])

    def test_manpower(self):
        def check(tag, templates, divisions, _):
            total = sum(UNITS[u]['manpower'] for u in battalions(templates, divisions))
            m = re.search(r'add_manpower = (\d+)\s*\noob = "%s_1988"' % tag, country(tag))
            self.assertEqual(int(m[1]), total)
        self.each(check)


if __name__ == '__main__':
    unittest.main()
