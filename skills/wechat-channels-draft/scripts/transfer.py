import base64, hashlib, json, mimetypes, subprocess, sys, secrets
from pathlib import Path

def browser(session, action, *args):
    try:
        r=subprocess.run(['opencli','browser','--session',session,action,*args],capture_output=True,timeout=60)
        msg=json.loads(r.stdout)
    except (subprocess.TimeoutExpired, ValueError):
        raise ValueError('OpenCLI 响应异常，请检查当前会话，勿重复上传') from None
    if r.returncode or not msg.get('ok'):
        raise ValueError('OpenCLI 操作未确认，请检查原页面')
    return msg['data']

def evaluate(session, code):
    guard="""const root=document.querySelector('wujie-app')?.shadowRoot;if(!root||location.origin!=='https://channels.weixin.qq.com'||!location.pathname.startsWith('/platform/post/'))return {error:'请检查当前登录和投稿页'};"""
    answer=browser(session,'eval','(async()=>{'+guard+code+'})()')
    if isinstance(answer,dict) and answer.get('error'):
        raise ValueError(answer['error'])
    return answer

def attach(session,path,kind,sha,selector,check):
    path=Path(path)
    size=420000 if sys.platform=='darwin' else 72000
    if path.stat().st_size>256*1024*1024: raise ValueError('文件超出脚本内存预算')
    key='window.__draft'+secrets.token_hex(8)
    guard="const inputs=root.querySelectorAll("+json.dumps(selector)+");const el=inputs[0];if(inputs.length!==1||el.type!=='file'||!("+check+")){delete "+key+";return {error:'请核对文件入口或页面状态'}};"
    with path.open('rb') as fd:
        n=0
        while chunk:=fd.read(size):
            data=base64.b64encode(chunk).decode('ascii')
            code=guard+(key+'=[];' if n==0 else '')+f"if({key}?.length!=={n})return -1;return {key}.push(Uint8Array.from(atob('{data}'),c=>c.charCodeAt(0)))"
            if evaluate(session,code)!=n+1:raise ValueError('分块校验失败')
            n+=1
    mime=mimetypes.guess_type(path)[0]
    name=kind+path.suffix.lower()
    code=guard+f"""const W={"el.ownerDocument.defaultView" if kind=="cover" else "window"};const f=new W.File({key},{json.dumps(name)},{{type:{json.dumps(mime)}}});delete {key};
const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await f.arrayBuffer())),b=>b.toString(16).padStart(2,'0')).join('');
if(hash!=={json.dumps(sha)}||!el.isConnected||!({check}))return {{error:'文件校验或页面核对失败'}};
const dt=new W.DataTransfer();dt.items.add(f);
el.files=dt.files; for(const type of ['input','change'])el.dispatchEvent(new W.Event(type,{{bubbles:true}}));
return {{attached:true,bytes:f.size}}"""
    return evaluate(session,code)

VIDEO_SEL='input[type=file][accept*="video/mp4"]'
VIDEO_CHECK="""location.pathname==='/platform/post/create' && el.files.length===0 && root.querySelector('.input-editor')?.innerText.trim()==='' && root.querySelector('input[placeholder*="短标题"]')?.value==='' && !root.querySelector('video')"""
COVER_SEL='.single-cover-uploader-wrap input[type=file][accept*="image"]'
COVER_CHECK="""el.parentElement.innerText.includes('上传封面') && [...root.querySelectorAll('h3')].some(x=>x.offsetWidth&&x.innerText.trim()==='编辑封面')"""
