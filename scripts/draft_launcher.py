"""Start installed skills in their own environment. No shell profile changes."""
import json
import os
from pathlib import Path
import subprocess
import sys

HOME = Path(__file__).resolve().parent
cfg = json.loads((HOME / 'drafts.json').read_text(encoding='utf-8'))
os.environ['PATH'] = os.pathsep.join(cfg['path'] + [os.environ.get('PATH', '')])
os.environ['PYTHONUTF8'] = '1'
args = sys.argv[1:]
if args[:1] in (['check-update'], ['check-updates'], ['upgrade']):
    if len(args) != 1:
        sys.exit('Usage: drafts check-update | upgrade')
    sys.path.insert(0, str(HOME))
    import draft_update
    try:
        draft_update.installed(HOME, cfg, args[0])
    except (OSError, ValueError, RuntimeError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit(f'更新未完成，请检查网络或安装记录后重试。{exc}')
    sys.exit(0)
if args == ['--version']:
    print(cfg.get('version') or '源码版')
    sys.exit(0)
if args[:1] == ['doctor']:
    if len(args) != 1:
        sys.exit('Usage: drafts doctor')
    sys.exit(subprocess.call([cfg['node'], cfg['entry'], 'doctor']))
scripts = {
    'xhs': 'xiaohongshu-draft/scripts/draft.py',
    'douyin': 'douyin-draft/scripts/draft.py',
    'channels': 'wechat-channels-draft/scripts/draft.py',
}
script = scripts[args.pop(0)] if args and args[0] in scripts else 'video-draft-orchestrator/scripts/orchestrate.py'
sys.exit(subprocess.call([sys.executable, '-B', Path(cfg['skills']) / script, *args]))
