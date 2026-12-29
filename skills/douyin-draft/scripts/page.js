// Invoked by OpenCLI only on the two creator pages. Return checks, not account data.
async function draftUI(action, args) {
  const path = location.pathname.replace(/\/$/, '');
  const upload = '/creator-micro/content/upload', edit = '/creator-micro/content/post/video';
  const stop = error => { throw new Error(error); };
  if (location.origin !== 'https://creator.douyin.com' || ![upload, edit].includes(path))
    return {error:'页面不符，请检查登录、验证或页面改版'};
  const all = (s, t) => [...document.querySelectorAll(s)].filter(e =>
    e.offsetWidth && e.offsetHeight && getComputedStyle(e).visibility !== 'hidden' &&
    (t === undefined || e.innerText.trim() === t));
  const one = (s, t) => {
    const es = all(s,t);
    if (es.length !== 1 || es[0].disabled || es[0].getAttribute('aria-disabled') === 'true')
      stop('未找到唯一可操作控件 ' + (t || s));
    return es[0];
  };
  const wait = ms => new Promise(r=>setTimeout(r, ms));
  const text = document.body.innerText;
  const draft = /继续编辑|上次未发布|未完成的投稿|暂存的作品|草稿箱中有/.test(text);
  const videoInput = 'input[type=file][accept*="video"]';
  const titleInput = 'input[placeholder*="填写作品标题"]';
  const editor = 'div[contenteditable=true]';
  const coverInput = '[class^="selectArea-"] .semi-upload input.semi-upload-hidden-input';
  const clean = s => s.replace(/[\u200B\uFEFF]/g,'').replace(/\r\n?/g,'\n').trim();
  const modal = k => text.includes(k==='portrait'?'竖封面预览（3:4）':'横封面预览（4:3）');
  const empty = () => {
    const es = document.querySelectorAll(videoInput);
    if (path !== upload || document.readyState !== 'complete' || draft || es.length!==1 ||
        es[0].files.length || !es[0].parentElement.innerText.includes('直接将视频文件拖入此区域') ||
        all('[role=dialog],.semi-modal').length) return false;
    return true;
  };
  function inspect() {
    if (path===upload) return {page:'upload',draft,empty:empty(),resume:all('span','继续编辑').length===1};
    const title = all(titleInput), ed = all(editor);
    const caption = ed.length===1 ? clean(ed[0].innerText) : '';
    const covers = all('[class^="coverControl-"]').map(box=>{
      const i=box.querySelector('img');
      return [i?.naturalWidth||0,i?.naturalHeight||0];
    });
    const v=document.querySelector('video');
    const ratio = (idx,r)=>covers[idx] && Math.abs(covers[idx][0]/covers[idx][1]-r)<0.015;
    const ready = title.length===1 && ed.length===1 && all('button','暂存离开').length===1;
    return {page:'edit',ready,title:ready && title[0].value===args.title,
      body:caption===args.body, stars:caption.includes('\n*') &&
        caption.replace(/\n\*/g,'\n\n')===args.body, blank:ready && !caption && !title[0].value,
      covers, dual:!!(covers.length===2 && ratio(0,3/4) && ratio(1,4/3)),
      ai:all('[class^=selectText-]','内容由AI生成').length===1,
      coverOk:/封面(效果)?检测通过/.test(text),portrait:modal('portrait'),landscape:modal('landscape'),
      uploaded:text.includes('上传成功'),busy:/上传中|正在上传|封面上传中/.test(text),
      failed:/上传失败|转码失败|暂存失败|保存失败|重新登录|请完成安全验证/.test(text),
      visible:document.visibilityState==='visible',duration:v?.duration||0,
      size:[v?.videoWidth||0,v?.videoHeight||0]};
  }
  const same = info => info.ready && info.title && info.body && info.dual &&
    (!args.ai || info.ai) && !info.portrait && !info.landscape && !info.failed && !info.busy;
  const key = '__dyDraft_' + args.id;
  try {
    if (action==='inspect') return inspect();
    if (action==='resume') {
      if(path!==upload || !text.includes('上次未发布的视频')) stop('未见刚才的暂存提示');
      one('span','继续编辑').click(); return true;
    }
    if (action==='part' || action==='attach') {
      const video=args.kind==='video';
      if (video ? !empty() : path!==edit || !modal(args.kind) ||
          document.querySelectorAll(coverInput).length!==1) {
        delete window[key]; stop('上传区域变化或已有草稿');
      }
      if(action==='part'){
        if(args.n===0) window[key]=[];
        if(window[key]?.length!==args.n) stop('传输进度不符');
        return window[key].push(Uint8Array.from(atob(args.data), c=>c.charCodeAt(0)));
      }
      const parts=window[key]; delete window[key];
      if (!parts?.length) stop('未收到素材');
      const f=new File(parts,[args.kind,args.ext].join('.'),{type:args.mime});
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await f.arrayBuffer())),
        b=>b.toString(16).padStart(2,'0')).join('');
      if(hash!==args.sha) stop('素材校验失败');
      const dt=new DataTransfer();dt.items.add(f);
      if(video){
        if(!empty()) stop('上传页已变化');
        const area=document.querySelector(videoInput).parentElement;
        for(const type of ['dragenter','dragover','drop'])
          area.dispatchEvent(new DragEvent(type,{bubbles:true,cancelable:true,dataTransfer:dt}));
      } else {
        const input=document.querySelector(coverInput);
        if(!modal(args.kind)||!input?.accept.includes(args.mime)) stop('封面选择器不匹配');
        input.files=dt.files;
        for(const t of ['input','change'])input.dispatchEvent(new Event(t,{bubbles:true}));
      }
      return true;
    }
    if(path!==edit) stop('不在当前作品编辑页');
    const info=inspect();
    if(!info.ready || info.failed) stop('编辑表单未就绪或上传失败');
    if(action==='fill' || action==='repair'){
      if(action==='fill'){
        if(!info.blank) stop('编辑区非空，禁止覆盖');
        const input=one(titleInput);
        Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,args.title);
        input.dispatchEvent(new Event('input',{bubbles:true}));
        input.dispatchEvent(new Event('change',{bubbles:true}));
        await wait(350);
      } else if(!info.title || !info.stars || !info.dual) stop('仅修复当前定稿的段首星号');
      const ed=one(editor);ed.focus();
      const s=window.getSelection();
      s.selectAllChildren(ed);await wait(380);
      if(action==='repair' && clean(s.toString())!==clean(ed.innerText)) stop('未选中原文');
      const dt=new DataTransfer();dt.setData('text/plain',args.body);
      ed.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));
      return true;
    }
    if(!info.title || !info.body)stop('标题或文案与定稿不符');
    if(action==='declare' && args.ai){
      if(info.ai)return true;
      one('[class^=selectText-]','请选择自主声明').click();await wait(500);
      one('label','内容由AI生成').click();await wait(600);
      if(!document.body.innerText.includes('作者声明：内容由AI生成'))stop('声明预览不符');
      one('button','确定').click();
    } else if(action==='portrait'){
      const box=one('[class^=cover-tip-]','竖封面3:4').closest('[class^=coverControl-]');
      const targets=box?.querySelectorAll(':scope > [class^=cover-]:not([class^=cover-tip-])');
      if(targets?.length!==1)stop('竖封面入口不唯一');
      targets[0].click();
    } else if(action==='landscape' && info.portrait && !info.busy)one('button','设置横封面').click();
    else if(action==='apply' && info.landscape && !info.busy)one('button','完成').click();
    else if(action==='save' && same(info)){
      if(all('[role=dialog],.semi-modal').length)stop('请先核对弹窗');
      one('button','暂存离开').click();
    } else if(action==='play' && same(info)){
      const v=one('video');
      if(!info.visible || !v.paused || !v.duration)stop('请将本次编辑页置于前台，等待播放器加载');
      const muted=v.muted, pos=v.currentTime;
      try{
        v.muted=true;await Promise.race([v.play(),wait(3500)]);await wait(1300);
        return {played:v.currentTime>pos+0.15 || v.ended,duration:v.duration,size:[v.videoWidth,v.videoHeight]};
      }finally{v.pause();v.currentTime=pos;v.muted=muted;}
    } else stop('操作与当前页面或校验结果不符');
    return true;
  }catch(e){return {error:e.message.slice(0,140)};}
}
