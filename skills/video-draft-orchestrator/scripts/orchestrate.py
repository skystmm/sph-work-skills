#!/usr/bin/env python3
"""Agent-led orchestration of the three installed draft-only skills."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from datetime import datetime

HOME = Path(__file__).resolve().parents[2]
# Only sibling skills are executable. The project supplies paths to data, never commands.
SKILLS = {
    'xhs': ('xiaohongshu-draft', 'xhs-draft', '小红书', '小红书发布'),
    'douyin': ('douyin-draft', 'douyin-draft', '抖音', '抖音发布'),
    'channels': ('wechat-channels-draft', 'wechat-channels-draft', '视频号', '视频号发布'),
}
EVIDENCE = {'xhs': ['work/xhs-draft/草稿卡片.png'],
            'douyin': ['work/douyin/draft-thumb-view.png'],
            'channels': ['视频号发布/草稿回读.png','视频号发布/草稿核验.json']}
FINALS = {'xhs': {'finished'}, 'douyin': {'finished'}, 'channels': {'verified','needs_ai_check'}}
NEXT = {
    'new':'open', 'empty':'prepare', 'cover':'apply', 'portrait':'horizontal',
    'landscape':'apply', 'prepared':'save', 'repaired':'save', 'saved':'reopen',
    'resaved':'reopen', 'reopened':'verify', 'rechecked':'verify', 'verified':'finish',
}
REVIEW = {
    'empty':'核对当前账号、空白投稿页和原草稿保护提示',
    'cover':'对照定稿检查 3:4 封面，视频号同时检查主页及分享卡片',
    'portrait':'检查抖音 3:4 竖封面',
    'landscape':'检查抖音 4:3 横封面',
    'prepared':'核实上传与转码完成、标题文案及话题、标注和实际缩略图，确保未定时',
    'repaired':'核对修复后的正文、声明和封面',
    'reopened':'重开后核对目标、实际封面及文字，保持播放器在前台',
    'rechecked':'核对修复后重开的正文、声明和封面',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def emit(**data):
    print(json.dumps(data, ensure_ascii=False), flush=True)


def load(p):
    obj = json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}
    require(isinstance(obj,dict), f'{p.name} 应是 JSON 对象')
    return obj


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def local(root, name):
    require(isinstance(name,str) and name.strip(), '缺少有效的工程内文件路径')
    path=(root/name).resolve(strict=True)
    require(path.is_relative_to(root) and path.is_file(), '素材不在工程内或不是文件')
    return path


def video_path(root, args):
    cfg=load(root/'本期配置.json')
    custom=load(root/'三平台草稿.json')
    require(not set(custom)-{'video',*SKILLS}, '三平台草稿.json 有未知键')
    # Explicit project-level video wins. Otherwise require all available pointers to agree.
    override=args.video or custom.get('video')
    if override:
        return local(root,override),custom
    pointers=[]
    # Subset retries must resolve the same project-wide video as the original run.
    for k in SKILLS:
        info=cfg.get(k,{})
        if k=='channels':
            info=load(root/'视频号发布/素材清单.json').get(k,info)
        if isinstance(info,dict) and info.get('video'):
            pointers.append(local(root,info['video']))
    choices=set(pointers or [p.resolve() for p in root.glob('*.mp4') if p.is_file()])
    require(len(choices)==1,'无法唯一确认共同成片，请按定稿指定 --video，不按修改时间猜测')
    return local(root,str(choices.pop())),custom


def fields(key):
    return {'title','body'} | ({'portrait','landscape'} if key=='douyin' else {'cover'})


class Job:
    def __init__(self,root,key,video,custom,declaration):
        skill,work,self.label,self.folder=SKILLS[key]
        self.key,self.root,self.video=key,root,video
        self.script=HOME/skill/'scripts/draft.py'
        require(self.script.is_file(),f'缺少依赖 {skill}')
        self.work=root/'work'/work
        require(self.work.resolve()==self.work,'子流程状态目录包含软链接')
        options=custom.get(key,{})
        require(isinstance(options,dict) and not set(options)-fields(key)-{'declaration'},
                f'{key} 配置字段有误')
        self.ai=options.get('declaration',declaration)
        require(self.ai in (None,'ai','unchanged'),'声明仅支持 ai / unchanged')
        self.files={'video':video,**{k:local(root,v) for k,v in options.items() if k!='declaration'}}
        self.hashes={}
        self.evidence=[name for name in EVIDENCE[key] if (root/name).is_file()]

    def call(self,action):
        require(action in {'plan','status','resume','check','repair',*NEXT.values()},'未知动作')
        cmd=[sys.executable,'-B',str(self.script),action,'--project',str(self.root)]
        if self.ai:
            cmd+=['--declaration',self.ai]
        for k,v in self.files.items():
            cmd+=['--'+k,str(v)]
        if action not in ('plan','status'):
            cmd+=['--execute']
        res=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,encoding='utf-8')
        # Child stdout may contain identifiers. Keep it in memory only.
        events=[]
        for line in res.stdout.splitlines():
            try:
                item=json.loads(line)
            except ValueError:
                continue
            if isinstance(item,dict):
                events.append(item)
        if res.returncode:
            msg=next((line for line in reversed(res.stderr.splitlines()) if line.startswith('已停止')),None)
            raise ValueError((msg or f'{self.label} 子流程返回错误 {res.returncode}')[:180])
        return events

    def plan(self,digest):
        info=next((x for x in self.call('plan') if 'files' in x),None)
        require(info and set(info['files'])==fields(self.key)|{'video'},'子流程预检未返回完整素材')
        self.files={k:local(self.root,v) for k,v in info['files'].items()}
        require(self.files['video']==self.video,'子流程成片不一致')
        require(len(set(self.files.values()))==len(self.files),'同一文件被用作不同字段')
        require(max(p.stat().st_size for p in self.files.values())<=256*1024*1024,'超出子流程单文件 256 MiB 预算')
        self.hashes={k:sha(p) for k,p in self.files.items()}
        require(self.hashes['video']==digest,'预检期间视频变动')
        self.state=self.work/(digest+'.json')
        self.assert_files()
        s=self.read()
        emit(platform=self.key,files=info['files'],seconds=info['seconds'],declaration=self.ai,
             topics=info['topics'],missing_hashes=info.get('missing_hashes',info.get('missing_reference_hashes',[])),
             phase=s['phase'],prior_evidence=self.evidence)

    def assert_files(self):
        for k,p in self.files.items():
            require(local(self.root,str(p))==p and sha(p)==self.hashes[k],f'{k} 已变化，停止使用旧计划')

    def read(self):
        require(self.work.resolve()==self.work and not self.state.is_symlink(),'状态路径异常')
        if not self.state.exists():
            require(not self.state.with_suffix('.attempt').exists(),'有未核实上传记录，请先查原草稿')
            return {'phase':'new'}
        s=load(self.state)
        require(s.get('hashes')==self.hashes and (self.ai is None or s.get('ai')==(self.ai=='ai')),
                '同一视频已有不同素材或声明记录，保留原稿')
        require(isinstance(s.get('phase'),str),'原操作记录不完整')
        return s

    def review_session(self,phase,state):
        # The agent inspects the page using the session shown here, not the user.
        session=state.get('session') or ('dy-draft-'+state.get('id','') if self.key=='douyin' else '')
        if self.key=='channels' and phase in ('saved','reopened','reading','checking'):
            session+='-check'
        return session

    def gate(self,phase,state,prompt,choices=('ok','skip','stop')):
        emit(review=self.key,phase=phase,session=self.review_session(phase,state),
             inspect=prompt,allowed=choices)
        response=input().strip()
        require(response in choices,'检查点回复无效，保留现场')
        if response=='stop':
            raise KeyboardInterrupt
        if response=='skip':
            raise ValueError('核对未通过，跳过此平台，保留现场')
        return response

    def show_checks(self,events):
        for e in events:
            if isinstance(e.get('check'),dict):
                safe={k:v for k,v in e['check'].items() if isinstance(v,(bool,int,float))}
                emit(platform=self.key,checks=safe)

    def result(self,phase,previous=False):
        return {'phase':phase,'previous':previous,
                'status':'AI 标注待复核' if phase=='needs_ai_check' else
                         '此前已核验，本次跳过' if previous else '已暂存并重开试播'}

    def run(self):
        require(self.ai,'未指定声明方式')
        state=self.read()
        phase=state['phase']
        if phase in FINALS[self.key]:
            return self.result(phase,True)
        if phase=='new' and self.evidence:
            self.gate(phase,state,'存在旧回读凭证。仅原稿已核实属于其他视频才可继续，同一视频直接跳过',
                      ('unrelated','skip','stop'))
        if phase!='new':
            # Read-only inspection is required before resuming a previous run.
            if phase not in ('opening','opening_editor','saving','checking'):
                self.show_checks(self.call('status'))
            self.gate(phase,state,'核实原会话、同一作品、账号及上次动作结果。禁止从头重传')
        for _ in range(18):
            phase=state['phase']
            if phase in FINALS[self.key]:
                return self.result(phase)
            action=NEXT.get(phase)
            if phase in ('opening','opening_editor') and self.key in ('xhs','channels'):
                action='resume'
            if phase in ('saving','checking') and self.key=='channels':
                action='check'
            require(action, f'处于 {phase}，先检查原页面，不自动重试写入')
            if phase in REVIEW:
                repair=self.key=='douyin' and phase=='reopened'
                choices=('ok','repair','skip','stop') if repair else ('ok','skip','stop')
                if self.gate(phase,state,REVIEW[phase],choices)=='repair':
                    action='repair'
            if phase in ('saved','resaved'):
                self.gate(phase,state,'确认本次保存成功且待重开的确为目标草稿，视频号查卡片缩略图')
            self.assert_files()
            require(self.read()==state,'另一进程变更了状态，请先核查')
            emit(platform=self.key,action=action)
            events=self.call(action)
            new=self.read()
            expected={'open':{'empty'},'resume':{'empty'},
                      'prepare':{'portrait' if self.key=='douyin' else 'cover'},
                      'horizontal':{'landscape'},'apply':{'prepared'},'repair':{'repaired'},
                      'save':{'resaved' if phase=='repaired' else 'saved'},'check':{'saved'},
                      'reopen':{'rechecked' if phase=='resaved' else 'reopened'},
                      'verify':FINALS['channels'] if self.key=='channels' else {'verified'},
                      'finish':{'finished'}}
            require(new['phase'] in expected[action] and any(e.get('phase')==new['phase'] for e in events),
                    '子流程状态未确认，停止推进')
            if action=='verify':
                require(any(e.get('playback',{}).get('played') is True for e in events),'缺少试播回执')
                if self.key=='channels' and self.ai=='ai' and new['phase']=='verified':
                    require(any(e.get('playback',{}).get('aiRetained') is True for e in events),'视频号标注待复核')
            self.show_checks(events)
            state=new
        raise ValueError('流程超出预期步骤，请核对现场')


def prepare(args):
    root=args.project.resolve(strict=True)
    platforms=list(dict.fromkeys(args.only or SKILLS))
    video,custom=video_path(root,args)
    digest=sha(video)
    for config in ('本期配置.json','视频号发布/素材清单.json'):
        ref=load(root/config).get('sha256',{})
        require(isinstance(ref,dict),'校验清单格式不符')
        for name, expected in ref.items():
            if Path(name) == video.relative_to(root):
                require(expected == digest, '工程成片校验值不符')
    jobs,errors={},{}
    emit(video=str(video.relative_to(root)),video_sha256=digest,targets=platforms)
    for key in platforms:
        try:
            job=Job(root,key,video,custom,args.declaration)
            job.plan(digest)
            jobs[key]=job
        except (OSError, ValueError, TypeError, KeyError) as error:
            emit(platform=key,failed=str(error))
            errors[key]={'status':'预检未通过','phase':'preflight'}
    # A misrouted field must not silently reuse another platform's copy or cover.
    owners={}
    for key,j in jobs.items():
        for name,p in j.files.items():
            if name=='video':
                continue
            for other,(_,_,_,directory) in SKILLS.items():
                if p.is_relative_to(root/directory) and other!=key:
                    require(name in custom.get(key,{}),f'{key} 的 {name} 指向其他平台目录，请核对')
            if p in owners:
                require(name in custom.get(key,{}) or owners[p][1] in custom.get(owners[p][0],{}),
                        '发现跨平台共用素材路径，先明确确认并配置')
            owners[p]=(key,name)
    return root,digest,jobs,errors


def write_report(file,results):
    tmp=file.with_suffix('.'+secrets.token_hex(6))
    payload={'at':datetime.now().astimezone().isoformat(timespec='seconds'),
             'video_sha256':file.stem,'results':results}
    with tmp.open('x',encoding='utf8') as f:
        json.dump(payload,f,ensure_ascii=False,indent=2)
    tmp.replace(file)


@contextmanager
def project_lock(path):
    require(not path.is_symlink() and path.resolve() == path, '锁路径异常')
    flags = os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
    with os.fdopen(os.open(path, flags, 0o600), 'r+b', buffering=0) as stream:
        if os.name == 'nt':
            import msvcrt
            # The byte range can extend beyond EOF, even for a new empty file.
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise ValueError('无法锁定工程，请检查权限或是否已有编排在运行') from exc
            try:
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield  # Closing the file releases flock.


def run(root,digest,jobs,errors):
    require(sys.stdin.isatty(),'run 需用交互终端供助手逐项核验，不接受批量自动确认')
    require(all(job.ai for job in jobs.values()),'请明确各平台声明后再运行')
    folder=root/'work'/'video-draft-orchestrator'
    require(folder.resolve()==folder,'编排记录目录存在软链接')
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    report=folder/(digest+'.json')
    require(not report.is_symlink(),'报告文件为软链接')
    lock=folder/'active.lock'
    with project_lock(lock):
        results=load(report).get('results',{})
        require(isinstance(results,dict),'报告格式不符')
        results.update(errors)
        for key,j in jobs.items():
            try:
                results[key]=j.run()
            except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as error:
                emit(platform=key,blocked=str(error))
                try:
                    phase=j.read()['phase']
                except (ValueError,OSError,KeyError,TypeError):
                    phase='unknown'
                results[key]={'status':'保留现场，需核查','phase':phase,'blocked':True}
            except (EOFError,KeyboardInterrupt):
                emit(stopped=True,platform=key)
                return 130
            emit(platform=key,result=results[key])
            write_report(report,results)
        write_report(report,results)
        emit(results={k:results[k] for k in [*jobs,*errors]},report=str(report.relative_to(root)))
        if errors or any(results[k].get('blocked') for k in jobs):
            return 2
        return 3 if any(results[k]['phase']=='needs_ai_check' for k in jobs) else 0


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['plan','run'],default='plan',nargs='?')
    p.add_argument('--project',type=Path,default=Path.cwd())
    p.add_argument('--video',help='Confirmed MP4 relative to the project root')
    p.add_argument('--declaration',choices=['ai','unchanged'])
    p.add_argument('--only',nargs='+',choices=list(SKILLS))
    p.add_argument('--execute',action='store_true')
    args=p.parse_args()
    if args.action=='run':
        require(args.execute,'未执行，授权保存草稿后使用 run --execute')
    root,digest,jobs,errors=prepare(args)
    if args.action=='plan':
        emit(offline=True,materials_checked=list(jobs),errors=list(errors),
             prior_review_required=[k for k,j in jobs.items() if j.evidence or j.read()['phase']!='new'])
        return 2 if errors else 0
    require(jobs,'没有符合条件的平台')
    return run(root,digest,jobs,errors)


if __name__=='__main__':
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    try:
        sys.exit(main())
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print('已停止',exc,file=sys.stderr)
        sys.exit(2)

