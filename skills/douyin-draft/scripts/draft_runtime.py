"""Bundled with each draft skill so single-platform installs stay independent."""
import json
import os
from pathlib import Path
import subprocess
import sys

CHUNK_SIZE = 420000 if sys.platform in ('darwin', 'win32') else 72000


def configure_output():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')


def mime_type(path):
    # Avoid relying on Windows registry associations for browser File objects.
    return {'.mp4': 'video/mp4', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
            '.png': 'image/png'}.get(path.suffix.lower())


def reference_hashes(manifest):
    refs = {}
    for key, value in manifest.get('sha256', {}).items():
        name = Path(key)
        if name in refs and refs[name] != value:
            raise ValueError('素材清单有冲突的校验值')
        refs[name] = value
    return refs


def windows_command(name):
    # Search absolute PATH entries only. Never run a shim from the media folder.
    for directory in os.get_exec_path():
        base = Path(directory.strip('"'))
        if base.is_absolute() and (base / name).is_file():
            return base / name
    raise FileNotFoundError(f'请检查 PATH，未找到 {name}')


def npm_entry(shim):
    # npm --prefix DIR installs in DIR/node_modules/.bin, -g in the prefix.
    folder = shim.parent
    modules = folder.parent if folder.name == '.bin' else folder / 'node_modules'
    entry = modules / '@jackwener/opencli/dist/src/main.js'
    if not entry.is_file():
        raise FileNotFoundError('未找到 OpenCLI 入口，请检查 npm 安装和 PATH 顺序')
    return entry


# Only the fixed loader and the package path go on the Windows command line.
# Pass eval scripts, text and large media chunks as data, without cmd.exe.
_LOADER = """
import {pathToFileURL} from 'node:url';
let input = '';
process.stdin.setEncoding('utf8');
for await (const piece of process.stdin) input += piece;
process.argv.push(...JSON.parse(input));
process.execArgv = [];
await import(pathToFileURL(process.argv[1]).href);
"""


def run_node_cli(node, entry, args, timeout):
    return subprocess.run([node, '--input-type=module', '-e', _LOADER, entry],
                          input=json.dumps(args).encode('ascii'),
                          capture_output=True, timeout=timeout)


def run_opencli(args, timeout):
    if os.name == 'nt':
        return run_node_cli(windows_command('node.exe'),
                            npm_entry(windows_command('opencli.cmd')), args, timeout)
    return subprocess.run(['opencli', *args], capture_output=True, timeout=timeout)
