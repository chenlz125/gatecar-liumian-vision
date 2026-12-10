import {basicSetup, cpp, EditorState, EditorView, indentWithTab, keymap} from './vendor/codemirror.js';

export async function mount(ctx) {
  const launch=document.createElement('button');
  launch.type='button';launch.textContent='流眄视觉';
  launch.setAttribute('aria-haspopup','dialog');
  const navigation=document.querySelector('.primary-nav');
  if(navigation){navigation.append(launch);ctx.element.hidden=true;}
  else ctx.element.append(launch);
  const dialog=document.createElement('dialog');
  dialog.setAttribute('aria-label','流眄视觉开发套件');
  dialog.className='liumian-window';
  dialog.style.cssText='width:96vw;max-width:1600px;height:92dvh;max-height:96dvh;padding:0;border:1px solid #b8cbd5;border-radius:8px;overflow:hidden;background:white';
  const bar=document.createElement('header');
  bar.style.cssText='display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 16px;background:#183344;color:white;height:44px;box-sizing:border-box';
  const heading=document.createElement('strong');heading.textContent='流眄 · 视觉开发台';
  const close=document.createElement('button');close.type='button';close.textContent='关闭';
  close.style.cssText='padding:2px 12px;background:white;color:#183344;border:1px solid #b8cbd5;border-radius:4px';
  bar.append(heading,close);
  const root=document.createElement('div');
  root.style.cssText='height:calc(100% - 44px);overflow:auto;padding:16px;box-sizing:border-box';
  dialog.append(bar,root);document.body.append(dialog);
  let editorView;
  ctx.listen(launch,'click',()=>{if(!dialog.open)dialog.showModal();editorView?.requestMeasure();});
  ctx.listen(close,'click',()=>dialog.close());
  ctx.cleanup(()=>{if(dialog.open)dialog.close();launch.remove();dialog.remove();});
  root.classList.add('liumian-panel');
  const style = document.createElement('style');
  style.textContent = `
    .liumian-panel{grid-column:1/-1;color:#203140}
    .liumian-panel .lm-title{display:flex;justify-content:space-between;gap:16px;align-items:baseline;flex-wrap:wrap;border-bottom:2px solid #337dac;margin-bottom:16px}
    .liumian-panel .lm-title h2{font:600 22px/1.4 'Microsoft YaHei',sans-serif;margin:0 0 8px}
    .liumian-panel .lm-title span{font:12px Consolas,monospace;color:#506577}
    .liumian-panel .lm-layout{display:grid;grid-template-columns:minmax(300px,1.2fr) minmax(280px,1fr);gap:24px}
    .liumian-panel .lm-layout>div{min-width:0}
    .liumian-panel .lm-images{display:flex;gap:12px;flex-wrap:wrap;background:#edf3f7;padding:12px}
    .liumian-panel figure{margin:0;flex:1;min-width:180px}
    .liumian-panel figcaption{font-size:12px;margin-bottom:6px}
    .liumian-panel canvas{width:100%;height:auto;image-rendering:pixelated;background:#203140;display:block}
    .liumian-panel .lm-fields{display:grid;grid-template-columns:1fr 1fr;gap:0 12px}
    .liumian-panel label{display:flex;justify-content:space-between;gap:8px;font-size:13px;margin:7px 0}
    .liumian-panel input[type=number]{width:90px}
    .liumian-panel .lm-source{height:360px;min-width:0;max-width:100%;border:1px solid #bbcad3;border-radius:4px;overflow:hidden;margin:8px 0 12px}
    .liumian-panel .cm-editor{height:100%;font-size:13px}
    .liumian-panel .cm-scroller{font-family:Consolas,'Microsoft YaHei',monospace}
    .liumian-panel .cm-gutters{background:#edf3f7;color:#506577;border-color:#d2dce2}
    .liumian-panel .cm-focused{outline:2px solid #337dac;outline-offset:-2px}
    .liumian-panel .lm-actions{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}
    .liumian-panel .lm-build{background:#236b99;color:white;border-color:#236b99}
    .liumian-panel output{display:block;white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}
    .liumian-panel .lm-help{font-size:12px;color:#506577}
    .liumian-panel summary{cursor:pointer;margin:10px 0;font-weight:600}
    @media(max-width:850px){.liumian-panel .lm-layout{grid-template-columns:1fr}.liumian-panel .lm-fields{grid-template-columns:1fr}}
  `;
  const title = document.createElement('div'); title.className='lm-title';
  title.innerHTML='<h2>流眄 · 视觉开发台</h2><span>GRAY8 / 188 × 120 / C11</span>';
  const layout=document.createElement('div');layout.className='lm-layout';
  const left=document.createElement('div'),right=document.createElement('div');layout.append(left,right);
  const images=document.createElement('div');images.className='lm-images';
  function camera(label){const figure=document.createElement('figure');const caption=document.createElement('figcaption');caption.textContent=label;const canvas=document.createElement('canvas');canvas.width=188;canvas.height=120;canvas.setAttribute('aria-label',label);figure.append(caption,canvas);images.append(figure);return canvas;}
  const raw=camera('相机原图'),debug=camera('算法输入 / 二值图 · 绿左 / 蓝右 / 红中');
  const metadata=document.createElement('p');metadata.className='lm-help';metadata.textContent='编译载入后，在仿真中运行或单步即可查看相机。';
  left.append(images,metadata);
  const lightTitle=document.createElement('h3');lightTitle.textContent='光照测试';
  const lightForm=document.createElement('div');lightForm.className='lm-fields';
  const advanced=document.createElement('details');advanced.innerHTML='<summary>光斑位置与反光形状</summary>';
  const advancedForm=document.createElement('div');advancedForm.className='lm-fields';advanced.append(advancedForm);
  const lightInputs={};
  function number(parent,label,key,spec,step){const line=document.createElement('label');line.append(document.createTextNode(label));const input=document.createElement('input');input.type='number';input.min=spec.min;input.max=spec.max;input.step=step;input.value=spec.default;input.setAttribute('aria-label',label);line.append(input);parent.append(line);return input;}
  for(const spec of LIGHT_FIELDS)lightInputs[spec.key]=number(spec.group==='basic'?lightForm:advancedForm,spec.label,spec.key,{min:spec.lo,max:spec.hi,default:spec.default},spec.step);
  const lightActions=document.createElement('div');lightActions.className='lm-actions';
  const status=document.createElement('output');status.setAttribute('aria-live','polite');status.setAttribute('aria-label','流眄操作结果');
  const lightHelp=document.createElement('p');lightHelp.className='lm-help';lightHelp.textContent='应用后光照在 C 工作区内处理，右图显示处理后的算法输入。无需修改宿主。';
  left.append(lightTitle,lightForm,advanced,lightActions,lightHelp);
  const controlTitle=document.createElement('h3');controlTitle.textContent='C 算法与控制参数';
  const controlForm=document.createElement('div');controlForm.className='lm-fields';
  const controls={};
  for(const [key,label] of [['speed_m_s','目标速度（m/s）'],['gain','循线增益'],['use_perspective','逆透视（0 关 / 1 开）'],['preview_binary','输出（0 光照图 / 1 二值图）']])controls[key]=number(controlForm,label,key,CONTROL_FIELDS[key],CONTROL_FIELDS[key].type==='integer'?1:.05);
  const warning=document.createElement('p');warning.className='lm-help';warning.textContent='逆透视默认关闭。开启前请在 code/perspective.c 中标定相机矩阵；示例不能处理环岛与十字。';
  const chooser=document.createElement('select');chooser.setAttribute('aria-label','C 源文件');
  const editor=document.createElement('div');editor.className='lm-source';
  const actions=document.createElement('div');actions.className='lm-actions';
  const diagnostics=document.createElement('pre');diagnostics.setAttribute('aria-label','C 编译诊断');diagnostics.hidden=true;
  right.append(controlTitle,controlForm,warning,chooser,editor,actions,diagnostics);
  root.append(style,title,layout,status);

  let files=structuredClone(TEMPLATE),current='code/camera.c',disposed=false;
  const editorStates=new Map();
  const draftKey='gatecar-liumian-workspace-v1';
  const remember=()=>{const file=files.find(f=>f.path===current);if(file&&editorView)file.text=editorView.state.doc.toString();try{localStorage.setItem(draftKey,JSON.stringify(files));}catch{}};
  function validFiles(value){return Array.isArray(value)&&value.length>0&&value.length<=100&&value.every(f=>f&&typeof f.path==='string'&&typeof f.text==='string'&&/^[A-Za-z0-9_][A-Za-z0-9_./-]*\.(c|cpp|h|hpp)$/.test(f.path)&&!f.path.split('/').includes('..'));}
  try{const draft=JSON.parse(localStorage.getItem(draftKey));if(validFiles(draft))files=draft;}catch{}
  function selectFile(path){
    current=path;chooser.value=path;
    const state=editorStates.get(path)||EditorState.create({
      doc:files.find(f=>f.path===path)?.text||'',
      extensions:[basicSetup,cpp(),EditorState.tabSize.of(4),keymap.of([indentWithTab]),
        EditorView.contentAttributes.of({'aria-label':'流眄 C 源码'}),
        EditorView.updateListener.of(update=>{if(update.docChanged)remember();})]
    });
    if(editorView)editorView.setState(state);
    else editorView=new EditorView({state,parent:editor});
  }
  function refreshFiles(){chooser.replaceChildren(...files.map(file=>new Option(file.path,file.path)));selectFile(files.some(f=>f.path===current)?current:files[0].path);}
  refreshFiles();ctx.cleanup(()=>editorView.destroy());
  ctx.listen(chooser,'change',()=>{remember();editorStates.set(current,editorView.state);selectFile(chooser.value);});
  function action(parent,label,fn,primary=false){const button=document.createElement('button');button.type='button';button.textContent=label;if(primary)button.className='lm-build';ctx.listen(button,'click',async()=>{button.disabled=true;status.textContent='';try{await fn();}catch(e){if(!disposed&&e.name!=='AbortError'){status.textContent=e.message;diagnostics.hidden=false;diagnostics.textContent=e.message;}}finally{button.disabled=false;}});parent.append(button);return button;}
  function values(inputs){const result={};for(const [key,input] of Object.entries(inputs)){if(!input.checkValidity()||!Number.isFinite(Number(input.value))||input.value==='')throw Error('请检查参数：'+input.getAttribute('aria-label'));result[key]=Number(input.value);}return result;}
  async function lightChain(remove=false){if(remove)for(const spec of LIGHT_FIELDS)lightInputs[spec.key].value=spec.default;await build();status.textContent=remove?'已移除流眄光照并复位。':'光照已应用并复位；请重新运行仿真。';}
  action(lightActions,'应用光照并复位',()=>lightChain(),true);
  action(lightActions,'移除光照',()=>lightChain(true));
  action(lightActions,'恢复光照参数',()=>{for(const spec of LIGHT_FIELDS)lightInputs[spec.key].value=spec.default;status.textContent='参数已恢复；点击应用后生效。';});
  async function build(){
    const catalog=await ctx.get('/api/catalog');
    if((catalog.selected?.processors||[]).length)throw Error('当前宿主会在载入相机处理链时切回演示模式。请先在“服务与执行链”清空其他处理器，再编译流眄工作区；本插件不会自动清除你的处理链。');
    remember();const params={...values(controls),...values(lightInputs)};
    const header=Object.entries(params).map(([key,value])=>`#define GATECAR_PARAM_${key.toUpperCase()} ${value}`).join('\n')+'\n';
    const workspace=files.filter(f=>f.path!=='gatecar_plugin_parameters.h');workspace.push({path:'gatecar_plugin_parameters.h',text:header});
    const state=await ctx.command('load_controller',{language:'workspace',files:workspace});
    if(state.engine?.config?.mode!=='user_code')throw Error('宿主未进入用户代码模式，请检查控制器与处理链配置。');
    diagnostics.hidden=false;diagnostics.textContent=state.engine?.controller_diagnostics||'C 工作区编译成功。';
    status.textContent='C 算法已载入并复位；回到仿真点击开始，或在此单步检查图像。';
  }
  action(actions,'编译载入并复位',build,true);
  action(actions,'单步查看',async()=>{const state=await ctx.command('step');show(state);status.textContent=state.error||'已完成一个仿真步。';});
  const downloads=new Set();
  ctx.cleanup(()=>{for(const task of downloads){clearTimeout(task.timer);URL.revokeObjectURL(task.url);}downloads.clear();});
  function download(name,data){const url=URL.createObjectURL(new Blob([data],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();const task={url,timer:setTimeout(()=>{URL.revokeObjectURL(url);downloads.delete(task);},0)};downloads.add(task);}
  action(actions,'导出工作区',()=>{remember();download('liumian-workspace.json',JSON.stringify(files,null,2));});
  const upload=document.createElement('input');upload.type='file';upload.accept='.json';upload.hidden=true;upload.setAttribute('aria-label','导入流眄工作区');root.append(upload);
  action(actions,'导入工作区',()=>upload.click());
  ctx.listen(upload,'change',async()=>{try{if(!upload.files[0])return;if(upload.files[0].size>2*1024*1024)throw Error('工作区超过 2 MB');const parsed=JSON.parse(await upload.files[0].text());if(disposed||ctx.signal.aborted)return;if(!validFiles(parsed))throw Error('需要 [{path,text}] 格式的 C/C++ 工作区');files=parsed;editorStates.clear();refreshFiles();remember();status.textContent='工作区已导入；编译后生效。';}catch(e){if(!disposed)status.textContent=e.message;}finally{upload.value='';}});
  function bytes(text){return Uint8Array.from(atob(text),c=>c.charCodeAt(0));}
  function paint(canvas,pixels,width,height,rgb=false){if(pixels.length!==width*height*(rgb?3:1))return;canvas.width=width;canvas.height=height;const drawing=canvas.getContext('2d');const image=drawing.createImageData(width,height);for(let p=0;p<width*height;p++){image.data[p*4]=pixels[p*(rgb?3:1)];image.data[p*4+1]=pixels[p*(rgb?3:1)+(rgb?1:0)];image.data[p*4+2]=pixels[p*(rgb?3:1)+(rgb?2:0)];image.data[p*4+3]=255;}drawing.putImageData(image,0,0);}
  let lastFrameKey='',lastDebugImage=null;
  function show(state){
    if(disposed)return;
    const engine=state.engine||state,vision=engine.vision;
    if(vision?.raw||vision?.preview_raw){
      paint(raw,bytes(vision.raw||vision.preview_raw),vision.width,vision.height);
      const key=`${engine.drive_model}:${vision.frame_id}:${vision.capture_time_s}`;
      if(vision.debug?.image_rgb)lastDebugImage=vision.debug.image_rgb;
      else if(key!==lastFrameKey)lastDebugImage=null;
      lastFrameKey=key;
      if(lastDebugImage)paint(debug,bytes(lastDebugImage),vision.width,vision.height,true);
      else debug.getContext('2d').clearRect(0,0,debug.width,debug.height);
      metadata.textContent=`帧 ${vision.frame_id||0} · ${vision.width} × ${vision.height} · 采样 ${(vision.capture_time_s||0).toFixed(3)} s · 仿真 ${(state.time_s||0).toFixed(3)} s`;
    }else if(engine.camera_gray?.length===4800){
      paint(raw,engine.camera_gray,80,60);lastFrameKey='';lastDebugImage=null;
      debug.getContext('2d').clearRect(0,0,debug.width,debug.height);
      metadata.textContent='当前为 80 × 60 相机。编译载入 C 算法后使用 188 × 120 工作区。';
    }
  }
  ctx.subscribe('state',show);
  ctx.cleanup(()=>{disposed=true;root.classList.remove('liumian-panel');});
  show(await ctx.get('/api/state'));
}
