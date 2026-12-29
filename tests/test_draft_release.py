"""Local tests of the archive and the publication guardrails. No network access."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'packaging/video-drafts'))
import release as r


class DraftRelease(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name)
        self.ref = r.git('write-tree')
        self.tag, self.checksum = r.build(self.ref, self.dest)
        self.files = r.verify(self.tag, self.checksum, self.dest)
        self.readme = Path('README.md').read_text(encoding='utf-8')

    def test_scope_and_repeatability(self):
        self.assertEqual((self.tag, self.checksum), r.build(self.ref, self.dest))
        with zipfile.ZipFile(self.files[0]) as z:
            names = [n.removeprefix(self.tag+'/') for n in z.namelist()]
            self.assertEqual(set(n for n in names if not n.startswith('skills/')), {*r.ENTRY, 'README.md'})
            self.assertEqual({n.split('/')[1] for n in names if n.endswith('/SKILL.md')}, set(r.SKILLS))
            self.assertNotIn(b'@VERSION@', z.read(self.tag+'/README.md'))
        with self.files[0].open('ab') as f:
            f.write(b'changed')
        with self.assertRaises(RuntimeError):
            r.verify(self.tag, self.checksum, self.dest)

    def test_semantic_version_and_deduplication(self):
        tags = 'video-drafts-v1.0.9\nvideo-drafts-v1.0.10\nother-v7.0.0'
        with patch.object(r, 'git', side_effect=[tags, 'changed', tags, '']):
            self.assertEqual(r.version('HEAD'), 'video-drafts-v1.0.11')
            self.assertEqual(r.version('HEAD'), 'video-drafts-v1.0.10')

    def test_readme_section(self):
        change = lambda s: r.update_links(s, 'owner/repo', self.tag, 70000)
        updated = change(self.readme)
        self.assertEqual(updated, change(updated))
        self.assertEqual(updated.split(r.BEGIN)[0], self.readme.split(r.BEGIN)[0])
        self.assertEqual(updated.split(r.END)[1], self.readme.split(r.END)[1])
        self.assertIn(self.tag+'.zip.sha256', updated)
        with self.assertRaises(RuntimeError):
            change(self.readme+r.BEGIN)

    def test_published_release_is_not_replaced(self):
        assets = [dict(name=f.name, state='uploaded', digest='sha256:'+r.digest(f)) for f in self.files]
        info = dict(isDraft=False, url='existing release', assets=assets)
        real_git = r.git

        def local_git(cmd, *args):
            if cmd in ('fetch', 'diff'):
                return ''
            if cmd == 'rev-parse':
                return real_git(cmd, ':README.md')
            raise AssertionError(cmd)

        with (patch.dict(os.environ, GITHUB_REF='refs/heads/main'),
              patch.object(r, 'DIST', self.dest), patch.object(r, 'git', local_git),
              patch.object(r, 'version', return_value=self.tag), patch.object(r, 'gh') as gh):
            gh.side_effect = ['123', json.dumps(info), 'README repaired']
            r.publish('owner/repo', self.ref, self.tag, self.checksum)
            self.assertEqual(gh.call_args_list[-1].args[:3], ('api', '--method', 'PUT'))
            assets[0]['digest'] = 'wrong'
            gh.side_effect = ['123', json.dumps(info)]
            with self.assertRaisesRegex(RuntimeError, 'assets differ'):
                r.publish('owner/repo', self.ref, self.tag, self.checksum)


if __name__ == '__main__':
    unittest.main(verbosity=2)
