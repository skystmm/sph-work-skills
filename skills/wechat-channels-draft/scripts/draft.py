#!/usr/bin/env python3
"""Save one WeChat Channels web video draft. Never publish."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

from PIL import Image
from draft_runtime import configure_output, reference_hashes
from transfer import attach, browser, evaluate, VIDEO_SEL, VIDEO_CHECK, COVER_SEL, COVER_CHECK

CREATE='https://channels.weixin.qq.com/platform/post/create'
DRAFTS='https://channels.weixin.qq.com/platform/post/draftListManager'
EDITOR = Path(__file__).with_name('editor.js').read_text(encoding='utf8')
STEPS = 'plan open resume prepare apply save check reopen verify status'.split()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def emit(**data):
    print(json.dumps(data, ensure_ascii=False), flush=True)


def digest(p):
    sha = hashlib.sha256()
    with p.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            sha.update(block)
    return sha.hexdigest()


def options(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=STEPS, default='plan', nargs='?')
    parser.add_argument('--project', type=Path, default=Path.cwd())
    for key in ['video', 'title', 'body', 'cover']:
        parser.add_argument('--'+key, help='File relative to project')
    parser.add_argument('--declaration', choices=['ai','unchanged'])
    parser.add_argument('--execute', action='store_true', help='Allow this live step')
    return parser.parse_args(argv)


def plan(a):
    root = a.project.resolve(strict=True)
    cfg = root/'本期配置.json'
    meta = json.loads(cfg.read_text(encoding='utf-8-sig')) if cfg.exists() else {}
    refs = reference_hashes(meta)
    cfg = meta.get('channels',{})
    manifest = root/'视频号发布'/'素材清单.json'
    if manifest.exists():
        more = json.loads(manifest.read_text(encoding='utf-8-sig'))
        cfg = more['channels']
        for name,sha in reference_hashes(more).items():
            check(refs.get(name,sha)==sha,'工程与视频号素材清单校验值冲突')
            refs[name]=sha
    paths, hashes, missing = {}, {}, []
    for key,pattern in {'video':'*.mp4','title':'视频号发布/标题.txt',
                        'body':'视频号发布/文案.txt','cover':'视频号发布/*封面*'}.items():
        name = getattr(a,key) or cfg.get(key)
        if not name:
            matches = [p for p in root.glob(pattern) if p.is_file() and
                       (key!='cover' or p.suffix.lower() in ('.png','.jpg','.jpeg'))]
            check(len(matches)==1, f'{key} 候选 {len(matches)} 个，请指定 --{key}')
            name = matches[0]
        p = (root/name).resolve(strict=True)
        check(p.is_relative_to(root) and p.is_file() and p.stat().st_size>0, key+' 文件异常')
        paths[key], hashes[key] = p, digest(p)
        reference = refs.get(p.relative_to(root))
        if reference:
            check(reference==hashes[key], key+' 与定稿校验值不同')
        else:
            missing.append(key)
    video = paths['video']
    check(video.suffix.lower()=='.mp4', '此脚本支持 MP4')
    proc = subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(video),'-frames:v','1',
                           '-an','-f','null','-'],capture_output=True,timeout=45)
    log = proc.stderr.decode(errors='replace')
    dur = re.search(r'Duration: (\d+):(\d+):([\d.]+)',log)
    dims = re.search(r'Video: .*?[\s,](\d{2,5})x(\d{2,5})\b',log)
    check(proc.returncode==0 and dur and dims, '无法验证视频首帧、时长与尺寸')
    seconds = int(dur[1])*3600+int(dur[2])*60+float(dur[3])
    size = list(map(int,dims.groups()))
    with Image.open(paths['cover']) as im:
        cover = im.size
        check(im.format=={'.png':'PNG','.jpg':'JPEG','.jpeg':'JPEG'}.get(paths['cover'].suffix.lower())
              and im.getexif().get(274,1)==1 and abs(im.width/im.height-.75)<.005,
              '请使用方向正确的 3:4 PNG/JPEG 视频号封面')
        im.load()
    title,text = [paths[k].read_text(encoding='utf-8-sig').strip() for k in ['title','body']]
    check(title and '\n' not in title and text, '请提供单行短标题和正文')
    tags = re.findall(r'(?<!\S)#[^#\s]+',text)
    check(len(tags)==len(set(tags)), '话题重复，请核对')
    data = dict(title=title,text=text,tags=tags,size=size,seconds=seconds,coverSize=list(cover),ai=a.declaration=='ai')
    if not 6<=len(title)<=16:
        emit(note='短标题超出常用 6–16 字范围，先核对平台提示')
    if any((root/'视频号发布'/proof).exists() for proof in ['草稿回读.png','草稿核验.json']):
        emit(note='本工程有草稿回读凭证，先核对已有草稿，勿直接重传')
    emit(files={k:str(p.relative_to(root)) for k,p in paths.items()},missing_hashes=missing,
         seconds=seconds,size=size,cover=cover,title_length=len(title),body_length=len(text),
         topics=len(tags),declaration=a.declaration)
    return root,paths,hashes,data



def protect(s,before=None,saved=False):
    check(s.get('page')=='list' and isinstance(s.get('total'),int) and s['total']==s.get('rows'),
          '未能读取完整草稿列表，请人工核对分页和容量')
    check(before is None or s['total']==before+int(saved),'草稿数量发生非预期变化')
    check(s.get('hits')==int(saved),'同文案草稿已存在或新稿不唯一，请核对，禁止重传')


def matches(s,a):
    return (not s.get('pending') and all(s.get(k) for k in ('title','body','topics','ready','hidden','unscheduled','cover'))
            and not s.get('modal') and s['size']==a['size'] and abs(s['duration']-a['seconds'])<.6)


def live(args,root,paths,hashes,data):
    op=args.action
    check(args.execute or op=='status','未执行，写入或打开网页需 --execute')
    check(args.declaration,'请按实际情况选 --declaration ai 或 unchanged')
    folder=root/'work'/'wechat-channels-draft'
    state=folder/(hashes['video']+'.json')
    check(folder.resolve()==folder and not state.is_symlink(),'状态目录或文件有软链接')
    if op=='open':
        check(not state.exists(),'已有本期操作记录，请先 status，勿重新上传')
        check(max(p.stat().st_size for p in paths.values())<=256*1024*1024,'超出脚本单文件 256 MiB 内存预算')
        record=dict(phase='opening',session='wx-video-'+secrets.token_hex(7),hashes=hashes,ai=data['ai'])
    else:
        check(state.is_file(),'未找到本期状态，请检查目录和视频')
        record=json.loads(state.read_text(encoding='utf-8'))
        check(record['hashes']==hashes and record['ai']==data['ai'],'定稿或声明已改变，停止操作')
    sid=record['session']
    review=sid+'-check'
    phase=record['phase']
    emit(phase=phase,session=sid,review=review)

    def mark(new,first=False):
        record['phase']=new
        folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        dest=state if first else state.with_suffix('.'+secrets.token_hex(6))
        with dest.open('x', encoding='utf-8') as out:
            json.dump(record,out)
        if not first:
            dest.replace(state)
        emit(phase=new)

    def ui(session,action='status'):
        payload={**data,'before':record.get('before'),'applied':record.get('applied')}
        return evaluate(session,'return await ('+EDITOR+')(root,'+json.dumps(action)+','+json.dumps(payload)+');')

    def until(session,test,timeout=35):
        end=time.monotonic()+timeout
        while True:
            s=ui(session)
            if test(s):
                return s
            if time.monotonic()>end:
                emit(last=s)
                raise ValueError('未确认预期状态，保留原页，请先 status')
            time.sleep(1.2)

    def visit(session,url):
        browser(session,'open',url,'--window','foreground')
        time.sleep(1.5)

    def inventory(session):
        s=until(session,lambda x:x.get('page')=='list' and x.get('total') is not None)
        time.sleep(1.1)
        again=ui(session)
        check(again==s,'草稿列表仍在变化，请核对网页')
        return s

    if op=='status':
        session=review if phase in ('checking','saved','reading','reopened','verified','needs_ai_check') else sid
        emit(check=ui(session))
        return
    allowed={'open':['opening'],'resume':['opening','opening_editor'],'prepare':['empty'],
             'apply':['cover'],'save':['prepared'],'check':['saving','checking','saved'],
             'reopen':['saved'],'verify':['reopened']}
    check(phase in allowed[op],'当前阶段不允许此动作，请先 status 核对原会话')
    if op=='open':
        mark('opening',True)
        visit(sid,DRAFTS)
    if op in ('open','resume'):
        if phase=='opening':
            s=inventory(sid)
            protect(s)
            record['before']=s['total']
            mark('opening_editor')
            visit(sid,CREATE)
        s=until(sid,lambda x:x.get('blank'))
        check(s['unscheduled'],'请核查定时状态')
        mark('empty')
        return
    if op=='prepare':
        check(ui(sid).get('blank'),'编辑页非空或已变化')
        ui(sid,'hide')
        until(sid,lambda s:s['hidden'] and s['blank'])
        with state.with_suffix('.attempt').open('x', encoding='utf-8') as lock:
            lock.write(sid)
        mark('uploading')
        attach(sid,paths['video'],'video',hashes['video'],VIDEO_SEL,VIDEO_CHECK)
        until(sid,lambda s:s.get('ready') and s.get('empty') and not s.get('pending'),200)
        ui(sid,'fill')
        until(sid,lambda s:s['title'] and s['body'] and s['topics'] and (not data['ai'] or s['ai']))
        ui(sid,'cover')
        until(sid,lambda s:s.get('modal'))
        attach(sid,paths['cover'],'cover',hashes['cover'],COVER_SEL,COVER_CHECK)
        until(sid,lambda s:s['custom'])
        mark('cover')
    elif op=='apply':
        ui(sid,'apply')
        time.sleep(2)
        s=until(sid,lambda s:matches(s,data))
        record['applied']=s['coverSize']
        emit(check=s)
        mark('prepared')
    elif op in ('save','check'):
        if op=='save':
            visit(review,DRAFTS)
            protect(inventory(review),record['before'])
            s=ui(sid)
            check(matches(s,data) and (not data['ai'] or s['ai']),'保存前核验失败')
            mark('saving')
            ui(sid,'save')
            time.sleep(3)
        mark('checking')
        visit(review,DRAFTS)
        s=inventory(review)
        protect(s,record['before'],True)
        emit(check=s)
        mark('saved')
    elif op=='reopen':
        protect(inventory(review),record['before'],True)
        mark('reading')
        ui(review,'reopen')
        s=until(review,lambda s:matches(s,data),90)
        emit(check=s)
        mark('reopened')
    elif op=='verify':
        s=until(review,lambda s:matches(s,data) and s.get('foreground'))
        v=ui(review,'play')
        check(v['played'] and v['size']==data['size'] and abs(v['duration']-data['seconds'])<.6,
              '短播未通过，请核对播放器')
        emit(check=s,playback=v)
        if data['ai'] and not v['aiRetained']:
            mark('needs_ai_check')
            emit(warning='视频号草稿重开后未见含AI生成内容标注。发表前需重新选择并核对。未发表。')
        else:
            mark('verified')


if __name__=='__main__':
    configure_output()
    try:
        a=options()
        result=plan(a)
        if a.action!='plan':
            live(a,*result)
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as error:
        print('已停止',error,file=sys.stderr)
        sys.exit(1)
