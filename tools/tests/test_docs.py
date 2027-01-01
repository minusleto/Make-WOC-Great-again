"""Checks of docs/: local links resolve, every live document is on the map, archives say what replaced them."""
import glob
import os
import re
import unittest

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAPS = ('docs/README.md', 'docs/research/README.md')
# results that tasks of docs/project/prompts_next_1988.md have not produced yet
PLANNED = {
    'docs/research/error-log-1988.md',
    'docs/research/ai-land-forces-1988.md',
    'docs/research/start-forces-runtime-test-1988.md',
    'docs/research/tech-tree-runtime-test-1988.md',
    'docs/research/forces-1988-followup-audit.md',
    'docs/research/doctrines-concept-1988.md',
}
LINK = re.compile(r'\]\(\s*(<[^>]*>|[^()\s]+)\s*\)')
PATH = re.compile(r'\bdocs/[\w./-]+\.md\b')


def path(name):
    return os.path.join(R, name)


def read(name):
    with open(path(name), encoding='utf-8-sig') as f:
        return f.read()


def documents():
    return sorted(os.path.relpath(f, R).replace(os.sep, '/')
                  for f in glob.glob(path('docs/**/*.md'), recursive=True))


def live():
    return [d for d in documents() if not d.startswith('docs/archive/')]


def links(name):
    """Local files that the markdown links of a document point to."""
    for target in LINK.findall(read(name)):
        target = target.strip('<>').split('#')[0]
        if target and not re.match(r'[a-z]+:', target):
            yield os.path.normpath(os.path.join(os.path.dirname(name), target)).replace(os.sep, '/')


class Docs(unittest.TestCase):
    def test_links_resolve(self):
        broken = [(d, t) for d in live() + ['AGENTS.md'] for t in links(d) if not os.path.exists(path(t))]
        self.assertEqual(broken, [])

    def test_mentioned_paths_exist(self):
        # base-map.md is generated and lists files by pattern
        broken = [(d, t) for d in live() + ['AGENTS.md'] if d != 'docs/base-map.md'
                  for t in PATH.findall(read(d)) if t not in PLANNED and not os.path.exists(path(t))]
        self.assertEqual(broken, [])

    def test_every_live_document_is_on_the_map(self):
        listed = set(MAPS)
        for name in MAPS:
            listed.update(links(name))
        # the research catalogue names its files without links
        listed.update('docs/research/' + n for n in
                      re.findall(r'^\| `([\w.-]+\.md)` \|', read('docs/research/README.md'), re.M))
        self.assertEqual([d for d in live() if d not in listed], [])

    def test_archive_says_what_replaced_it(self):
        for name in documents():
            if name.startswith('docs/archive/'):
                with self.subTest(name):
                    self.assertIn('Заменён', '\n'.join(read(name).split('\n')[:6]))


if __name__ == '__main__':
    unittest.main()
