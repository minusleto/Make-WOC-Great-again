"""Checks of docs/: links, research catalogues, coverage, and archive headers."""
import glob
import os
import re
import unittest

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Research results expected from tasks that have not produced their documents yet.
PLANNED = {
    'docs/research/military/error-log-1988.md',
    'docs/research/military/ai-land-forces-1988.md',
    'docs/research/military/start-forces-runtime-test-1988.md',
    'docs/research/military/tech-tree-runtime-test-1988.md',
    'docs/research/military/forces-1988-followup-audit.md',
    'docs/research/military/doctrines-concept-1988.md',
}
LINK = re.compile(r'\]\(\s*(<[^>]*>|[^()\s]+)\s*\)')
PATH = re.compile(r'\bdocs/[\w./-]+\.md\b')
CATALOG_ROW = re.compile(r'^\| `([\w.-]+\.md)` \|', re.M)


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


def research_catalogues():
    return [d for d in live()
            if d.startswith('docs/research/') and os.path.basename(d) == 'README.md']


def catalogues():
    # Every research area owns its README; future areas are discovered automatically.
    return ['docs/README.md'] + research_catalogues()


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
        # base-map.md is generated and lists files by pattern; PLANNED lists future task outputs.
        broken = [(d, t) for d in live() + ['AGENTS.md'] if d != 'docs/base-map.md'
                  for t in PATH.findall(read(d)) if t not in PLANNED and not os.path.exists(path(t))]
        self.assertEqual(broken, [])

    def test_every_live_document_is_on_the_map(self):
        listed = set(catalogues())
        for name in catalogues():
            listed.update(links(name))
            if name.startswith('docs/research/'):
                listed.update(os.path.normpath(os.path.join(os.path.dirname(name), filename)).replace(os.sep, '/')
                              for filename in CATALOG_ROW.findall(read(name)))
        self.assertEqual([d for d in live() if d not in listed], [])

    def test_research_docs_are_grouped_by_topic(self):
        root_docs = [d for d in live()
                     if d.startswith('docs/research/') and '/' not in d[len('docs/research/'):]]
        self.assertEqual(root_docs, ['docs/research/README.md'])
        area_dirs = {os.path.dirname(d) for d in live()
                     if d.startswith('docs/research/') and d != 'docs/research/README.md'}
        missing_catalogues = sorted(d for d in area_dirs if d + '/README.md' not in live())
        self.assertEqual(missing_catalogues, [])

    def test_archive_says_what_replaced_it(self):
        for name in documents():
            if name.startswith('docs/archive/'):
                with self.subTest(name):
                    self.assertIn('Заменён', '\n'.join(read(name).split('\n')[:6]))


if __name__ == '__main__':
    unittest.main()
