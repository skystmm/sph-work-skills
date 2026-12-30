"""Check the public, stable video-drafts releases. No Git checkout or credentials."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

# Replaced by the packager. A source checkout has no assigned release version.
BUNDLE_VERSION = ''
REPO = 'skystmm/sph-work-skills'
PREFIX = 'video-drafts-v'
API = f'https://api.github.com/repos/{REPO}/releases?per_page=100'
SKILLS = ('video-draft-orchestrator', 'xiaohongshu-draft', 'douyin-draft', 'wechat-channels-draft')
REQUIRED = {'install-drafts.cmd', 'install-drafts.command', 'scripts/install_drafts.py',
            'scripts/draft_launcher.py', 'scripts/draft_update.py', 'README.md',
            *('skills/'+s+'/SKILL.md' for s in SKILLS)}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def version(value):
    require(isinstance(value, str) and re.fullmatch(r'\d+\.\d+\.\d+', value), '版本格式异常')
    return tuple(map(int, value.split('.')))


def fetch(url, limit, check=False):
    # Use system TLS roots, including on machines without a Python CA bundle.
    curl = Path(os.environ['SystemRoot'])/'System32/curl.exe' if os.name == 'nt' else Path('/usr/bin/curl')
    require(curl.is_file(), '缺少系统 curl，无法检查更新')
    args = [curl, '-q', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
            '--max-filesize', str(limit), '--connect-timeout', '7' if check else '15',
            '--max-time', '10' if check else '120']
    if not check:
        args += ['--retry', '2', '--retry-delay', '1']
    # Use a temporary file to keep partial responses out of retried downloads.
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)/'response'
        result = subprocess.run([*args, '-o', path, url], capture_output=True, timeout=12 if check else 375)
        require(not result.returncode, f'GitHub 请求失败（curl {result.returncode}），请检查网络或稍后重试')
        require(0 < path.stat().st_size <= limit, 'GitHub 响应大小异常')
        return path.read_bytes()


def latest():
    rows = json.loads(fetch(API, 8*1024*1024, check=True))
    require(isinstance(rows, list), '无法读取 GitHub Releases')
    releases = {}
    for row in rows:
        tag = row.get('tag_name', '')
        if row.get('draft') or row.get('prerelease') or not re.fullmatch(PREFIX+r'\d+\.\d+\.\d+', tag):
            continue
        releases[version(tag[len(PREFIX):])] = row
    require(releases, '没有找到三平台草稿的正式版本')
    return releases[max(releases)]


def report(info, previous, bundle=BUNDLE_VERSION):
    current = previous.get('version') or ('旧版或未登记' if previous else '未安装')
    remote = info['tag_name'][len(PREFIX):]
    print(f'本机版本 {current}    最新正式版 {remote}', flush=True)
    if previous.get('version'):
        print('有新版本可升级。' if version(remote) > version(current) else '无需升级。')
    if bundle:
        print('当前安装包', bundle)
    return remote


def asset(info, name, limit):
    tag = info['tag_name']
    url = f'https://github.com/{REPO}/releases/download/{tag}/{name}'
    matches = [a for a in info['assets'] if a['name'] == name and a['state'] == 'uploaded']
    require(len(matches) == 1 and matches[0]['browser_download_url'] == url, '发布附件缺失或来源不符')
    item = matches[0]
    require(0 < item['size'] <= limit, '发布附件大小异常')
    data = fetch(url, limit)
    require(len(data) == item['size'] and item.get('digest') == 'sha256:'+hashlib.sha256(data).hexdigest(),
            'GitHub 附件 SHA-256 校验失败')
    return data


def unpack(info, temp):
    tag = info['tag_name']
    remote = tag[len(PREFIX):]
    version(remote)
    require(tag == PREFIX+remote, '安装包标签异常')
    name = tag+'.zip'
    sums = asset(info, name+'.sha256', 1024)
    data = asset(info, name, 16*1024*1024)
    require(sums.strip() == (hashlib.sha256(data).hexdigest()+'  '+name).encode(), 'ZIP 与校验文件不一致')
    archive = temp/name
    archive.write_bytes(data)
    root = temp/tag
    with zipfile.ZipFile(archive) as z:
        require(len(z.infolist()) <= 300 and sum(f.file_size for f in z.infolist()) <= 32*1024*1024,
                '解压大小异常')
        files = {}
        for f in z.infolist():
            path = f.filename.removeprefix(tag+'/')
            parts = path.split('/')
            require(f.filename == tag+'/'+path and not any(p in ('', '.', '..') for p in parts)
                    and all(re.fullmatch(r'[\w.-]+', p) and not p.endswith('.') for p in parts)
                    and (path in REQUIRED or (len(parts) >= 3 and parts[0] == 'skills' and parts[1] in SKILLS))
                    and stat.S_ISREG(f.external_attr >> 16) and path.casefold() not in files,
                    '安装包包含异常路径或文件')
            files[path.casefold()] = f
        require(all(tag+'/'+p in z.namelist() for p in REQUIRED), '安装包缺少必要文件')
        for f in files.values():
            dst = temp/f.filename
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open('xb') as out:
                out.write(z.read(f))
    marker = f"BUNDLE_VERSION = '{remote}'"
    require(marker in (root/'scripts/draft_update.py').read_text(encoding='utf-8').splitlines(),
            '包内版本与 Release 不符')
    return root


def upgrade(info, home, dest, previous, flags):
    remote = info['tag_name'][len(PREFIX):]
    if previous.get('version') and version(previous['version']) >= version(remote):
        print('已保留当前版本。')
        return
    print('正在下载并核对', info['tag_name'], flush=True)
    with tempfile.TemporaryDirectory(prefix='sph-update-') as temp:
        try:
            root = unpack(info, Path(temp).resolve())
        except zipfile.BadZipFile as exc:
            raise RuntimeError('ZIP 文件损坏，未执行安装') from exc
        cmd = [sys.executable, '-I', '-B', '-X', 'utf8', root/'scripts/install_drafts.py',
               '--home', home, '--skills-dir', dest, '--no-update-check', *flags]
        subprocess.run(cmd, cwd=root, check=True)
        state = json.loads((home/'drafts.json').read_text(encoding='utf-8'))
        require(state['version'] == remote and Path(state['skills']) == dest, '安装结果与目标版本或目录不符')
    print('已升级至', remote, '，请重新加载 Skill。')


def installed(home, state, action):
    info = latest()
    report(info, state, bundle='')
    if action == 'upgrade':
        flags = ['--skip-chrome'] if state.get('skip_chrome') else []
        upgrade(info, home, Path(state['skills']), state, flags)
