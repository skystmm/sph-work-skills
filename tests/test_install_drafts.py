"""Real install in a temporary user directory. Downloads packages, never opens Chrome."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WIN = os.name == 'nt'
installer = ROOT / ('install-drafts.cmd' if WIN else 'install-drafts.command')


def main():
    with tempfile.TemporaryDirectory(prefix='草稿 Test ') as temp:
        base = Path(temp)
        home, skills = base/'runtime', base/'skills'
        entry = home / ('drafts.cmd' if WIN else 'drafts')
        cmd = [installer, '--skills-dir', skills, '--home', home, '--skip-chrome', '--local-tools']

        def install(*args, success=True):
            result = subprocess.run([*cmd, *args], stdin=subprocess.DEVNULL)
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
        local = docs[0]
        original = local.read_bytes()
        local.write_bytes(original + b'\nlocal edit\n')
        install(success=False)
        assert local.read_bytes().endswith(b'local edit\n')
        install('--backup')
        assert local.read_bytes() == original
        backup = next(base.glob('sph-drafts-backup-*'))
        assert (backup/local.relative_to(skills)).read_bytes().endswith(b'local edit\n')
        print('Install, check, rerun, launchers and local edit protection passed.')


if __name__ == '__main__':
    main()
