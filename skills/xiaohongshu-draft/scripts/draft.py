#!/usr/bin/env python3
"""Save one verified video to the current Chrome profile's Xiaohongshu drafts."""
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
from draft_runtime import configure_output, reference_hashes, run_opencli
from transfer import attach, browser, evaluate, VIDEO_SEL, VIDEO_CHECK, COVER_SEL, COVER_CHECK

URL = 'https://creator.xiaohongshu.com/publish/publish?from=menu_left&target=video'
EDITOR = Path(__file__).with_name('editor.js').read_text(encoding='utf8')
STEPS = 'plan open resume prepare apply save reopen verify finish status'.split()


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


def parse_text(text):
    lines = text.splitlines()
    check(bool(lines), '正文为空')
    tags = lines[-1].split() if lines[-1].startswith('#') else []
    check(all(re.fullmatch(r'#[^\s#]+',t) for t in tags) and len(set(tags))==len(tags),
          '末行请使用无重复的 #话题，以单空格分隔')
    base = '\n'.join(lines[:-1]).rstrip() if tags else text
    check(base and not re.search(r'(^|\s)#[^\s#]+',base), '正文缺失或话题不在独立末行，先核对格式')
    check(text==base+('\n\n'+' '.join(tags) if tags else ''), '话题行与正文间需一个空行，勿自动改稿')
    return base,tags


def plan(a):
    root = a.project.resolve(strict=True)
    cfg = root/'本期配置.json'
    meta = json.loads(cfg.read_text(encoding='utf-8-sig')) if cfg.exists() else {}
    paths, hashes, missing = {}, {}, []
    for key,pattern in {'video':'*.mp4','title':'小红书发布/标题.txt',
                        'body':'小红书发布/正文.txt','cover':'小红书发布/*封面*'}.items():
        name = getattr(a,key) or meta.get('xhs',{}).get(key)
        if not name:
            matches = [p for p in root.glob(pattern) if p.is_file() and
                       (key!='cover' or p.suffix.lower() in ('.png','.jpg','.jpeg'))]
            check(len(matches)==1, f'{key} 候选 {len(matches)} 个，请指定 --{key}')
            name = matches[0]
        p = (root/name).resolve(strict=True)
        check(p.is_relative_to(root) and p.is_file() and p.stat().st_size>0, key+' 文件异常')
        paths[key], hashes[key] = p, digest(p)
        reference = reference_hashes(meta).get(p.relative_to(root))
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
              '请使用方向正确的 3:4 PNG/JPEG 小红书封面')
        im.load()
    title,text = [paths[k].read_text(encoding='utf-8-sig').strip() for k in ['title','body']]
    check(title and '\n' not in title and len(title)<=20 and len(text)<=1000,
          '请核对标题和正文长度，脚本按 20/1000 初筛，不截断')
    base,tags = parse_text(text)
    data = dict(title=title, text=text, base=base, tags=tags, size=size, seconds=seconds, ai=a.declaration=='ai')
    emit(files={k:str(p.relative_to(root)) for k,p in paths.items()},missing_hashes=missing,
         seconds=seconds,size=size,cover=cover,title_length=len(title),body_length=len(text),
         topics=len(tags),declaration=a.declaration)
    return root,paths,hashes,data


def inventory(title):
    try:
        p = run_opencli(['xiaohongshu','drafts','--type','video','-f','json'], timeout=50)
        msg = json.loads(p.stdout)
    except (subprocess.TimeoutExpired,ValueError):
        raise ValueError('无法读取视频草稿，停止操作') from None
    check(not p.returncode and msg.get('ok') and isinstance(msg.get('data'),list),'草稿列表异常')
    ids, hits = set(), []
    for row in msg['data']:
        check(row.get('id') is not None and 'title' in row,'草稿信息不完整')
        key = hashlib.sha256(str(row['id']).encode()).hexdigest()
        ids.add(key)
        if str(row['title'] or '').strip()==title:
            hits.append(key)
    check(len(ids)==len(msg['data']),'草稿标记不唯一')
    return ids,hits


def protect(initial,current,hits,mode,target=None):
    if mode=='before':
        check(len(current)<100 and current==initial and not hits,'草稿已满、列表变化或已有同名草稿')
        return
    check(len(hits)==1 and hits[0] not in initial and current==initial|{hits[0]},
          '未能证明只新增了目标草稿，请核对，勿重传')
    check(target is None or hits[0]==target,'草稿身份发生变化，保留现场')
    return hits[0]


def live(a,root,paths,hashes,data):
    action = a.action
    check(a.execute or action=='status','联网操作需要 --execute，未执行')
    check(a.declaration,'明确指定 --declaration ai 或 unchanged')
    folder = root/'work'/'xhs-draft'
    state = folder/(hashes['video']+'.json')
    check(folder.resolve()==folder and not state.is_symlink(),'状态目录或文件包含软链接')
    title = data['title']
    if action=='open':
        check(not state.exists(),'有操作记录，先 status，不重复上传')
        check(max(p.stat().st_size for p in paths.values())<=256*1024*1024,'超过 256 MiB 脚本内存预算')
        ids,hits = inventory(title)
        protect(ids,ids,hits,'before')
        record = dict(session='xhs-video-'+secrets.token_hex(8),before=sorted(ids),ai=data['ai'],
                      hashes=hashes,phase='opening')
    else:
        check(state.exists(),'未找到本次状态，核对工程与视频')
        record = json.loads(state.read_text(encoding='utf-8'))
        check(hashes==record['hashes'] and data['ai']==record['ai'],'素材或声明变化，停止操作')
    session,initial = record['session'],set(record['before'])
    emit(session=session,phase=record['phase'],original_count=len(initial))

    def mark(phase,first=False):
        record['phase']=phase
        folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        dst = state if first else state.with_suffix('.'+secrets.token_hex(5))
        with dst.open('x', encoding='utf-8') as out:
            json.dump(record,out)
        if not first:
            dst.replace(state)
        emit(phase=phase)

    def ui(name,**kwargs):
        payload = json.dumps({**data,**kwargs})
        return evaluate(session,'return await ('+EDITOR+')('+json.dumps(name)+','+payload+');')

    def until(test,timeout=30):
        end = time.monotonic()+timeout
        while True:
            s=ui('status')
            check(not s['errorOnPage'],'页面报告错误，请先核对原页面')
            if test(s):
                return s
            if time.monotonic()>=end:
                emit(last=s)
                raise ValueError('页面状态未确认，请先 status，勿重复上传')
            time.sleep(1)

    def matches(s):
        return (s['title'] and s['exact'] and s['topicsOK'] and s['cover'] and not s['modal']
                and (not data['ai'] or s['ai']) and s['ready'] and s['size']==data['size']
                and abs(s['duration']-data['seconds'])<0.6)

    def confirm():
        ids,hits=inventory(title)
        record['target']=protect(initial,ids,hits,'after',record.get('target'))
        emit(count=len(ids),originals_preserved=True,unique_target=True)

    if action=='status':
        emit(check=ui('status'))
        return
    if action=='open':
        mark('opening',True)
        browser(session,'open',URL,'--window','foreground')
    if action in ('open','resume'):
        check(record['phase']=='opening','只能恢复尚未进入上传阶段的会话')
        if action=='resume':
            protect(initial,*inventory(title),'before')
        s=until(lambda x:x['blank'])
        check(s['count']==len(initial) or (s['count'] is None and not initial),'网页与 CLI 草稿数量不一致')
        mark('empty')
        return
    expected={'prepare':'empty','apply':'cover','save':'prepared','reopen':'saved',
              'verify':'reopened','finish':'verified'}
    check(record['phase']==expected[action],'阶段不符，请先 status 查看原会话')
    if action=='prepare':
        protect(initial,*inventory(title),'before')
        s=ui('status')
        check(s['blank'] and (s['count']==len(initial) or (not initial and s['count'] is None)),
              '投稿入口或草稿数量变化')
        with state.with_suffix('.attempt').open('x', encoding='utf-8') as lock:
            lock.write(session)
        mark('uploading')
        attach(session,paths['video'],'video',hashes['video'],VIDEO_SEL,VIDEO_CHECK)
        until(lambda s:s['empty'] and s['ready'],180)
        ui('fill')
        for i in range(len(data['tags'])):
            ui('topic',index=i)
        s=until(lambda s:s['exact'] and s['topicsOK'] and s['title'])
        if data['ai'] and not s['ai']:
            check(not s['declared'],'请先核对已有内容声明')
            browser(session,'click','.declaration-control .d-select')
            time.sleep(.65)
            ui('declare')
            until(lambda s:s['ai'])
        ui('cover')
        until(lambda s:s['modal'])
        attach(session,paths['cover'],'cover',hashes['cover'],COVER_SEL,COVER_CHECK)
        mark('cover')
    elif action=='apply':
        ui('apply')
        time.sleep(2)
        emit(check=until(matches))
        mark('prepared')
    elif action in ('save','finish'):
        if action=='save':
            protect(initial,*inventory(title),'before')
        else:
            confirm()
        check(matches(ui('status')),'暂存前发现差异')
        mark('saving')
        ui('save')
        until(lambda s:not s['form'] and (s['blank'] or s['drawer']) and s['count']==len(initial)+1)
        confirm()
        mark('saved' if action=='save' else 'finished')
    elif action=='reopen':
        confirm()
        s=ui('status')
        check(not s['form'] and (s['blank'] or s['drawer']) and s['count']==len(initial)+1,'草稿入口变化，请检查原会话')
        if not s['drawer']:
            browser(session,'click','.draft-title-box')
        until(lambda s:s['drawer'])
        ui('edit')
        emit(check=until(matches,90))
        mark('reopened')
    elif action=='verify':
        s=until(lambda s:matches(s) and s['visible'],25)
        v=ui('play')
        check(v['played'] and abs(v['duration']-data['seconds'])<.6 and v['size']==data['size'],
              '试播或时长、尺寸校验未通过')
        emit(check=s,playback=v)
        mark('verified')


if __name__=='__main__':
    configure_output()
    try:
        args=options()
        result=plan(args)
        if args.action!='plan':
            live(args,*result)
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as error:
        print('已停止',error,file=sys.stderr)
        sys.exit(1)
