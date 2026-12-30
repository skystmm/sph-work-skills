"""Package the draft tools from Git. Only the final Actions job may publish."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import zipfile

SKILLS = ('video-draft-orchestrator', 'xiaohongshu-draft', 'douyin-draft', 'wechat-channels-draft')
ENTRY = ('install-drafts.cmd', 'install-drafts.command', 'scripts/install_drafts.py', 'scripts/draft_launcher.py', 'scripts/draft_update.py')
GUIDE = 'packaging/video-drafts/README.md'
INPUTS = (*ENTRY, GUIDE, *('skills/' + name for name in SKILLS))
PREFIX = 'video-drafts-v'
BEGIN = '<!-- video-drafts:download -->'
END = '<!-- /video-drafts:download -->'
DIST = Path('dist')


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def call(*args, data=None):
    return subprocess.check_output(args, input=data)


def git(*args):
    return call('git', *args).decode().strip()


def version(ref):
    tags = git('tag', '--list', PREFIX + '*').splitlines()
    versions = [tuple(map(int, t[len(PREFIX):].split('.'))) for t in tags
                if re.fullmatch(PREFIX + r'\d+\.\d+\.\d+', t)]
    if not versions:
        return PREFIX + '1.0.0'
    major, minor, patch = max(versions)
    tag = f'{PREFIX}{major}.{minor}.{patch}'
    if git('diff', '--name-only', tag, ref, '--', *INPUTS):
        return f'{PREFIX}{major}.{minor}.{patch+1}'
    return tag


def members(ref, tag):
    # A strict allowlist prevents accidental publication of project files and credentials.
    result = {}
    for entry in call('git', 'ls-tree', '-rz', ref, '--', *INPUTS).split(b'\0'):
        if not entry:
            continue
        meta, raw_path = entry.split(b'\t', 1)
        mode, kind, oid = meta.decode().split()
        name = raw_path.decode()
        require(kind == 'blob' and mode in ('100644', '100755'), 'Unexpected link or submodule: '+name)
        if name not in (*ENTRY, GUIDE):
            parts = PurePosixPath(name).parts
            require(parts[0] == 'skills' and parts[1] in SKILLS and
                    re.fullmatch(r'SKILL\.md|agents/openai\.yaml|scripts/[\w-]+\.(py|js)|references/[\w-]+\.md',
                                 '/'.join(parts[2:])), 'Review new package file: '+name)
        data = call('git', 'cat-file', 'blob', oid)
        if name == 'scripts/draft_update.py':
            marker = b"BUNDLE_VERSION = ''"
            require(data.count(marker) == 1, 'Missing installer version marker')
            data = data.replace(marker, f"BUNDLE_VERSION = '{tag[len(PREFIX):]}'".encode())
        if name == GUIDE:
            name = 'README.md'
            require(data.count(b'@VERSION@') == 1, 'Expected a single guide version marker')
            data = data.replace(b'@VERSION@', tag.removeprefix('video-drafts-').encode())
        if name.endswith('.cmd'):
            data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        if name.endswith('.command'):
            data = data.replace(b'\r\n', b'\n')
        require(data and not re.search(rb'/Users/|/private/tmp/|xsec_token=|github_pat_|ghp_[\w]{25,}|-----BEGIN .*PRIVATE KEY', data),
                'Review empty or sensitive file: '+name)
        result[name] = data
    expected = {*ENTRY, 'README.md'}
    for skill in SKILLS:
        folder = 'skills/'+skill+'/'
        expected.update((folder+'SKILL.md', folder+'agents/openai.yaml'))
        if skill == SKILLS[0]:
            expected.add(folder+'scripts/orchestrate.py')
        else:
            expected.update(folder+'scripts/'+s for s in ('draft.py','draft_runtime.py'))
            if skill == 'douyin-draft':
                expected.add(folder+'scripts/page.js')
            else:
                expected.update(folder+'scripts/'+s for s in ('editor.js','transfer.py'))
    require(expected <= result.keys(), f'Missing files: {sorted(expected-result.keys())}')
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(ref, dest):
    tag = version(ref)
    content = members(ref, tag)
    dest.mkdir(parents=True, exist_ok=True)
    package = dest/(tag+'.zip')
    with zipfile.ZipFile(package, 'w') as archive:
        for name, data in sorted(content.items()):
            entry = zipfile.ZipInfo(tag+'/'+name)  # stable timestamps, no machine metadata
            entry.create_system = 3
            perms = 0o755 if name == 'install-drafts.command' else 0o644
            entry.external_attr = (stat.S_IFREG | perms) << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    checksum = digest(package)
    (dest/(package.name+'.sha256')).write_bytes(f'{checksum}  {package.name}\n'.encode())
    return tag, checksum


def verify(tag, checksum, dest):
    require(re.fullmatch(PREFIX + r'\d+\.\d+\.\d+', tag), 'Invalid tag')
    package = dest/(tag+'.zip')
    sums = dest/(package.name+'.sha256')
    require(digest(package) == checksum and sums.read_bytes() == f'{checksum}  {package.name}\n'.encode(),
            'Unexpected package or checksum')
    with zipfile.ZipFile(package) as z:
        require(z.testzip() is None, 'Corrupt archive')
        cmd = z.getinfo(tag+'/install-drafts.command')
        require((cmd.external_attr >> 16) & 0o111, 'Missing macOS execute bit')
        require(b'\r\n' in z.read(tag+'/install-drafts.cmd'), 'Windows line endings missing')
    return package, sums


def update_links(text, repo, tag, size):
    require(text.count(BEGIN) == text.count(END) == 1 and text.index(BEGIN) < text.index(END),
            'Missing or ambiguous README release markers')
    base = f'https://github.com/{repo}/releases'
    url = f'{base}/download/{tag}/{tag}.zip'
    label = tag.removeprefix('video-drafts-')
    links = (f'**[直接下载 Windows 和 macOS 独立安装包 {label}（约 {round(size/1024)} KB）]({url})**'
             f' · [SHA-256 校验文件]({url}.sha256) · [版本说明]({base}/tag/{tag})')
    return text.split(BEGIN)[0]+BEGIN+'\n'+links+'\n'+END+text.split(END)[1]


def gh(*args, data=None):
    return call('gh', *args, data=data).decode().strip()


def publish(repo, ref, tag, checksum):
    require(os.environ['GITHUB_REF'] == 'refs/heads/main', 'Only main can publish')
    files = verify(tag, checksum, DIST)
    require(version(ref) == tag, 'Version changed since build')
    api = f'repos/{repo}'

    def readme():
        # Read the latest README and use its blob SHA as an optimistic write lock.
        git('fetch', '--no-tags', 'origin', 'main')
        require(not git('diff', '--name-only', ref, 'FETCH_HEAD', '--', *INPUTS),
                'Newer package inputs on main. Skip stale publication.')
        blob = git('rev-parse', 'FETCH_HEAD:README.md')
        text = call('git', 'cat-file', 'blob', blob).decode()
        return blob, text, update_links(text, repo, tag, files[0].stat().st_size)

    readme()  # Validate the markers and inputs before creating a release.
    matches = gh('api', '--paginate', api+'/releases?per_page=100',
                 '--jq', f'.[] | select(.tag_name == "{tag}") | .id').splitlines()
    require(len(matches) <= 1, 'Ambiguous release')
    if not matches:
        notes = (f'下载附件 **{tag}.zip** 并完整解压。Windows 双击 install-drafts.cmd，macOS 双击 install-drafts.command。'
                 '无需下载 Source code。首次安装需要网络，扩展授权与账号登录由本人完成。\n\n'
                 '内含四个视频草稿 Skill、安装与启动脚本和中文说明。附同名 SHA-256 校验文件。\n\n'
                 f'[安装与使用](https://github.com/{repo}#一键安装) · '
                 f'[双系统检查](https://github.com/{repo}/actions/runs/{os.environ["GITHUB_RUN_ID"]})')
        gh('release', 'create', tag, '--draft', '--target', ref, '--repo', repo,
           '--title', '三平台视频草稿 Skill 独立安装包 '+tag.removeprefix('video-drafts-')+' · Windows / macOS',
           '--notes', notes)

    def view():
        return json.loads(gh('release', 'view', tag, '--repo', repo, '--json', 'isDraft,targetCommitish,assets,url'))

    release = view()
    if release['isDraft']:
        require(release['targetCommitish'] == ref, 'A draft for a different commit needs review')
        existing = {a['name'] for a in release['assets']}
        missing = [str(f) for f in files if f.name not in existing]
        if missing:
            gh('release', 'upload', tag, *missing, '--repo', repo)
        release = view()

    def verify_assets(info):
        assets = {a['name']: a.get('digest') for a in info['assets'] if a['state']=='uploaded'}
        require(len(info['assets']) == 2 and assets == {p.name:'sha256:'+digest(p) for p in files},
                'Release assets differ. Do not overwrite an existing release.')

    verify_assets(release)
    if release['isDraft']:
        gh('release', 'edit', tag, '--repo', repo, '--draft=false', '--latest')
        release = view()
    require(not release['isDraft'], 'Release still unpublished')
    verify_assets(release)
    print(release['url'])
    blob, previous, updated = readme()
    if previous != updated:
        payload = dict(message='Update video draft download links for '+tag, branch='main', sha=blob,
                       content=base64.b64encode(updated.encode()).decode())
        print(gh('api', '--method', 'PUT', api+'/contents/README.md', '--input', '-', '--jq', '.commit.html_url',
                 data=json.dumps(payload).encode()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['build', 'verify', 'publish'])
    args = parser.parse_args()
    if args.action == 'build':
        tag, checksum = build('HEAD', DIST)
        verify(tag, checksum, DIST)
        print(tag, checksum)
        if os.getenv('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
                print('tag='+tag, 'checksum='+checksum, sep='\n', file=out)
    elif args.action == 'verify':
        verify(os.environ['TAG'], os.environ['CHECKSUM'], DIST)
    else:
        publish(os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_SHA'], os.environ['TAG'], os.environ['CHECKSUM'])
