"""Offline regression checks. No browser, platform account or real video required."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

SKILLS = Path(__file__).resolve().parents[1] / 'skills'
ORCH = SKILLS / 'video-draft-orchestrator/scripts'
SUBS = ['xiaohongshu-draft', 'douyin-draft', 'wechat-channels-draft']
sys.path[:0] = [str(ORCH), str(SKILLS / SUBS[0] / 'scripts')]
import orchestrate
import draft_runtime as runtime


class DraftChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='草稿 & 测试 ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_command_bridge(self):
        for name in SUBS:
            script = SKILLS / name / 'scripts/draft_runtime.py'
            self.assertEqual(script.read_bytes(), Path(runtime.__file__).read_bytes())
        node = shutil.which('node')
        self.assertTrue(node)
        modules = self.root / 'node_modules'
        local = modules / '.bin/opencli.cmd'
        local.parent.mkdir(parents=True)
        local.write_text('exit /b 1')
        entry = modules / '@jackwener/opencli/dist/src/main.js'
        entry.parent.mkdir(parents=True)
        entry.write_text('process.stdout.write(JSON.stringify(process.argv.slice(2)))')
        self.assertEqual(runtime.npm_entry(local), entry)
        self.assertEqual(runtime.npm_entry(self.root / 'opencli.cmd'), entry)
        args = ['browser', '--session', 'test', 'eval', '大文件 %PATH% & ! " 🌟\n' + 'x'*560000]
        with patch.dict(os.environ, PATH=str(local.parent) + os.pathsep + os.environ['PATH']):
            result = (runtime.run_opencli(args, 20) if os.name == 'nt' else
                      runtime.run_node_cli(node, entry, args, 20))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), args)

    def test_lock_release(self):
        lock = self.root / 'active.lock'
        child = [sys.executable, '-B', '-c',
                 'import orchestrate,sys,pathlib\n'
                 'with orchestrate.project_lock(pathlib.Path(sys.argv[1])): pass', str(lock)]
        with orchestrate.project_lock(lock):
            res = subprocess.run(child, cwd=ORCH, capture_output=True)
            self.assertNotEqual(res.returncode, 0)
        subprocess.run(child, cwd=ORCH, check=True)

    def invoke(self, *args, code=0):
        res = subprocess.run([sys.executable, '-B', ORCH/'orchestrate.py', *args,
                              '--project', self.root, '--declaration', 'ai'],
                             stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8',
                             env=dict(os.environ, PYTHONIOENCODING='ascii'))
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        self.assertFalse((self.root / 'work').exists())
        return [json.loads(line) for line in res.stdout.splitlines()]

    def test_offline_plan(self):
        video = self.root / '示例 短片.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-f', 'lavfi', '-i',
                        'color=c=blue:s=320x480:d=1', '-c:v', 'mpeg4', video], check=True)
        for platform in ('小红书', '抖音', '视频号'):
            folder = self.root / (platform + '发布')
            folder.mkdir()
            (folder/'标题.txt').write_bytes('测试视频的标题\r\n'.encode('utf-8-sig'))
            body = '正文.txt' if platform == '小红书' else '文案.txt'
            (folder/body).write_bytes('这是示例 🌟\r\n\r\n#插画 #教程'.encode('utf-8-sig'))
            if platform == '抖音':
                Image.new('RGB', (400, 300)).save(folder/'横封面.png')
                cover = '竖封面.png'
            else:
                cover = '封面.jpg'
            Image.new('RGB', (300, 400)).save(folder/cover)
        refs = {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.root.rglob('*') if p.is_file()}
        config = self.root / '本期配置.json'
        def save():
            config.write_text(json.dumps({'sha256': refs}, ensure_ascii=False), encoding='utf-8-sig')
        save()
        events = self.invoke('plan', '--video', video.name)
        self.assertEqual(events[-1]['materials_checked'], ['xhs', 'douyin', 'channels'])
        self.assertTrue(events[-1]['offline'])
        for item in events[1:-1]:
            self.assertEqual(item['missing_hashes'], [])
            self.assertEqual(item['topics'], 2)
        refs[str(Path('抖音发布/竖封面.png'))] = '0' * 64
        save()
        self.assertEqual(self.invoke('plan', code=2)[-1]['errors'], ['douyin'])
        self.assertEqual(self.invoke('plan', '--only', 'xhs')[-1]['materials_checked'], ['xhs'])
        self.invoke('run', code=2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
