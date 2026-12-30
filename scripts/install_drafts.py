"""Install the four draft skills from this checkout. No browser or account access."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))  # entry points use Python isolated mode
import draft_update as updates
WIN = os.name == 'nt'
DEFAULT_HOME = (Path(os.environ['LOCALAPPDATA']) if WIN else Path.home()/'.local/share')/'sph-drafts'
NAMES = updates.SKILLS
UPGRADE = 'upgrade-drafts.cmd' if WIN else 'upgrade-drafts.command'
TARGETS = {'workbuddy': '.workbuddy', 'codex': '.agents', 'codebuddy': '.codebuddy'}
VERSION = '2.0.3'
LAUNCH = 'drafts.cmd' if WIN else 'drafts'
EXTENSION = 'https://chromewebstore.google.com/detail/opencli/ildkmabpimmkaediidaifkhjpohdnifk'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def output(*cmd):
    return subprocess.check_output(cmd, encoding='utf-8', errors='replace', timeout=60).strip()


def run(*cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def fingerprint(folder):
    files = {}
    for item in sorted(folder.rglob('*')):
        require(not item.is_symlink() and item.resolve() == item, f'检测到链接，请先检查 {item}')
        if item.is_file() and '__pycache__' not in item.parts and item.name != '.DS_Store':
            files[item.relative_to(folder).as_posix()] = hashlib.sha256(item.read_bytes()).hexdigest()
    return files


def inspect_skills(dest, previous, args):
    new, old = {}, {}
    for name in NAMES:
        src, dst = ROOT/'skills'/name, dest/name
        new[name] = fingerprint(src)
        script = 'orchestrate.py' if name == NAMES[0] else 'draft.py'
        require({'SKILL.md', 'scripts/'+script} <= new[name].keys(), f'安装包不完整 {name}')
        require(dst != src and not dst.is_symlink() and dst.resolve() == dst, f'不能写入源目录或链接 {dst}')
        if not dst.exists():
            old[name] = None
            continue
        require(dst.is_dir(), f'目标不是目录 {dst}')
        old[name] = fingerprint(dst)
        if old[name] != new[name]:
            managed = previous.get('skills') == str(dest) and previous.get('files', {}).get(name) == old[name]
            require(managed or args.backup, f'{dst} 有本地改动或由其他方式安装。核对后可用 --backup 保留旧目录再更新。')
    return new, old


def chrome():
    if WIN:
        return next((Path(os.environ[k])/'Google/Chrome/Application/chrome.exe'
                     for k in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA') if k in os.environ
                     and (Path(os.environ[k])/'Google/Chrome/Application/chrome.exe').is_file()), None)
    return next((p/'Google Chrome.app' for p in (Path('/Applications'), Path.home()/'Applications')
                 if (p/'Google Chrome.app/Contents/MacOS/Google Chrome').is_file()), None)


def check_browser(args):
    if args.skip_chrome:
        print('已跳过 Chrome 检查，网页操作仍需要 Chrome 和扩展。')
        return
    if not chrome():
        require(not args.check, '缺少 Google Chrome')
        if WIN:
            require(shutil.which('winget.exe'), '请安装 Windows 应用安装程序 (winget) 或 Google Chrome 后重试')
            run('winget.exe', 'install', '--id', 'Google.Chrome', '--exact', '--source', 'winget')
        else:
            require(shutil.which('brew'), '请先安装 Homebrew 或 Google Chrome，或用 --skip-chrome 仅安装本地工具')
            run('brew', 'install', '--cask', 'google-chrome')
    require(chrome(), '未在标准位置找到 Chrome，请检查安装路径')
    print('Chrome 已就绪')


def find_node():
    node = shutil.which('node.exe' if WIN else 'node')
    npm = shutil.which('npm.cmd' if WIN else 'npm')
    if node and npm:
        cli = Path(npm).parent/'node_modules/npm/bin/npm-cli.js' if WIN else Path(npm).resolve()
        if cli.is_file():
            return Path(node), cli
    return None


def compatible(pair):
    if not pair:
        return False
    node, npm = pair
    try:
        ver = output(node, '--version').lstrip('v')
        return tuple(map(int, ver.split('.'))) >= (20, 18, 1) and bool(output(node, npm, '--version'))
    except (ValueError, OSError, subprocess.SubprocessError):
        return False


def dependencies(home, args):
    env = home/'venv'
    py = env/('Scripts/python.exe' if WIN else 'bin/python')
    if not py.is_file():
        require(not args.check and not env.exists(), f'缺少或损坏的独立 Python 环境 {env}')
        run(sys.executable, '-I', '-m', 'venv', env)
    run(py, '-I', '-B', '-c', 'import sys; assert sys.version_info >= (3,10) and sys.prefix != sys.base_prefix')

    def package(module, spec):
        if output(py, '-I', '-B', '-c', f'import importlib.util; print(bool(importlib.util.find_spec("{module}")))') != 'True':
            require(not args.check, f'缺少 {spec}')
            run(py, '-I', '-m', 'pip', 'install', '--disable-pip-version-check', '--only-binary=:all:', spec)

    package('PIL', 'Pillow')
    print(output(py, '-V'), 'Pillow', output(py, '-I', '-B', '-c', 'import PIL; print(PIL.__version__)'))
    ffname = 'ffmpeg.exe' if WIN else 'ffmpeg'
    ff = home/'bin'/ffname
    system_ff = shutil.which(ffname)
    if system_ff:
        try:
            output(system_ff, '-version')
        except (OSError, subprocess.SubprocessError):
            system_ff = None
    if not args.local_tools and system_ff and not ff.exists():
        ff = Path(system_ff)
    if not ff.exists():
        package('imageio_ffmpeg', 'imageio-ffmpeg')
        require(not args.check, '缺少独立 FFmpeg')
        binary = output(py, '-I', '-B', '-X', 'utf8', '-c',
                        "import imageio_ffmpeg as f,os; os.environ.pop('IMAGEIO_FFMPEG_EXE',None); print(f.get_ffmpeg_exe())")
        ff.parent.mkdir(exist_ok=True)
        shutil.copy2(binary, ff)
    print(output(ff, '-version').splitlines()[0][:90])

    pair = None if args.local_tools else find_node()
    if not compatible(pair):
        probe = "from importlib.metadata import distributions; print(any(p.name == 'nodejs-wheel-binaries' for p in distributions()))"
        if output(py, '-I', '-B', '-c', probe) != 'True':
            require(not args.check, '缺少独立 Node.js')
            run(py, '-I', '-m', 'pip', 'install', '--disable-pip-version-check', '--only-binary=:all:',
                'nodejs-wheel-binaries>=22.14,<23')
        lookup = """from importlib.metadata import files
import json, os
entries = files('nodejs-wheel-binaries')
print(json.dumps([str(next(p.locate() for p in entries if p.name == name))
                  for name in ('node.exe' if os.name == 'nt' else 'node', 'npm-cli.js')]))"""
        pair = [Path(p) for p in json.loads(output(py, '-I', '-B', '-c', lookup))]
    require(compatible(pair), '需要 Node.js >= 20.18.1 和 npm')
    node, npm = pair
    print('Node.js', output(node, '-v'), 'npm', output(node, npm, '-v'))
    modules = home/'node_modules'
    entry = modules/'@jackwener/opencli/dist/src/main.js'
    shim = modules/'.bin'/('opencli.cmd' if WIN else 'opencli')
    paths = list(dict.fromkeys(map(str, (modules/'.bin', node.parent, ff.parent))))
    os.environ['PATH'] = os.pathsep.join(paths + [os.environ['PATH']])
    if not (entry.is_file() and shim.is_file() and output(node, entry, '--version') == VERSION):
        require(not args.check, f'缺少 OpenCLI {VERSION} 或版本不符')
        run(node, npm, 'install', '--prefix', home, '--ignore-scripts', '--no-audit', '--no-fund',
            '--save-exact', '@jackwener/opencli@'+VERSION, cwd=home)
    require(shim.is_file() and output(node, entry, '--version') == VERSION, 'OpenCLI 检查失败')
    print('OpenCLI', VERSION)
    return py, dict(path=paths, node=str(node), entry=str(entry))


def verify(py, dest):
    for name in NAMES:
        folder = dest/name/'scripts'
        cmd = folder/('orchestrate.py' if name == NAMES[0] else 'draft.py')
        output(py, '-B', '-X', 'utf8', cmd, '--help')
        if name != NAMES[0]:
            probe = "import draft_runtime as d; r=d.run_opencli(['--version'],30); r.check_returncode(); print(r.stdout.decode().strip())"
            ver = subprocess.check_output([py, '-B', '-c', probe], cwd=folder, text=True).strip()
            require(ver == VERSION, f'{name} 找不到正确版本的 OpenCLI')
        print('通过', name)


def upgrade_wrapper():
    if WIN:
        return ('@echo off\r\ncall "%~dp0drafts.cmd" upgrade\r\nset "RESULT=%errorlevel%"\r\n'
                'pause\r\nexit /b %RESULT%\r\n')
    return ('#!/bin/bash\nbase="$(cd "$(dirname "$0")" && pwd)" || exit 1\n'
            '"$base/drafts" upgrade\nrc=$?\nif [[ -t 0 ]]; then read -r -p "Press Return to close..." _; fi\nexit "$rc"\n')


def atomic_write(path, data, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    src = Path(tmp.name)
    try:
        src.chmod(mode)
        src.replace(path)
    finally:
        src.unlink(missing_ok=True)


def install(home, dest, new, old, cfg, py):
    dest.mkdir(parents=True, exist_ok=True)
    wrapper = ('@echo off\r\n"%~dp0venv\\Scripts\\python.exe" -I -B -X utf8 "%~dp0draft_launcher.py" %*\r\nexit /b %errorlevel%\r\n'
               if WIN else '#!/bin/bash\nset -eu\nbase="$(cd "$(dirname "$0")" && pwd)"\nexec "$base/venv/bin/python" -I -B -X utf8 "$base/draft_launcher.py" "$@"\n')
    files = {LAUNCH: wrapper.encode(), UPGRADE: upgrade_wrapper().encode(),
             'draft_update.py': (ROOT/'scripts/draft_update.py').read_bytes(),
             'draft_launcher.py': (ROOT/'scripts/draft_launcher.py').read_bytes(),
             'drafts.json': json.dumps(cfg, ensure_ascii=False, indent=2).encode()}
    staged, backups, originals = {}, {}, {}
    with tempfile.TemporaryDirectory(dir=dest, prefix='.sph-stage-') as temp:
        for name in NAMES:
            if old[name] == new[name]:
                continue
            folder = Path(temp)/name
            shutil.copytree(ROOT/'skills'/name, folder, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
            require(fingerprint(folder) == new[name], f'{name} 暂存校验失败')
            staged[name] = folder
        moved = []
        try:
            for name, folder in staged.items():
                target = dest/name
                if old[name] is not None:
                    require(fingerprint(target) == old[name], f'{name} 在安装期间被修改')
                    if not backups:
                        backup = Path(tempfile.mkdtemp(prefix='sph-drafts-backup-', dir=dest.parent))
                        print('已保留旧版本目录', backup)
                    target.rename(backup/name)
                    backups[name] = backup/name
                require(not target.exists(), f'{target} 已存在')
                folder.rename(target)
                moved.append(name)
            verify(py, dest)
            for filename, data in files.items():
                path = home/filename
                if path.is_file() and path.read_bytes() == data:
                    continue
                saved = (path.read_bytes(), path.stat().st_mode & 0o777) if path.exists() else None
                atomic_write(path, data, 0o755 if filename in (LAUNCH, UPGRADE) else 0o600)
                originals[path] = saved
            output(py, '-I', '-B', home/'draft_launcher.py', '--help')
            require(json.loads((home/'drafts.json').read_text(encoding='utf-8')) == cfg, '安装记录校验失败')
        except BaseException:
            for name in reversed(moved):
                (dest/name).rename(staged[name])
            for name, path in backups.items():
                path.rename(dest/name)
            for path, original in reversed(originals.items()):
                if original is None:
                    path.unlink(missing_ok=True)
                else:
                    atomic_write(path, *original)
            raise
    print('更新目录数', len(staged))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--target', choices=TARGETS)
    target.add_argument('--skills-dir', type=Path)
    parser.add_argument('--home', type=Path, default=DEFAULT_HOME)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check-update', '--check-updates', action='store_true', help='Compare with GitHub without installing')
    mode.add_argument('--upgrade', action='store_true', help='Upgrade the existing installation from GitHub')
    mode.add_argument('--no-update-check', action='store_true', help='Install the local package without checking GitHub')
    mode.add_argument('--check', action='store_true', help='Only verify the installation')
    parser.add_argument('--backup', action='store_true', help='Back up and replace conflicting skill directories')
    parser.add_argument('--skip-chrome', action='store_true', help='Skip Chrome for offline use')
    parser.add_argument('--local-tools', action='store_true', help='Use private Node.js and FFmpeg even if available globally')
    args = parser.parse_args()
    home = args.home.expanduser().resolve()
    state = home/'drafts.json'
    previous = json.loads(state.read_text(encoding='utf8')) if state.exists() else {}
    if args.check_update or args.upgrade:
        if args.upgrade:
            require(previous and not (args.target or args.skills_dir),
                    '升级沿用原安装位置，请指定已安装的 --home。首次安装请运行普通安装命令。')
        info = updates.latest()
        updates.report(info, previous)
        if args.upgrade:
            flags = ['--skip-chrome'] if args.skip_chrome or previous.get('skip_chrome') else []
            if args.backup:
                flags.append('--backup')
            if args.local_tools:
                flags.append('--local-tools')
            updates.upgrade(info, home, Path(previous['skills']), previous, flags)
        return
    if not (args.target or args.skills_dir):
        if args.check and previous:
            args.skills_dir = Path(previous['skills'])
        elif sys.stdin.isatty():
            default = '1'
            if previous:
                print('回车沿用原安装位置', previous['skills'])
                default = ''
            selection = input('1 WorkBuddy    2 Codex    3 CodeBuddy Code\n请选择安装位置 ['+default+'] ').strip() or default
            if not selection:
                args.skills_dir = Path(previous['skills'])
            else:
                require(selection in ('1','2','3'), '安装位置无效')
                args.target = list(TARGETS)[int(selection)-1]
        else:
            parser.error('Specify --target or --skills-dir')
    if args.target == 'codex':
        current = Path.home()/'.agents/skills'
        legacy = Path(os.environ.get('CODEX_HOME', Path.home()/'.codex'))/'skills'
        if any((legacy/name).exists() for name in NAMES) and not any((current/name).exists() for name in NAMES):
            args.skills_dir = legacy
    dest = (args.skills_dir or Path.home()/TARGETS[args.target]/'skills').expanduser().resolve()
    print('技能目录', dest, '\n运行环境', home, flush=True)
    require(sys.version_info >= (3,10), '需要 Python 3.10+')
    require(home != dest and not home.is_relative_to(dest) and not dest.is_relative_to(home), '请将技能和运行环境分开放置')
    for filename in (LAUNCH, UPGRADE, 'draft_update.py', 'draft_launcher.py', 'drafts.json', 'venv', 'node_modules', 'bin'):
        path = home/filename
        require(not path.is_symlink() and path.resolve() == path, f'运行环境包含链接 {path}')
    if not previous:
        require(not any((home/name).exists() for name in (LAUNCH, UPGRADE, 'draft_update.py', 'draft_launcher.py')),
                '已有同名启动文件，请选择独立的 --home 目录')
    same = previous.get('skills') == str(dest)
    if same:
        args.skip_chrome = args.skip_chrome or previous.get('skip_chrome', False)
    bundle = updates.BUNDLE_VERSION
    if not args.check and not args.no_update_check:
        try:
            info = updates.latest()
            remote = updates.report(info, previous)
        except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            print('暂时无法检查更新，继续使用本地安装包。', exc)
        else:
            if bundle and updates.version(remote) > updates.version(bundle):
                print('有新版本可用。')
                if sys.stdin.isatty() and input('下载并安装最新正式版？[Y/n] ').strip().lower() in ('', 'y', 'yes'):
                    flags = [key for key, enabled in (('--backup', args.backup), ('--skip-chrome', args.skip_chrome),
                                                      ('--local-tools', args.local_tools)) if enabled]
                    updates.upgrade(info, home, dest, previous if same else {}, flags)
                    return
    if previous.get('version') and bundle:
        require(updates.version(bundle) >= updates.version(previous['version']),
                '本地包比已安装的版本旧，已阻止降级。请用已安装的升级入口。')
    new, old = inspect_skills(dest, previous, args)
    if previous.get('local_tools'):
        args.local_tools = True
    if args.check:
        require(new == old and previous.get('skills') == str(dest), '安装目录或版本不匹配')
    else:
        home.mkdir(parents=True, exist_ok=True)
    check_browser(args)
    py, cfg = dependencies(home, args)
    cfg.update(skills=str(dest), files=new, local_tools=args.local_tools, skip_chrome=args.skip_chrome, version=bundle)
    if args.check:
        require((home/UPGRADE).is_file() and (home/'draft_update.py').read_bytes() == (ROOT/'scripts/draft_update.py').read_bytes(),
                '升级入口缺失或版本不匹配，请使用同版本安装包复查')
        require((home/'draft_launcher.py').read_bytes() == (ROOT/'scripts/draft_launcher.py').read_bytes(),
                '启动脚本版本不匹配，请重新安装')
        require(previous == cfg, '运行环境已变化，请重新运行安装程序')
        verify(py, dest)
    else:
        install(home, dest, new, old, cfg, py)
    require((home/LAUNCH).is_file(), '找不到启动入口')
    output(py, '-I', '-B', home/'draft_launcher.py', '--help')
    print('安装版本', bundle or '源码版', '一键升级入口', home/UPGRADE)
    print('检查完成。请重新加载 Skill。运行入口', home/LAUNCH)
    print('网页操作前请在 Chrome 中启用 OpenCLI 扩展，再用上面的入口运行 doctor。')
    print(EXTENSION)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f'安装检查未通过，请处理后重试。{exc}')
