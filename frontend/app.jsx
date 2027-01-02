import React, { useState, useEffect, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Layers, ArrowRight, FolderOpen, ShieldCheck, FileCode2, FileText, Image,
  History, CheckCircle2, ChevronRight, Sparkles, Monitor, Download,
  ShieldAlert, BookOpen, Upload, Mic, MicOff, Volume2, Package, Mail, Languages
} from 'lucide-react'

const cases = {
  Custom: ['Choose my folder', 'Use only a small synthetic Lab 04 folder. Your originals stay untouched.'],
  B: ['Revised report', 'Choose between two PDFs and find a moved screenshot.'],
  A: ['Standard submission', 'One file per requirement.'],
  Missing: ['Missing screenshot', 'Check how a missing file stops the submission.'],
  Conflict: ['Existing report', 'Review a replacement before changing any files.'],
}

const standard = {
  format: 'contextpack/labpack-v1',
  task: 'DSA-L04',
  inputs: 'java+pdf+png',
  access: 'read-samples+copy-to-ready',
  conflicts: 'ask-before-replace',
  naming: 'standard',
  report: 'revised',
}

const storage = 'contextpack.labpack.v1'
const langStorage = 'contextpack.labpack.lang'
const instruction = r => r.report === 'revised' ? 'Prefer the revised report' : 'Prefer the original draft'
const icons = [FileCode2, FileText, Image]

const i18n = {
  en: {
    subtitle: 'Collect your source code, report and screenshot in one verified folder.',
    title: 'Lab submission',
    crumb: 'Student workflows',
    history: 'History',
    backToRun: 'Back to run',
    steps: ['Setup', 'Access', 'Review', 'Result'],
    configure: 'Configure your workflow',
    reviewSelected: 'Review selected files',
    exportWf: 'Export workflow',
    importWf: 'Import workflow',
    outputNames: 'Output names',
    standardName: 'Standard',
    labelledName: 'Lab number prefix',
    reportPref: 'Report preference',
    revisedPdf: 'Revised PDF',
    originalDraft: 'Original draft',
    workspace: 'Workspace',
    planningMode: 'Planning mode',
    offline: 'Offline',
    offlineSub: 'Use file rules',
    gemini: 'Gemini AI',
    geminiSub: 'Suggest a file',
    prefLabel: 'Preference for Gemini (type or speak)',
    chainLabel: 'Chain Workflow 2: create ZIP, summary & draft email (.eml)',
    blockLabel: 'Test a blocked deletion instead',
    reviewPerms: 'Review permissions',
    cancel: 'Cancel',
    skip: 'Skip',
    allowAccess: 'Allow access',
    approvePlan: 'Approve plan',
    sendGemini: 'Send to Gemini',
    replaceFile: 'Replace file',
    runChain: 'Create ZIP & email draft',
    newRun: 'New run',
    rescan: 'Rescan',
    chooseAgain: 'Choose folder again',
    speak: 'Listen',
    speaking: 'Playing…',
    recording: 'Stop',
    mic: 'Speak',
    subFolder: 'Submission folder',
    packTitle: 'Packaged outputs (Workflow 2)',
    permBoxTitle: 'Permission controls',
    permBoxBody: 'Originals stay in place. Identical copies are skipped. Changes and chained packaging need your approval.',
    headings: {
      scope: 'Review folder access',
      gemini: 'Share filenames with Gemini?',
      choose: 'Choose the right file',
      preview: 'Review your submission',
      replace: 'Replace this file?',
      chain: 'Chain Workflow 2: Package & Draft Email?',
      COMPLETE: 'Submission verified',
      MISSING: 'One file is missing',
      CANCEL: 'Run cancelled',
      STOP: 'Run stopped',
      BLOCKED: 'Action blocked',
      FAILED: 'Run failed',
    },
    chainDesc: 'Files are verified. Approve this second workflow to create a verified ZIP archive, summary TXT, and an unsent local .eml email draft.',
    scopeNote: 'Nothing is deleted. Each replacement and chained step asks separately.',
    geminiNote: 'Send these synthetic names, expected destinations and your preference. File contents stay local.',
    chooseNote: 'More than one file matches. Select one to continue.',
    previewNote: 'Check your choices. Replacements require another confirmation.',
    replaceNote: 'Declining cancels the entire copy plan.',
    working: 'Working…',
  },
  hi: {
    subtitle: 'अपना कोड, रिपोर्ट और स्क्रीनशॉट एक सत्यापित फ़ोल्डर में सुरक्षित इकट्ठा करें।',
    title: 'लैब सबमिशन',
    crumb: 'छात्र वर्कफ़्लो',
    history: 'इतिहास',
    backToRun: 'वापस जाएँ',
    steps: ['सेटअप', 'अनुमति', 'समीक्षा', 'परिणाम'],
    configure: 'अपना वर्कफ़्लो सेट करें',
    reviewSelected: 'चुनी गई फ़ाइलों की समीक्षा करें',
    exportWf: 'वर्कफ़्लो एक्सपोर्ट',
    importWf: 'वर्कफ़्लो इम्पोर्ट',
    outputNames: 'आउटपुट नाम',
    standardName: 'स्टैंडर्ड',
    labelledName: 'लैब नंबर के साथ',
    reportPref: 'रिपोर्ट प्राथमिकता',
    revisedPdf: 'संशोधित PDF',
    originalDraft: 'मूल ड्राफ्ट',
    workspace: 'वर्कस्पेस',
    planningMode: 'प्लानिंग मोड',
    offline: 'ऑफ़लाइन',
    offlineSub: 'फ़ाइल नियमों से',
    gemini: 'Gemini AI',
    geminiSub: 'सुझाव लें',
    prefLabel: 'Gemini के लिए प्राथमिकता (लिखें या बोलें)',
    chainLabel: 'दूसरा वर्कफ़्लो जोड़ें: ZIP, सारांश और ईमेल ड्राफ्ट (.eml) बनाएँ',
    blockLabel: 'ब्लॉक की गई डिलीट कार्रवाई टेस्ट करें',
    reviewPerms: 'अनुमतियाँ देखें',
    cancel: 'रद्द करें',
    skip: 'छोड़ें',
    allowAccess: 'अनुमति दें',
    approvePlan: 'प्लान मंजूर करें',
    sendGemini: 'Gemini को भेजें',
    replaceFile: 'फ़ाइल बदलें',
    runChain: 'ZIP और ईमेल ड्राफ्ट बनाएँ',
    newRun: 'नया रन',
    rescan: 'फिर से स्कैन करें',
    chooseAgain: 'फ़ोल्डर फिर चुनें',
    speak: 'सुनें',
    speaking: 'चल रहा है…',
    recording: 'रोकें',
    mic: 'बोलें',
    subFolder: 'सबमिशन फ़ोल्डर',
    packTitle: 'पैकेज की गई फ़ाइलें (वर्कफ़्लो 2)',
    permBoxTitle: 'सुरक्षा नियंत्रण',
    permBoxBody: 'मूल फ़ाइलें सुरक्षित रहती हैं। हर बदलाव और अगले वर्कफ़्लो के लिए आपकी अनुमति ज़रूरी है।',
    headings: {
      scope: 'फ़ोल्डर एक्सेस की समीक्षा करें',
      gemini: 'फ़ाइल नाम Gemini को भेजें?',
      choose: 'सही फ़ाइल चुनें',
      preview: 'अपना सबमिशन जाँचें',
      replace: 'क्या यह फ़ाइल बदलें?',
      chain: 'अगला वर्कफ़्लो: ZIP और ईमेल ड्राफ्ट बनाएँ?',
      COMPLETE: 'सबमिशन सत्यापित हो गया',
      MISSING: 'एक फ़ाइल गायब है',
      CANCEL: 'रन रद्द हुआ',
      STOP: 'रन रुका',
      BLOCKED: 'कार्रवाई ब्लॉक हुई',
      FAILED: 'रन विफल हुआ',
    },
    chainDesc: 'फ़ाइलें सत्यापित हो गईं। ZIP आर्काइव, सारांश TXT और लोकल .eml ईमेल ड्राफ्ट बनाने की अनुमति दें (ईमेल स्वतः नहीं भेजा जाएगा)।',
    scopeNote: 'कोई फ़ाइल डिलीट नहीं होगी। बदलाव और अगले वर्कफ़्लो के लिए अलग अनुमति ली जाएगी।',
    geminiNote: 'केवल ये नाम और आपकी प्राथमिकता भेजी जाएगी। फ़ाइल सामग्री लोकल रहेगी।',
    chooseNote: 'एक से अधिक फ़ाइलें मिलीं। आगे बढ़ने के लिए एक चुनें।',
    previewNote: 'अपनी पसंद जाँचें। पुरानी फ़ाइल बदलने के लिए अलग पुष्टि लगेगी।',
    replaceNote: 'अस्वीकार करने पर पूरा कॉपी प्लान रद्द हो जाएगा।',
    working: 'काम हो रहा है…',
  },
}

async function request(url, body) {
  const response = await fetch(
    url,
    body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : { cache: 'no-store' }
  )
  if (!response.ok && (url === '/workspace' || url.startsWith('/voice/'))) {
    const data = await response.json().catch(() => ({}))
    throw Error(typeof data.detail === 'string' ? data.detail : 'Request failed. Try again.')
  }
  if (!response.ok) {
    throw Error(response.status === 409 ? 'This step expired. Start a new run.' : 'Request failed (' + response.status + '). Check the local server.')
  }
  return response.json()
}

function fileContent(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result.split(',')[1])
    reader.onerror = () => reject(new Error('Unable to read the file. Choose your folder again.'))
    reader.readAsDataURL(file)
  })
}

import { wav16k, sectionText, readAloud } from './speech.js'

function App() {
  const [lang, setLang] = useState(() => {
    try { return localStorage.getItem(langStorage) === 'hi' ? 'hi' : 'en' } catch { return 'en' }
  })
  const t = i18n[lang]
  const toggleLang = () => {
    const next = lang === 'en' ? 'hi' : 'en'
    setLang(next)
    try { localStorage.setItem(langStorage, next) } catch { }
  }

  const [selected, setSelected] = useState([])
  const [folderName, setFolderName] = useState('')
  const [workspace, setWorkspace] = useState('')
  const [stageReview, setStageReview] = useState(false)
  const [chain, setChain] = useState(true)
  const [sarvamReady, setSarvamReady] = useState(false)
  const [recording, setRecording] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const [voiceNote, setVoiceNote] = useState('')
  const recorderRef = useRef(null)
  const sectionRef = useRef(null)
  const prefRef = useRef(null)
  const [transcribing, setTranscribing] = useState(false)
  const [browserMic, setBrowserMic] = useState(false)
  const voiceBusy = recording || transcribing
  const useSarvam = sarvamReady && !browserMic
  const audioRef = useRef(null)

  const [recipe, setRecipe] = useState(standard)
  const [note, setNote] = useState('')
  const [loading, setLoading] = useState(true)
  const labelled = recipe.naming === 'labelled'
  const names = ['Lab04.java', labelled ? 'Lab04_report.pdf' : 'report.pdf', labelled ? 'Lab04_output.png' : 'output.png']
  const folder = 'DEMO017_DSA_L04' + (labelled ? '_Labelled' : '')
  const zipName = folder + '.zip'
  const [layout, setLayout] = useState('B')
  const [ai, setAi] = useState(false)
  const [pref, setPref] = useState('Prefer the revised report')
  const [run, setRun] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [logs, setLogs] = useState(null)
  const [online, setOnline] = useState(null)
  const [block, setBlock] = useState(false)

  useEffect(() => {
    let live = true
    const check = () => request('/health').then(() => live && setOnline(true)).catch(() => live && setOnline(false))
    check()
    request('/voice/status').then(s => live && setSarvamReady(Boolean(s.sarvam_configured))).catch(() => { })
    const timer = setInterval(check, 15000)
    return () => { live = false; clearInterval(timer) }
  }, [])

  useEffect(() => {
    async function restore() {
      try {
        const saved = localStorage.getItem(storage)
        if (saved) {
          const result = await request('/workflows/validate', JSON.parse(saved))
          setRecipe(result); setPref(instruction(result)); setNote('Saved workflow loaded on this browser.')
        }
      } catch {
        setNote('Using the built-in workflow. The saved file could not be loaded.')
      } finally {
        setLoading(false)
      }
    }
    restore()
  }, [])

  function chooseFolder(event) {
    const files = Array.from(event.target.files)
    event.target.value = ''
    if (!files.length) return
    setSelected([]); setFolderName(''); setError('')
    const inputs = []
    for (const file of files) {
      const parts = file.webkitRelativePath.split('/').slice(1)
      if (parts.some(x => x.startsWith('.') || ['runtime', 'outside', 'ready', 'node_modules'].includes(x.toLowerCase()))) continue
      if (!/(?<![a-z0-9])lab[_ -]?0?4(?![a-z0-9])/i.test(file.name.split('.').slice(0, -1).join('.')) || !/[.](java|pdf|png)$/i.test(file.name)) continue
      inputs.push({ name: parts.join('/'), file })
    }
    if (!inputs.length) return setError('No matching Lab 04 files. Try Lab04.java, Lab04_report.pdf and Lab04_output.png.')
    if (inputs.length > 24 || inputs.some(i => !i.file.size) || inputs.reduce((n, i) => n + i.file.size, 0) > 12 * 1024 * 1024) {
      return setError('Use up to 24 non-empty matching files, 12 MiB total.')
    }
    setSelected(inputs); setFolderName(files[0].webkitRelativePath.split('/')[0])
  }

  async function stageFolder() {
    setBusy(true); setError('')
    try {
      const files = await Promise.all(selected.map(async i => ({ name: i.name, content: await fileContent(i.file) })))
      const result = await request('/workspace', {
        files, consent: 'stage-synthetic-files', recipe, ai, preference: ai ? pref : null, chain, lang,
      })
      setWorkspace(result.workspace); setRun(result); setStageReview(false); setSelected([])
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  async function send(body) {
    if (busy) return
    setBusy(true); setError('')
    try { setRun(await request(body.token ? '/reply' : '/runs', body)); setOnline(true) }
    catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  function update(next, message = 'Settings updated. Export to share the new version.') {
    setRecipe(next)
    if (next.report !== recipe.report || message.startsWith("Workflow imported")) setPref(instruction(next))
    setNote(message)
    try { localStorage.setItem(storage, JSON.stringify(next)) } catch { setNote('Settings applied for this visit only.') }
  }

  async function importFile(e) {
    const file = e.target.files[0]; e.target.value = ''
    if (!file) return
    setLoading(true)
    try {
      if (file.size > 4096) throw Error()
      const valid = await request('/workflows/validate', JSON.parse(await file.text()))
      setAi(false); setBlock(false); setLayout('B'); setSelected([]); setFolderName('')
      update(valid, 'Workflow imported. Choose your local sample workspace and review access.')
    } catch { setNote('Import rejected. Use a valid LabPack v1 JSON file under 4 KB and check the server.') }
    finally { setLoading(false) }
  }

  function exportFile() {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([JSON.stringify(recipe, null, 2)], { type: 'application/json' }))
    a.download = 'Lab04.contextpack.json'; a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1500)
    setNote('Export prepared. Only the workflow rules are included.')
  }

  function acceptTranscript(value) {
    const text = value?.trim()
    if (!text) return setVoiceNote('No speech detected. Try again or type your preference.')
    setPref(text)
    setVoiceNote(text.length > 250 ? 'Shorten your preference to 250 characters.' : 'Preference filled. Review the text below.')
    requestAnimationFrame(() => { prefRef.current?.focus(); prefRef.current?.setSelectionRange(0,0) })
  }

  async function toggleMic() {
    if (recording) { recorderRef.current?.stop(); return }
    setVoiceNote('')
    if (!useSarvam) {
      const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition
      if (!Recognition) return setVoiceNote('Browser dictation unavailable. Type your preference or use Windows + H.')
      const rec = new Recognition()
      rec.lang = lang === 'hi' ? 'hi-IN' : 'en-IN'
      rec.onresult = ev => acceptTranscript(ev.results[0]?.[0]?.transcript)
      rec.onerror = ev => setVoiceNote('Browser dictation: ' + ev.error + '. Try typing or Windows + H.')
      rec.onend = () => setRecording(false)
      recorderRef.current = rec
      try { rec.start(); setRecording(true) } catch (e) { setVoiceNote(e.message) }
      return
    }
    let stream
    setTranscribing(true)
    try {
      stream = await navigator.mediaDevices.getUserMedia({audio:true})
      const recorder = new MediaRecorder(stream)
      const chunks = []
      recorder.ondataavailable = ev => { if (ev.data.size) chunks.push(ev.data) }
      recorder.onstop = async () => {
        clearTimeout(timer)
        stream.getTracks().forEach(track=>track.stop())
        setRecording(false)
        setTranscribing(true)
        setVoiceNote('Transcribing…')
        try {
          const form = new FormData()
          form.append('file', await wav16k(new Blob(chunks, {type:recorder.mimeType})), 'recording.wav')
          form.append('lang', lang)
          const res = await fetch('/voice/stt',{method:'POST',body:form})
          const data = await res.json()
          if (!res.ok) throw Error(data.detail || 'Speech service unavailable.')
          acceptTranscript(data.transcript)
        } catch (e) {
          setVoiceNote(e.message + ' Switch to Browser microphone and speak again, or type your preference.')
        } finally { setTranscribing(false) }
      }
      recorderRef.current = recorder
      recorder.start()
      const timer = setTimeout(()=>{ if (recorder.state === 'recording') recorder.stop() }, 25000)
      setRecording(true)
    } catch (e) {
      stream?.getTracks().forEach(track=>track.stop())
      setVoiceNote('Microphone unavailable. Check site permissions or type your preference.')
    } finally { setTranscribing(false) }
  }

  function stopReading() {
    audioRef.current?.abort()
    setSpeaking(false)
  }

  useEffect(() => { stopReading() }, [run, logs, stageReview, lang])
  async function listen() {
    if (speaking) return stopReading()
    const text = sectionText(sectionRef.current)
    if (sarvamReady && !window.confirm(lang === 'hi'
      ? 'इस चरण का पाठ, फ़ाइल नाम और प्राथमिकताएँ Sarvam AI को भेजें?'
      : 'Read this step using Sarvam AI? Visible text, including filenames and preferences, will be sent.')) return
    const controller = new AbortController()
    audioRef.current = controller
    setSpeaking(true)
    setVoiceNote('')
    try {
      await readAloud(text,lang,sarvamReady,controller.signal,()=>setVoiceNote('Using browser speech instead.'))
    } catch (e) { if (!controller.signal.aborted) setVoiceNote(e.message) }
    finally { if (audioRef.current === controller) setSpeaking(false) }
  }

  const custom = layout === 'Custom'
  const start = () => custom
    ? setStageReview(true)
    : send({ layout, recipe, ai: ai && !block, block, preference: ai && !block ? pref : null, chain: chain && !block, lang })
  const reply = answer => send({ token: run.token, answer })
  const q = run?.question
  const k = q?.kind
  const done = run?.status === 'COMPLETE'
  const msgs = run?.messages || []
  const plans = msgs.filter(m => m.startsWith('PLAN '))
  const packaged = done && msgs.some(m => m.startsWith('PACKAGED '))
  const title = q?.archive
    ? (lang === 'hi' ? 'पुराना पैकेज सुरक्षित रखें?' : 'Archive the previous package?')
    : t.headings[k || run?.status] || ''
  const history = async () => { try { setLogs(await request('/history')); setError('') } catch (e) { setError(e.message) } }
  const reset = () => { setRun(null); setError(''); setWorkspace(''); setStageReview(false); setSelected([]); setFolderName(''); setVoiceNote('') }
  const scope = custom ? 'runtime/custom/' + workspace + '/' : 'runtime/lab_samples/' + layout + '/'
  const target = scope + 'Ready/' + folder
  const wsKey = custom ? workspace : layout
  const resultUrl = fname => '/result/' + wsKey + '/' + fname + '?naming=' + recipe.naming
  const activeStep = !run ? 0 : !q ? 3 : ['scope', 'gemini'].includes(k) ? 1 : 2
  const gmail = 'https://mail.google.com/mail/?' + new URLSearchParams({
    view:'cm', fs:'1', su: (lang === 'hi' ? 'सबमिशन: ' : 'Submission: ') + folder,
    body: (lang === 'hi' ? 'नमस्ते,\n\nमेरे असाइनमेंट की फ़ाइलें' : 'Hello,\n\nMy lab submission') +
      ' (' + zipName + ')\n' + names.join('\n') + (lang === 'hi' ? '\n\nधन्यवाद' : '\n\nBest regards,')
  })

  return <>
    <header>
      <div className="bar">
        <b className="brand"><Layers />ContextPack</b>
        <span className="tag">Workspace</span>
        <span className="spacer" />
        <button className="light langbtn" onClick={toggleLang} aria-label="Toggle language">
          <Languages size={16} />{lang === 'en' ? 'हिंदी' : 'EN'}
        </button>
        <span className="online">
          <i className={online ? 'green' : ''} />
          {online === null ? 'Connecting' : online ? (sarvamReady ? 'Online + Sarvam' : 'Server online') : 'Disconnected'}
        </span>
        <button className="light" onClick={logs ? () => setLogs(null) : history}>
          <History size={16} />{logs ? t.backToRun : t.history}
        </button>
      </div>
    </header>

    <main>
      <div className="crumb"><BookOpen size={16} /> {t.crumb} <ChevronRight size={14} /> LabPack</div>
      <div className="heading">
        <div>
          <h1>{t.title}</h1>
          <p>{t.subtitle}</p>
        </div>
        <span className="chip">DSA &nbsp; / &nbsp; LAB 04</span>
      </div>

      {error && <div role="alert">{error} <button className="light" onClick={reset}>Start over</button></div>}

      {logs ? (
        <section>
          <h2>{t.history}</h2>
          <p>Latest 50 events on this computer</p>
          {!logs.length && <p>No activity yet.</p>}
          {logs.map((l, i) => (
            <div className="entry" key={i}>
              <small>{new Date(l.timestamp).toLocaleString()}</small>
              <b>{l.status}</b>
              <span>{l.message}</span>
            </div>
          ))}
        </section>
      ) : (
        <div className="grid">
          <section ref={sectionRef} aria-live="polite">
            <div className="steps">
              {t.steps.map((x, i) => (
                <span key={x} className={i === activeStep ? 'active' : ''}>{i + 1} &nbsp;{x}</span>
              ))}
            </div>

            <div className="sidehead" style={{ justifyContent: 'space-between', marginBottom: 12 }}>
              <h2 style={{ marginBottom: 0 }}>{stageReview ? t.reviewSelected : run ? title : t.configure}</h2>
              <button data-silent="true" className="light" disabled={voiceBusy} onClick={listen}>
                <Volume2 size={16} />{speaking ? t.recording : t.speak}
              </button>
            </div>

            {voiceNote && <p data-silent="true" role="status" className="hint" style={{ color: '#2450ce', marginBottom: 8 }}>{voiceNote}</p>}

            {stageReview && <>
              <p>Only the files below will be read and copied into this computer’s local ContextPack runtime. Originals are never changed.</p>
              <div className="notice">
                <b>{folderName}</b>
                {selected.map(i => <div key={i.name}>{i.name} · {Math.ceil(i.file.size / 1024)} KB</div>)}
              </div>
              <p>No files are sent to Gemini. AI mode asks separately before sharing names.</p>
              <div className="actions">
                <button className="light" disabled={busy} onClick={reset}>{t.cancel}</button>
                <button className="primary" disabled={busy} onClick={stageFolder}>Copy selected files locally</button>
              </div>
            </>}

            {!run && !stageReview && (
              <fieldset disabled={loading || busy} className="editor">
                <div className="transfer">
                  <button onClick={exportFile}><Download />{t.exportWf}</button>
                  <button onClick={() => document.getElementById('recipe-file').click()}><Upload />{t.importWf}</button>
                  <input hidden id="recipe-file" type="file" accept=".json" onChange={importFile} />
                </div>
                <p className="hint" role="status">{note || 'Share the rules only. No sample files, custom prompts, consent or keys in the export.'}</p>

                <div className="settings">
                  <label>{t.outputNames}
                    <select value={recipe.naming} onChange={e => update({ ...recipe, naming: e.target.value })}>
                      <option value="standard">{t.standardName}</option>
                      <option value="labelled">{t.labelledName}</option>
                    </select>
                  </label>
                  <label>{t.reportPref}
                    <select value={recipe.report} onChange={e => update({ ...recipe, report: e.target.value })}>
                      <option value="revised">{t.revisedPdf}</option>
                      <option value="original">{t.originalDraft}</option>
                    </select>
                  </label>
                </div>

                <label htmlFor="layout">{t.workspace}</label>
                <select id="layout" value={layout} onChange={e => { setLayout(e.target.value); setSelected([]); setFolderName(''); setBlock(false); setError('') }}>
                  {Object.entries(cases).map(([key, [name]]) => <option key={key} value={key}>{key} · {name}</option>)}
                </select>
                <p className="hint">{labelled && layout === 'Conflict' ? 'Use Standard names to test the existing report.' : cases[layout][1]}</p>

                {custom && (
                  <div className="notice">
                    <button onClick={() => document.getElementById('folder-input').click()}>
                      <FolderOpen />{folderName ? 'Change folder' : 'Choose folder'}
                    </button>
                    <input type="file" hidden id="folder-input" webkitdirectory="" multiple onChange={chooseFolder} />
                    <p className="hint">{folderName ? folderName + ' · ' + selected.length + ' matching files' : 'Include Lab04 in each Java, PDF and PNG filename. Subfolders are supported.'}</p>
                  </div>
                )}

                <label>{t.planningMode}</label>
                <div className="modes">
                  {[false, true].map(a => (
                    <button key={String(a)} aria-pressed={ai === a} disabled={block} onClick={() => setAi(a)}>
                      {a ? <Sparkles /> : <Monitor />}
                      <div>{a ? t.gemini : t.offline}<small>{a ? t.geminiSub : t.offlineSub}</small></div>
                    </button>
                  ))}
                </div>

                {ai && !block && <>
                  <label htmlFor="pref">{t.prefLabel}</label>
                  <div className="voice-row">
                    <textarea ref={prefRef} id="pref" rows={3} autoComplete="off" readOnly={voiceBusy} value={pref} maxLength={250} onChange={e => setPref(e.target.value)} />
                    <button type="button" disabled={transcribing || speaking} className={'light mic-btn' + (recording ? ' rec' : '')} onClick={toggleMic}>
                      {recording ? <MicOff size={16} /> : <Mic size={16} />}
                      {recording ? t.recording : t.mic}
                    </button>
                  </div>
                  <small>{pref.length}/250</small>
                  {sarvamReady && <label className="check"><input type="checkbox" disabled={voiceBusy} checked={browserMic} onChange={e=>setBrowserMic(e.target.checked)} />Browser microphone</label>}
                  <p className="hint">{useSarvam ? 'Speak sends recorded audio to Sarvam AI for transcription. Click again to stop.' : 'Speech recognition may send audio to your browser provider.'}</p>
                </>}

                {!block && (
                  <label className="check">
                    <input type="checkbox" checked={chain} onChange={e => setChain(e.target.checked)} />
                    {t.chainLabel}
                  </label>
                )}

                {!custom && (
                  <label className="check">
                    <input type="checkbox" checked={block} onChange={e => { setBlock(e.target.checked); setAi(false) }} />
                    {t.blockLabel}
                  </label>
                )}

                <button className="primary" disabled={busy || voiceBusy || (ai && pref.length > 250) || online === false || (custom && !selected.length)} onClick={start}>
                  {t.reviewPerms} <ArrowRight />
                </button>
              </fieldset>
            )}

            {k === 'scope' && <>
              <p>{custom ? 'Scan only the staged copies. The source folder remains untouched.' : 'Only the selected sample workspace is in scope. No personal folders are needed.'}</p>
              <div className="notice">
                <b>Read</b> {scope}Course and Downloads<br />
                <b>Write</b> {target}<br />
                <b>Log</b> runtime/audit_log.jsonl
              </div>
              <p className="hint">{lang === 'hi' ? 'अनुमति मिलने पर पुराने पैकेज PreviousPackages में रखे जाएँगे।' : 'With your approval, outdated packages move to PreviousPackages before files change.'}</p>
              <p>{block ? 'Test the policy without deleting anything.' : ai ? 'Gemini will require separate permission.' : t.scopeNote}</p>
            </>}

            {k === 'gemini' && <>
              <p>{t.geminiNote}</p>
              <div className="notice">
                {msgs.slice(msgs.findIndex(m => m.startsWith('Only these')) + 1).map((m, i) => <div key={i}>{m}</div>)}
                {names.map(n => <div key={n}>Ready/{folder}/{n}</div>)}
              </div>
            </>}

            {k === 'choose' && <>
              <p>{t.chooseNote}</p>
              {q.choices.map((path, i) => (
                <button key={path} disabled={busy} className="choice" onClick={() => reply(String(i + 1))}>
                  <FileText />{path}
                  {q.suggested === path && <em>{ai ? 'Gemini pick' : 'Workflow pick'}</em>}
                  <ChevronRight />
                </button>
              ))}
            </>}

            {k === 'preview' && <>
              <p>{t.previewNote}</p>
              {plans.map((p, i) => (
                <div key={i} className="change">
                  {p.slice(5).split(' -> ')[0]}
                  <small>{p.split(' (').at(-1).slice(0, -1)}</small>
                </div>
              ))}
              {msgs.filter(m => /^(CREATE|REPLACE|UNCHANGED)/.test(m)).map(m => <p key={m} className="hint">{m}</p>)}
            </>}

            {k === 'replace' && <>
              <div className="notice">
                <b>Existing file</b> {q.target}<br />
                <b>{q.archive ? 'Move to' : 'Replace with'}</b> {q.source}
              </div>
              <p>{t.replaceNote}</p>
            </>}

            {k === 'chain' && <>
              <p>{t.chainDesc}</p>
              {!!q.existing?.length && <p className="notice">
                {lang === 'hi' ? 'बैकअप के बाद ये फ़ाइलें बदलें:' : 'Approval backs up and replaces these files:'} {q.existing.join(', ')}
              </p>}
              <div className="notice">
                <div><Package size={15} style={{ verticalAlign: 'middle' }} /> <b>ZIP:</b> {q.zip_name}</div>
                <div><FileText size={15} style={{ verticalAlign: 'middle' }} /> <b>Summary:</b> {q.summary_name}</div>
                <div><Mail size={15} style={{ verticalAlign: 'middle' }} /> <b>Draft Email:</b> {q.eml_name} (unsent local draft)</div>
              </div>
            </>}

            {q && (
              <div className="actions">
                <button disabled={busy} className="light" onClick={() => reply('')}>
                  {k === 'chain' ? t.skip : t.cancel}
                </button>
                {k !== 'choose' && (
                  <button className="primary" disabled={busy} onClick={() => reply(k === 'replace' ? 'REPLACE' : 'y')}>
                    {{ scope: t.allowAccess, preview: t.approvePlan, gemini: t.sendGemini, replace: q.archive ? (lang === 'hi' ? 'सुरक्षित रखें' : 'Archive previous files') : t.replaceFile, chain: t.runChain }[k]}
                    <ArrowRight />
                  </button>
                )}
              </div>
            )}

            {busy && <p role="status">{t.working}</p>}

            {run && !q && <>
              {done ? <CheckCircle2 className="success" size={40} /> : <ShieldAlert size={34} />}
              <p>{msgs.at(-1)}</p>
              {done && <div className="notice">{target}</div>}
              {packaged && (
                <>
                <div className="notice">
                  <strong>{lang === 'hi' ? 'ईमेल अभी भेजा नहीं गया है' : 'Email ready for review · Unsent'}</strong>
                  <p>{lang === 'hi' ? 'ZIP डाउनलोड करें। Gmail में प्राप्तकर्ता जोड़ें, ZIP संलग्न करें और जाँच के बाद भेजें।' :
                    'Download the ZIP first. Gmail opens with the subject and message only. Add the recipient, attach the ZIP, review and send.'}</p>
                  <a className="pack-btn" href={gmail} target="_blank" rel="noopener noreferrer"><Mail size={16}/>{lang === 'hi' ? 'Gmail में लिखें' : 'Compose in Gmail'}</a>
                  <p className="hint">The .eml alternative includes the ZIP and opens in your default mail app. Replace the sample address.</p>
                </div>
                <div className="pack-links">
                  <a className="pack-btn" href={resultUrl(zipName)}><Package size={16} />{zipName}</a>
                  <a className="pack-btn" href={resultUrl('submission_draft.eml')}><Mail size={16} />submission_draft.eml</a>
                  <a className="pack-btn" href={resultUrl('submission_summary.txt')}><FileText size={16} />submission_summary.txt</a>
                </div></>
              )}
              {run.status === 'MISSING' && custom && <p>Add the missing file to your synthetic folder, then choose it again.</p>}
              {run.status === 'MISSING' && !custom && <p>Add the sample PNG to {scope}Downloads before rescanning.</p>}
              <button className="primary" onClick={run.status === 'MISSING' && !custom ? start : reset} disabled={busy}>
                {run.status === 'MISSING' ? (custom ? t.chooseAgain : t.rescan) : t.newRun}
                <ArrowRight />
              </button>
            </>}

            {run && (
              <details>
                <summary>Run details</summary>
                {msgs.map((m, i) => <p className="hint" key={i}>{m}</p>)}
              </details>
            )}
          </section>

          <aside>
            <section>
              <div className="sidehead"><FolderOpen /><h3>{t.subFolder}</h3></div>
              <p className="hint">{folder}</p>
              {names.map((name, i) => {
                const Icon = icons[i]
                return (
                  <div className="file" key={name}>
                    <span className={'icon c' + i}><Icon size={19} /></span>
                    <div>{name}<small>{['Java source', 'Lab report', 'Output screenshot'][i]}</small></div>
                    {done ? <a href={resultUrl(name)} aria-label={'Download ' + name}><Download size={18} /></a> : <span className="dot" />}
                  </div>
                )
              })}
              <div className="status">{done ? '3 of 3 verified · Download files' : '3 required files'}</div>

              {packaged && (
                <div className="pack-side">
                  <p className="hint" style={{ fontWeight: 700, marginBottom: 6 }}>{t.packTitle}</p>
                  <div className="file">
                    <span className="icon"><Package size={18} /></span>
                    <div>{zipName}<small>Verified ZIP archive</small></div>
                    <a href={resultUrl(zipName)} aria-label="Download ZIP"><Download size={18} /></a>
                  </div>
                  <div className="file">
                    <span className="icon c1"><Mail size={18} /></span>
                    <div>submission_draft.eml<small>Unsent email draft</small></div>
                    <a href={resultUrl('submission_draft.eml')} aria-label="Download email draft"><Download size={18} /></a>
                  </div>
                  <div className="file" style={{ borderBottom: 0 }}>
                    <span className="icon c2"><FileText size={18} /></span>
                    <div>submission_summary.txt<small>SHA-256 summary ({lang.toUpperCase()})</small></div>
                    <a href={resultUrl('submission_summary.txt')} aria-label="Download summary"><Download size={18} /></a>
                  </div>
                </div>
              )}
            </section>
            <div className="safety">
              <ShieldCheck />
              <div><b>{t.permBoxTitle}</b><p>{t.permBoxBody}</p></div>
            </div>
          </aside>
        </div>
      )}

      <footer>ContextPack &nbsp; / &nbsp; Excalibur <span>Local demo · Synthetic files · Sarvam AI</span></footer>
    </main>
  </>
}

createRoot(document.getElementById('root')).render(<App />)
