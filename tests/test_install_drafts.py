"""Real install in a temporary user directory. Downloads packages, never opens Chrome."""
from pathlib import Path
import os
import hashlib
import json
import subprocess
import tempfile
import sys
from unittest.mock import patch

ROOT = Path(os.environ.get('DRAFT_PACKAGE', Path(__file__).resolve().parents[1])).resolve()
WIN = os.name == 'nt'
installer = ROOT / ('install-drafts.cmd' if WIN else 'install-drafts.command')


def rollback_test(home, skills, local):
    sys.path.insert(0, str(ROOT/'scripts'))
    import install_drafts as installer_module
    old = {name: installer_module.fingerprint(skills/name) for name in installer_module.NAMES}
    new = {name: installer_module.fingerprint(ROOT/'skills'/name) for name in installer_module.NAMES}
    saved = local.read_bytes()
    with patch.object(installer_module, 'verify', side_effect=RuntimeError('simulated failure')):
        try:
            installer_module.install(home, skills, new, old, {}, sys.executable)
        except RuntimeError as error:
            assert str(error) == 'simulated failure'
        else:
            raise AssertionError('Expected verification failure')
    assert saved == local.read_bytes()
    assert all(installer_module.fingerprint(skills/name) == old[name] for name in old)


def upgrade_test(home, skills, entry, local):
    # Use this exact pre-release ZIP as a simulated remote response on both systems.
    sys.path.insert(0, str(ROOT/'scripts'))
    import draft_update as update
    tag = ROOT.name
    archive = Path.cwd()/'dist'/(tag+'.zip')
    blobs = [archive, archive.with_name(archive.name+'.sha256')]
    prefix = f'https://github.com/{update.REPO}/releases/download/{tag}/'
    fake = dict(tag_name=tag, assets=[dict(name=p.name, size=p.stat().st_size,
                state='uploaded', browser_download_url=prefix+p.name,
                digest='sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()) for p in blobs])
    state = home/'drafts.json'
    cfg = json.loads(state.read_text(encoding='utf8'))
    assert cfg['version'] == update.BUNDLE_VERSION == tag[len(update.PREFIX):]
    assert (home/('upgrade-drafts.cmd' if WIN else 'upgrade-drafts.command')).is_file()
    assert subprocess.check_output([entry, '--version'], text=True).strip() == cfg['version']
    original = local.read_bytes()
    local.write_bytes(original+b'older managed content')
    old = dict(cfg, version='0.0.1', files=json.loads(json.dumps(cfg['files'])))
    old['files'][local.parent.name]['SKILL.md'] = hashlib.sha256(local.read_bytes()).hexdigest()
    state.write_text(json.dumps(old), encoding='utf8')
    with patch.object(update, 'fetch', side_effect=[blobs[1].read_bytes(), archive.read_bytes()]):
        update.upgrade(fake, home, skills, old, ['--skip-chrome'])
    assert local.read_bytes() == original
    assert json.loads(state.read_text(encoding='utf8')) == cfg
    with patch.object(update, 'fetch', side_effect=AssertionError('duplicate download')):
        update.upgrade(fake, home, skills, cfg, [])
    print('Upgrade from old managed files and repeat without downloading passed.')


def main():
    # The native entry points also select UTF-8 when invoking the installer.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix='草稿 Test ') as temp:
        # Match the installer when TEMP contains an 8.3 alias or /var is a symlink.
        base = Path(temp).resolve()
        home, skills = base/'runtime', base/'skills'
        entry = home / ('drafts.cmd' if WIN else 'drafts')
        cmd = [installer, '--skills-dir', skills, '--home', home, '--skip-chrome', '--local-tools']

        def install(*args, success=True):
            extra = [] if '--check' in args else ['--no-update-check']
            result = subprocess.run([*cmd, *args, *extra], stdin=subprocess.DEVNULL)
            assert (result.returncode == 0) == success, f'Unexpected result {result.returncode} {args}'

        install('--check', success=False)
        assert not home.exists() and not skills.exists()
        install()
        docs = list(skills.glob('*/SKILL.md'))
        assert len(docs) == 4
        before = {p: p.stat().st_mtime_ns for p in docs}
        install('--check')
        install()
        assert all(p.stat().st_mtime_ns == stamp for p,stamp in before.items())
        for args in ([], ['xhs'], ['douyin'], ['channels']):
            subprocess.run([entry, *args, '--help'], cwd=base, check=True, stdout=subprocess.DEVNULL)
        if os.getenv('DRAFT_PACKAGE'):
            upgrade_test(home, skills, entry, docs[0])
        local = docs[0]
        original = local.read_bytes()
        local.write_bytes(original + b'\nlocal edit\n')
        install(success=False)
        assert local.read_bytes().endswith(b'local edit\n')
        rollback_test(home, skills, local)
        install('--backup')
        assert local.read_bytes() == original
        backups = [p/local.relative_to(skills) for p in base.glob('sph-drafts-backup-*')]
        assert any(p.is_file() and p.read_bytes().endswith(b'local edit\n') for p in backups)
        print('Install, check, rerun, launchers and local edit protection passed.')


if __name__ == '__main__':
    main()
