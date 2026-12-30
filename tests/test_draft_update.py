"""Offline update tests. All network responses are fixtures."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import draft_update as u
import install_drafts as installer


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name).resolve()
        self.tag = 'video-drafts-v1.0.10'

    def fixture(self, extra=None, bad_checksum=False):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            for name in u.REQUIRED | ({extra} if extra else set()):
                entry = zipfile.ZipInfo(self.tag+'/'+name)
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, "BUNDLE_VERSION = '1.0.10'\n")
        data = buf.getvalue()
        name = self.tag+'.zip'
        digest = '0'*64 if bad_checksum else hashlib.sha256(data).hexdigest()
        sums = f'{digest}  {name}\n'.encode()
        url = f'https://github.com/{u.REPO}/releases/download/{self.tag}/'
        info = dict(tag_name=self.tag, assets=[
            dict(name=n, size=len(d), digest='sha256:'+hashlib.sha256(d).hexdigest(),
                 browser_download_url=url+n, state='uploaded')
            for n,d in ((name,data), (name+'.sha256',sums))])
        return info, [sums, data]

    def test_only_stable_drafts(self):
        rows = [dict(tag_name='other-v5.0.1'), dict(tag_name='video-drafts-v1.0.9'),
                dict(tag_name='video-drafts-v3.0.0', draft=True), dict(tag_name=self.tag),
                dict(tag_name='video-drafts-v2.0.0', prerelease=True)]
        with patch.object(u, 'fetch', return_value=json.dumps(rows)):
            self.assertEqual(u.latest()['tag_name'], self.tag)

    def test_no_download_when_current_or_newer(self):
        with patch.object(u, 'fetch', side_effect=AssertionError('unexpected download')):
            for current in ('1.0.10', '1.0.11'):
                u.upgrade(dict(tag_name=self.tag), self.temp, self.temp/'skills', dict(version=current), [])

    def test_validated_extract(self):
        info, blobs = self.fixture()
        with patch.object(u, 'fetch', side_effect=blobs):
            root = u.unpack(info, self.temp)
            self.assertTrue((root/'scripts/install_drafts.py').is_file())

    def test_no_execution_on_failure(self):
        for kind in ('checksum', 'digest', 'source', 'path'):
            info, blobs = self.fixture('../escape' if kind == 'path' else None, kind == 'checksum')
            if kind == 'digest':
                info['assets'][0]['digest'] = ''
            if kind == 'source':
                info['assets'][0]['browser_download_url'] = 'https://example.invalid/other.zip'
            with self.subTest(kind=kind), patch.object(u, 'fetch', side_effect=blobs), \
                    patch.object(u.subprocess, 'run') as run, self.assertRaises(RuntimeError):
                u.upgrade(info, self.temp, self.temp/'skills', {}, [])
            run.assert_not_called()

    def test_interactive_check_and_offline_fallback(self):
        argv = ['installer', '--skills-dir', str(self.temp/'skills'), '--home', str(self.temp/'env')]
        with patch.object(sys, 'argv', argv), patch.object(u, 'BUNDLE_VERSION', '1.0.9'), \
                patch.object(sys.stdin, 'isatty', return_value=True), patch('builtins.input', return_value='y'), \
                patch.object(u, 'latest', return_value=dict(tag_name=self.tag)), patch.object(u, 'upgrade') as upgrade:
            installer.main()
            upgrade.assert_called_once()
        with patch.object(sys, 'argv', argv), patch.object(u, 'latest', side_effect=OSError('offline')), \
                patch.object(installer, 'inspect_skills', side_effect=RuntimeError('local install reached')), \
                self.assertRaisesRegex(RuntimeError, 'local install reached'):
            installer.main()

    def test_local_package_downgrade_blocked(self):
        (self.temp/'drafts.json').write_text(json.dumps(dict(version='1.0.11', skills=str(self.temp/'skills'))))
        with patch.object(sys, 'argv', ['installer', '--home', str(self.temp), '--no-update-check',
                                        '--skills-dir', str(self.temp.parent/'skills')]), \
                patch.object(u, 'BUNDLE_VERSION', '1.0.10'), self.assertRaisesRegex(RuntimeError, '降级'):
            installer.main()


if __name__ == '__main__':
    unittest.main(verbosity=2)
