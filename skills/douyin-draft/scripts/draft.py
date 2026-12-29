#!/usr/bin/env python3
"""Prepare and verify one Douyin creator web draft. No publish operation."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

from PIL import Image
from draft_runtime import configure_output, reference_hashes, CHUNK_SIZE, mime_type, run_opencli

URL = 'https://creator.douyin.com/creator-micro/content/upload'
PAGE = Path(__file__).with_name('page.js').read_text(encoding='utf-8')
STEPS = ['plan','open','prepare','status','horizontal','apply','save','reopen','repair','verify','finish']


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def emit(**data):
    print(json.dumps(data, ensure_ascii=False), flush=True)


def digest(path):
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            sha.update(block)
    return sha.hexdigest()


def options(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=STEPS, default='plan', nargs='?')
    parser.add_argument('--project', type=Path, default=Path.cwd())
    for key in ['video','portrait','landscape','title','body']:
        parser.add_argument('--'+key, help='File relative to project')
    parser.add_argument('--declaration', choices=['ai','unchanged'])
    parser.add_argument('--execute', action='store_true', help='Allow this requested live step')
    return parser.parse_args(argv)


def plan(a):
    root = a.project.resolve(strict=True)
    config = root/'本期配置.json'
    cfg = json.loads(config.read_text(encoding='utf-8-sig')) if config.exists() else {}
    dy = cfg.get('douyin', {})
    defaults = {'video':'*.mp4', 'title':'抖音发布/标题.txt', 'body':'抖音发布/文案.txt',
                'portrait':'抖音发布/*竖封面*', 'landscape':'抖音发布/*横封面*'}
    paths, hashes, sizes, unchecked = {}, {}, {}, []
    for key, pattern in defaults.items():
        name = getattr(a,key) or dy.get(key)
        if not name:
            found = [p for p in root.glob(pattern) if p.is_file()]
            require(len(found)==1, f'{key} 候选 {len(found)} 个，请指定 --{key}，不按时间猜测')
            name = found[0]
        path = (root/name).resolve(strict=True)
        require(path.is_relative_to(root) and path.is_file() and path.stat().st_size, key+' 文件不在工程内或为空')
        rel = path.relative_to(root).as_posix()
        paths[key], hashes[key] = path, digest(path)
        expected = reference_hashes(cfg).get(Path(rel))
        if expected:
            require(hashes[key]==expected, key+' 与配置校验值不符')
        else:
            unchecked.append(key)
        if key in ('portrait','landscape'):
            with Image.open(path) as img:
                require(img.format in ('JPEG','PNG') and img.format=={'image/png':'PNG','image/jpeg':'JPEG'}.get(mime_type(path)), '封面请用扩展名一致的 PNG/JPEG')
                require(img.getexif().get(274,1)==1, '请先确认并处理封面 EXIF 旋转')
                sizes[key] = img.size
                require(abs(img.width/img.height - (0.75 if key=='portrait' else 4/3))<0.005, key+' 比例不符')
                img.load()
    require(paths['video'].suffix.lower()=='.mp4','此脚本处理 MP4')
    proc = subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(paths['video']),
                           '-frames:v','1','-an','-f','null','-'],capture_output=True,timeout=40)
    meta = proc.stderr.decode(errors='replace')
    dur = re.search(r'Duration: (\d+):(\d+):([\d.]+)',meta)
    size = re.search(r'Video: .*?[\s,](\d{2,5})x(\d{2,5})\b',meta)
    require(proc.returncode==0 and dur and size, '无法验证 MP4 时长、分辨率和首帧')
    seconds = int(dur[1])*3600+int(dur[2])*60+float(dur[3])
    sizes['video'] = list(map(int,size.groups()))
    copy = {k:paths[k].read_text(encoding='utf-8-sig').strip() for k in ['title','body']}
    require(copy['title'] and '\n' not in copy['title'] and copy['body'],'请提供非空单行标题和纯文本文案')
    for k,limit in [('title',30),('body',1000)]:
        require(len(copy[k].encode('utf-16-le'))//2<=limit, f'{k} 超出本次验证过的 {limit} 字符范围，请核对网页限制，不自动截断')
    emit(files={k:str(p.relative_to(root)) for k,p in paths.items()}, seconds=seconds, sizes=sizes,
         missing_reference_hashes=unchecked, title_length=len(copy['title']),body_length=len(copy['body']),
         topics=len(re.findall(r'(?:^|\s)#\S+',copy['body'])), declaration=a.declaration)
    return root,paths,hashes,sizes,seconds,copy


def cli(*args):
    try:
        r = run_opencli(args, timeout=55)
        msg = json.loads(r.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        raise ValueError('OpenCLI 超时或响应不完整，请先核对现场，勿重复上传') from None
    require(not r.returncode and msg.get('ok'), 'OpenCLI 未成功，检查会话和权限，勿盲重试')
    return msg['data']


def matches(s,ai):
    return (all(s.get(k) for k in ('title','body','dual','ready')) and (not ai or s.get('ai'))
            and not any(s.get(k) for k in ('failed','busy','portrait','landscape')))


def live(a, root,paths,hashes,sizes,seconds,copy):
    require(a.execute or a.action=='status','联网操作需要 --execute。未执行')
    require(a.declaration, '请按实际情况指定 --declaration ai 或 unchanged')
    ai = a.declaration=='ai'
    folder = root/'work'/'douyin-draft'
    require(folder.resolve()==folder, '状态目录包含软链接')
    state = folder/(hashes['video']+'.json')
    require(not state.is_symlink(),'状态文件异常')
    if a.action=='open':
        require(not state.exists(), '已有这份视频的操作记录，请先 status，不重复上传')
        info=cli('douyin','whoami','-f','json')
        require(isinstance(info,dict) and info.get('logged_in') is True,'请先确认登录状态')
        record={'id':secrets.token_hex(8),'hashes':hashes,'ai':ai,'phase':'opening'}
    else:
        require(state.exists(),'找不到本次操作记录，请核对工程和定稿')
        record=json.loads(state.read_text(encoding='utf-8'))
        require(record['hashes']==hashes and record['ai']==ai,'素材或声明变了，停止修改')
    session='dy-draft-'+record['id']
    emit(session=session,phase=record['phase'])
    browser=('browser','--session',session)
    def mark(phase, new=False):
        record['phase']=phase
        if new:
            folder.mkdir(mode=0o700,parents=True,exist_ok=True)
            with state.open('x', encoding='utf-8') as out:
                json.dump(record,out)
        else:
            tmp=state.with_suffix('.'+secrets.token_hex(5))
            with tmp.open('x', encoding='utf-8') as out:
                json.dump(record,out)
            tmp.replace(state)
        emit(phase=phase)

    def page(op,**kw):
        payload={'id':record['id'],**kw}
        if op not in ('part','attach'):
            payload.update(copy,ai=ai)
        result=cli(*browser,'eval',f'({PAGE})({json.dumps(op)},{json.dumps(payload)})')
        if isinstance(result,dict) and result.get('error'):
            raise ValueError(result['error'])
        return result

    def until(test,timeout=30):
        end=time.monotonic()+timeout
        while True:
            s=page('inspect')
            require(not s.get('failed'),'页面提示异常，请检查当前页')
            if test(s):
                return s
            if time.monotonic()>=end:
                emit(last=s)
                raise ValueError('未等到预期状态，保留现场，请先 status')
            time.sleep(1.1)

    def attach(key):
        path=paths[key]
        require(path.stat().st_size<=256*1024*1024,'分块传输的内存预算为 256 MiB，请使用网页原生文件选择')
        chunk=CHUNK_SIZE
        with path.open('rb') as fd:
            n=0
            while data:=fd.read(chunk):
                count=page('part',kind=key,n=n,data=base64.b64encode(data).decode('ascii'))
                require(count==n+1,'分块未确认，请勿重复提交')
                n+=1
        require(page('attach',kind=key,sha=hashes[key],mime=mime_type(path),
                     ext=path.suffix[1:].lower()) is True,'文件未附加')

    action=a.action
    if action=='status':
        emit(check=page('inspect'))
        return
    if action=='open':
        require(max(paths[k].stat().st_size for k in ('video','landscape','portrait'))<=256*1024*1024,'素材超过脚本内存预算，请使用原生文件选择')
        cli(*browser,'open',URL,'--window','foreground')
        time.sleep(3)
        s=until(lambda x:x.get('draft') or x.get('empty'))
        require(s.get('empty') and not s.get('draft'),'已有未发布视频，保留原草稿，停止上传')
        mark('empty',True)
        return
    if action=='prepare':
        require(record['phase']=='empty','已有上传记录，请先核对 status')
        require(page('inspect').get('empty'),'页面有变化，未开始上传')
        # Reserve the attempt atomically before any file bytes leave the computer.
        with state.with_suffix('.attempt').open('x', encoding='utf-8') as lock:
            lock.write(session)
        mark('uploading')
        attach('video')
        until(lambda s:s.get('ready') and s.get('blank') and not s.get('busy'),180)
        page('fill')
        until(lambda s:s.get('title') and s.get('body'),15)
        if ai:
            page('declare')
            until(lambda s:s.get('ai'))
        page('portrait')
        until(lambda s:s.get('portrait'))
        attach('portrait')
        mark('portrait')
        return
    expected={'horizontal':['portrait'],'apply':['landscape'],'save':['prepared','repaired'],
              'reopen':['saved','resaved'],'repair':['reopened'],'verify':['reopened','rechecked'],
              'finish':['verified']}
    phase=record['phase']
    require(phase in expected[action], '当前阶段不允许该操作，请先 status 核对现场')
    if action=='horizontal':
        page('landscape')
        until(lambda s:s.get('landscape'))
        attach('landscape')
        mark('landscape')
    elif action=='apply':
        page('apply')
        emit(check=until(lambda s:matches(s,ai),60))
        mark('prepared')
    elif action in ('save','finish'):
        require(matches(page('inspect'),ai),'暂存前核对失败')
        mark('saving')
        page('save')
        until(lambda s:s.get('draft') and s.get('resume'))
        mark('finished' if action=='finish' else 'resaved' if phase=='repaired' else 'saved')
    elif action=='reopen':
        page('resume')
        s=until(lambda s:s.get('ready') and s.get('title') and s.get('dual'))
        mark('reopened' if phase=='saved' else 'rechecked')
        emit(check=s)
    elif action=='repair':
        s=until(lambda s:s.get('visible') and s.get('duration'),25)
        require(s.get('stars') and s.get('dual') and s.get('title') and (not ai or s.get('ai'))
                and abs(s['duration']-seconds)<0.6 and s['size']==sizes['video'],
                '修复前无法确认同一作品及声明，保留原稿')
        page('repair')
        until(lambda s:matches(s,ai))
        mark('repaired')
    elif action=='verify':
        s=until(lambda s:matches(s,ai) and s.get('visible') and s.get('duration'),25)
        require(abs(s['duration']-seconds)<0.6 and s['size']==sizes['video'],'视频时长或尺寸与本地不符，请核实转码')
        v=page('play')
        require(v['played'] and abs(v['duration']-seconds)<0.6 and v['size']==sizes['video'],'播放未通过')
        emit(check=s,playback=v)
        mark('verified')


def main():
    a=options()
    result=plan(a)
    if a.action!='plan':
        live(a,*result)


if __name__=='__main__':
    configure_output()
    try:
        main()
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as error:
        print('已停止',error,file=sys.stderr)
        sys.exit(1)
