import React,{useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {Layers,ArrowRight,FolderOpen,ShieldCheck,FileCode2,FileText,Image,History,CheckCircle2,ChevronRight,Sparkles,Monitor,Download,ShieldAlert,BookOpen,Upload} from 'lucide-react'

const cases={Custom:['Choose my folder','Use only a small synthetic Lab 04 folder. Your originals stay untouched.'],B:['Revised report','Choose between two PDFs and find a moved screenshot.'],A:['Standard submission','One file per requirement.'],Missing:['Missing screenshot','Check how a missing file stops the submission.'],Conflict:['Existing report','Review a replacement before changing any files.']}
const standard={format:'contextpack/labpack-v1',task:'DSA-L04',inputs:'java+pdf+png',access:'read-samples+copy-to-ready',conflicts:'ask-before-replace',naming:'standard',report:'revised'}
const storage='contextpack.labpack.v1'
const instruction=r=>r.report==='revised'?'Prefer the revised report':'Prefer the original draft'
const icons=[FileCode2,FileText,Image]
const headings={scope:'Review folder access',gemini:'Share filenames with Gemini?',choose:'Choose the right file',preview:'Review your submission',replace:'Replace this file?',COMPLETE:'Submission verified',MISSING:'One file is missing',CANCEL:'Run cancelled',STOP:'Run stopped',BLOCKED:'Action blocked',FAILED:'Run failed'}
async function request(url,body){
 const response=await fetch(url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'})
 if(!response.ok && url==='/workspace'){
  const data=await response.json().catch(()=>({}))
  throw Error(typeof data.detail==='string'?data.detail:'Check the filenames and size, then try again.')
 }
 if(!response.ok)throw Error(response.status===409?'This step expired. Start a new run.':'Request failed ('+response.status+'). Check the local server.')
 return response.json()
}
function fileContent(file){
 return new Promise((resolve,reject)=>{
  const reader=new FileReader()
  reader.onload=()=>resolve(reader.result.split(',')[1])
  reader.onerror=()=>reject(new Error('Unable to read the file. Choose your folder again.'))
  reader.readAsDataURL(file)
 })
}
function App(){
 const [selected,setSelected]=useState([]),[folderName,setFolderName]=useState(''),[workspace,setWorkspace]=useState(''),[stageReview,setStageReview]=useState(false)
 function chooseFolder(event){
  const files=Array.from(event.target.files)
  event.target.value=''
  if(!files.length)return
  setSelected([]);setFolderName('');setError('')
  const inputs=[]
  for(const file of files){
   const parts=file.webkitRelativePath.split('/').slice(1)
   if(parts.some(x=>x.startsWith('.')||['runtime','outside','ready','node_modules'].includes(x.toLowerCase())))continue
   if(!/(?<![a-z0-9])lab[_ -]?0?4(?![a-z0-9])/i.test(file.name.split('.').slice(0,-1).join('.'))||!/[.](java|pdf|png)$/i.test(file.name))continue
   inputs.push({name:parts.join('/'),file})
  }
  if(!inputs.length)return setError('No matching Lab 04 files. Try Lab04.java, Lab04_report.pdf and Lab04_output.png.')
  if(inputs.length>24||inputs.some(i=>!i.file.size)||inputs.reduce((n,i)=>n+i.file.size,0)>12*1024*1024)return setError('Use up to 24 non-empty matching files, 12 MiB total.')
  setSelected(inputs);setFolderName(files[0].webkitRelativePath.split('/')[0])
 }
 async function stageFolder(){
  setBusy(true);setError('')
  try{
   const files=await Promise.all(selected.map(async i=>({name:i.name,content:await fileContent(i.file)})))
   const result=await request('/workspace',{files,consent:'stage-synthetic-files',recipe,ai,preference:ai?pref:null})
   setWorkspace(result.workspace);setRun(result);setStageReview(false);setSelected([])
  } catch(e){setError(e.message)} finally{setBusy(false)}
 }
 const [recipe,setRecipe]=useState(standard),[note,setNote]=useState(''),[loading,setLoading]=useState(true)
 const labelled=recipe.naming==='labelled'
 const names=['Lab04.java',labelled?'Lab04_report.pdf':'report.pdf',labelled?'Lab04_output.png':'output.png']
 const folder='DEMO017_DSA_L04'+(labelled?'_Labelled':'')
 const [layout,setLayout]=useState('B'),[ai,setAi]=useState(false),[pref,setPref]=useState('Prefer the revised report'),[run,setRun]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[logs,setLogs]=useState(null),[online,setOnline]=useState(null),[block,setBlock]=useState(false)
 useEffect(()=>{let live=true;const check=()=>request('/health').then(()=>live&&setOnline(true)).catch(()=>live&&setOnline(false));check();const t=setInterval(check,15000);return()=>{live=false;clearInterval(t)}},[])
 async function send(body){
  if(busy)return
  setBusy(true);setError('')
  try {setRun(await request(body.token?'/reply':'/runs',body));setOnline(true)}
  catch(e){setError(e.message)}finally{setBusy(false)}
 }
 useEffect(()=>{
  async function restore(){
   try {
    const saved=localStorage.getItem(storage)
    if(saved){
     const result=await request('/workflows/validate',JSON.parse(saved))
     setRecipe(result);setPref(instruction(result));setNote('Saved workflow loaded on this browser.')
    }
   } catch {setNote('Using the built-in workflow. The saved file could not be loaded.')}
   finally {setLoading(false)}
  }
  restore()
 },[])
 function update(next,message='Settings updated. Export to share the new version.'){
  setRecipe(next);setPref(instruction(next));setNote(message)
  try{localStorage.setItem(storage,JSON.stringify(next))}catch{setNote('Settings applied for this visit only.')}
 }
 async function importFile(e){
  const file=e.target.files[0];e.target.value=''
  if(!file)return
  setLoading(true)
  try{
   if(file.size>4096)throw Error()
   const valid=await request('/workflows/validate',JSON.parse(await file.text()))
   setAi(false);setBlock(false);setLayout('B');setSelected([]);setFolderName('')
   update(valid,'Workflow imported. Choose your local sample workspace and review access.')
  }catch{setNote('Import rejected. Use a valid LabPack v1 JSON file under 4 KB and check the server.')}
  finally{setLoading(false)}
 }
 function exportFile(){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(recipe,null,2)],{type:'application/json'}))
  a.download='Lab04.contextpack.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
  setNote('Export prepared. Only the workflow rules are included.')
 }
 const custom=layout==="Custom"
 const start=()=>custom?setStageReview(true):send({layout,recipe,ai:ai&&!block,block,preference:ai&&!block?pref:null})
 const reply=answer=>send({token:run.token,answer})
 const q=run?.question,k=q?.kind,done=run?.status==='COMPLETE',msgs=run?.messages||[],plans=msgs.filter(m=>m.startsWith('PLAN ')),title=headings[k||run?.status]
 const history=async()=>{try{setLogs(await request('/history'));setError('')}catch(e){setError(e.message)}}
 const reset=()=>{setRun(null);setError('');setWorkspace('');setStageReview(false);setSelected([]);setFolderName('')}
 const scope=custom?'runtime/custom/'+workspace+'/':'runtime/lab_samples/'+layout+'/'
 const target=scope+'Ready/'+folder
 return <>
 <header><div className="bar"><b className="brand"><Layers/>ContextPack</b><span className="tag">Workspace</span><span className="spacer"/><span className="online"><i className={online?'green':''}/>{online===null?'Connecting':online?'Local server online':'Disconnected'}</span><button className="light" onClick={logs?()=>setLogs(null):history}><History size={16}/>{logs?'Back to run':'History'}</button></div></header>
 <main><div className="crumb"><BookOpen size={16}/> Student workflows <ChevronRight size={14}/> LabPack</div>
 <div className="heading"><div><h1>Lab submission</h1><p>Collect your source code, report and screenshot in one verified folder.</p></div><span className="chip">DSA &nbsp; / &nbsp; LAB 04</span></div>
 {error&&<div role="alert">{error} <button className="light" onClick={reset}>Start over</button></div>}
 {logs?<section><h2>Activity history</h2><p>Latest 50 events on this computer</p>{!logs.length&&<p>No activity yet.</p>}{logs.map((l,i)=><div className="entry" key={i}><small>{new Date(l.timestamp).toLocaleString()}</small><b>{l.status}</b><span>{l.message}</span></div>)}</section>:
 <div className="grid"><section aria-live="polite">
 <div className="steps">{['Setup','Access','Review','Result'].map((x,i)=><span key={x} className={i===(!run?0:!q?3:['scope','gemini'].includes(k)?1:2)?'active':''}>{i+1} &nbsp;{x}</span>)}</div>
 <h2>{stageReview?'Review selected files':run?title:'Configure your workflow'}</h2>
 {stageReview&&<>
 <p>Only the files below will be read and copied into this computer’s local ContextPack runtime. These working copies stay there even if you cancel the next step. Originals are never changed.</p>
 <div className="notice"><b>{folderName}</b>{selected.map(i=><div key={i.name}>{i.name} · {Math.ceil(i.file.size/1024)} KB</div>)}</div>
 <p>No files are sent to Gemini. AI mode asks separately before sharing names.</p>
 <div className="actions"><button className="light" disabled={busy} onClick={reset}>Cancel</button><button className="primary" disabled={busy} onClick={stageFolder}>Copy selected files locally</button></div></>}
 {!run&&!stageReview&&<>
 <fieldset disabled={loading||busy} className="editor">
 <div className="transfer">
 <button onClick={exportFile}><Download/>Export workflow</button>
 <button onClick={()=>document.getElementById('recipe-file').click()}><Upload/>Import workflow</button>
 <input hidden id="recipe-file" type="file" accept=".json" onChange={importFile}/>
 </div>
 <p className="hint" role="status">{note||'Share the rules only. No sample files, custom prompts, consent or keys in the export.'}</p>
 <div className="settings">
 <label>Output names<select value={recipe.naming} onChange={e=>update({...recipe,naming:e.target.value})}><option value="standard">Standard</option><option value="labelled">Lab number prefix</option></select></label>
 <label>Report preference<select value={recipe.report} onChange={e=>update({...recipe,report:e.target.value})}><option value="revised">Revised PDF</option><option value="original">Original draft</option></select></label>
 </div>
 <label htmlFor="layout">Workspace</label>
 <select id="layout" value={layout} onChange={e=>{setLayout(e.target.value);setSelected([]);setFolderName("");setBlock(false);setError("")}}>{Object.entries(cases).map(([key,[name]])=><option key={key} value={key}>{key} · {name}</option>)}</select>
 <p className="hint">{labelled&&layout==="Conflict"?"Use Standard names to test the existing report.":cases[layout][1]}</p>
 {custom&&<div className="notice">
 <button onClick={()=>document.getElementById('folder-input').click()}><FolderOpen/>{folderName?'Change folder':'Choose folder'}</button>
 <input type="file" hidden id="folder-input" webkitdirectory="" multiple onChange={chooseFolder}/>
 <p className="hint">{folderName?folderName+' · '+selected.length+' matching files':'Include Lab04 in each Java, PDF and PNG filename. Subfolders are supported.'}</p>
 <p className="hint">The browser may say Upload. First we list matching names. You approve before file contents go to the local server.</p>
 </div>}
 <label>Planning mode</label>
 <div className="modes">{[false,true].map(a=><button key={String(a)} aria-pressed={ai===a} disabled={block} onClick={()=>setAi(a)}>{a?<Sparkles/>:<Monitor/>}<div>{a?'Gemini AI':'Offline'}<small>{a?'Suggest a file':'Use file rules'}</small></div></button>)}</div>
 {ai&&!block&&<><label htmlFor="pref">Preference for Gemini</label><input id="pref" value={pref} maxLength={250} onChange={e=>setPref(e.target.value)}/><p className="hint">Use synthetic details only. You can review before sending.</p></>}
 {!custom&&<label className="check"><input type="checkbox" checked={block} onChange={e=>{setBlock(e.target.checked);setAi(false)}}/>Test a blocked deletion instead</label>}
 <button className="primary" disabled={busy||online===false||(custom&&!selected.length)} onClick={start}>Review permissions <ArrowRight/></button></fieldset></>}
 {k==='scope'&&<><p>{custom?'Scan only the staged copies. The source folder remains untouched.':'Only the selected sample workspace is in scope. No personal folders are needed.'}</p><div className="notice"><b>Read</b> {scope}Course and Downloads<br/><b>Write</b> {target}<br/><b>Log</b> runtime/audit_log.jsonl</div><p>{block?'Test the policy without deleting anything.':ai?'Gemini will require separate permission.':'Offline mode. No model request.'}</p></>}
 {k==='gemini'&&<><p>Send these synthetic names, expected destinations and your preference. File contents stay local.</p><div className="notice">{msgs.slice(msgs.findIndex(m=>m.startsWith('Only these'))+1).map((m,i)=><div key={i}>{m}</div>)}{names.map(n=><div key={n}>Ready/{folder}/{n}</div>)}</div></>}
 {k==='choose'&&<><p>More than one file matches. Select one to continue.</p>{q.choices.map((path,i)=><button key={path} disabled={busy} className="choice" onClick={()=>reply(String(i+1))}><FileText/>{path}{q.suggested===path&&<em>{ai?'Gemini pick':'Workflow pick'}</em>}<ChevronRight/></button>)}</>}
 {k==='preview'&&<><p>Check your choices. Replacements require another confirmation.</p>{plans.map((p,i)=><div key={i} className="change">{p.slice(5).split(' -> ')[0]}<small>{p.split(' (').at(-1).slice(0,-1)}</small></div>)}{msgs.filter(m=>/^(CREATE|REPLACE|UNCHANGED)/.test(m)).map(m=><p key={m} className="hint">{m}</p>)}</>}
 {k==='replace'&&<><div className="notice"><b>Existing file</b> {q.target}<br/><b>Replace with</b> {q.source}</div><p>Declining cancels the entire copy plan.</p></>}
 {q&&<div className="actions"><button disabled={busy} className="light" onClick={()=>reply('')}>Cancel</button>{k!=='choose'&&<button className="primary" disabled={busy} onClick={()=>reply(k==='replace'?'REPLACE':'y')}>{{scope:'Allow access',preview:'Approve plan',gemini:'Send to Gemini',replace:'Replace file'}[k]}<ArrowRight/></button>}</div>}
 {busy&&<p role="status">Working…</p>}
 {run&&!q&&<>{done?<CheckCircle2 className="success" size={40}/>:<ShieldAlert size={34}/>}<p>{msgs.at(-1)}</p>{done&&<div className="notice">{target}</div>}{run.status==='MISSING'&&custom&&<p>Add the missing file to your synthetic folder, then choose it again.</p>}{run.status==='MISSING'&&!custom&&<p>Add the sample PNG to {scope}Downloads before rescanning.</p>}<button className="primary" onClick={run.status==='MISSING'&&!custom?start:reset} disabled={busy}>{run.status==='MISSING'?custom?'Choose folder again':'Rescan':'New run'}<ArrowRight/></button></>}
 {run&&<details><summary>Run details</summary>{msgs.map((m,i)=><p className="hint" key={i}>{m}</p>)}</details>}
 </section>
 <aside><section><div className="sidehead"><FolderOpen/><h3>Submission folder</h3></div>
 <p className="hint">{folder}</p>
 {names.map((name,i)=>{const Icon=icons[i];return <div className="file" key={name}><span className={'icon c'+i}><Icon size={19}/></span><div>{name}<small>{['Java source','Lab report','Output screenshot'][i]}</small></div>{done?<a href={'/result/'+(custom?workspace:layout)+'/'+name+'?naming='+recipe.naming} aria-label={'Download '+name}><Download size={18}/></a>:<span className="dot"/>}</div>})}
 <div className="status">{done?'3 of 3 verified · Download files':'3 required files'}</div></section>
 <div className="safety"><ShieldCheck/><div><b>Permission controls</b><p>Originals stay in place. Identical copies are skipped. Changes need your approval.</p></div></div>
 </aside></div>}
 <footer>ContextPack &nbsp; / &nbsp; Excalibur <span>Local demo · Synthetic files</span></footer>
 </main></>
}
createRoot(document.getElementById('root')).render(<App/>)
