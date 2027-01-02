// Run only against a disposable local demo server with fresh sample data.
const {chromium} = require('playwright')
const assert = require('node:assert/strict')
async function test() {
 const browser = await chromium.launch({channel:'chrome',headless:true,
   args:['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream']})
 try {
  const p=await browser.newPage()
  p.setDefaultTimeout(6500)
  const spoken=[]
  const transcript='Prefer the original draft instead of the revised report.'
  let reject=false, wav=false
  p.on('dialog',async d=>{console.log('dialog',d.message());await d.accept()})
  p.on('pageerror',e=>console.error(e))
  await p.route('**/voice/status',r=>r.fulfill({json:{sarvam_configured:true}}))
  await p.route('**/voice/stt',r=>{
    const buf=r.request().postDataBuffer()
    const pos=buf.indexOf('RIFF')
    wav=pos>0 && buf.readUInt32LE(pos+24)===16000 && buf.readUInt16LE(pos+22)===1
    return reject ? r.fulfill({status:502,json:{detail:'Sarvam STT failed (HTTP 400)'}}) : r.fulfill({json:{transcript}})
  })
  await p.route('**/voice/tts',r=>{
    console.log('reading');spoken.push(r.request().postDataJSON().text)
    return r.fulfill({json:{mime_type:'audio/wav',audio_parts:['part1','part2']}})
  })
  await p.addInitScript(()=>{
    window.played=0
    window.Audio=class {play(){window.played++;setTimeout(()=>this.onended(),5);return Promise.resolve()} pause(){}}
    window.SpeechRecognition=class {start(){this.onresult({results:[[{transcript:'Browser draft'}]]});setTimeout(()=>this.onend(),30)}}
  })
  await p.goto('http://127.0.0.1:'+Number(process.argv[2]))
  const click=name=>p.getByRole('button',{name,exact:true}).click()
  await p.getByText('Online + Sarvam').waitFor()
  await p.getByRole('button',{name:/Gemini AI/}).click()
  const record=async()=>{
    await click('Speak')
    await p.getByText('Stop',{exact:true}).waitFor()
    await p.waitForTimeout(1200) // capture enough audio to decode a real MediaRecorder clip
    await click('Stop')
  }
  await record()
  await p.getByText(/Preference filled/).waitFor()
  assert(wav)
  assert.equal(await p.locator('#pref').inputValue(),transcript)
  reject=true
  await record()
  await p.getByText(/HTTP 400/).waitFor()
  assert.equal(await p.locator('#pref').inputValue(),transcript)
  await p.getByText('Browser microphone',{exact:true}).click()
  await click('Speak')
  await p.waitForFunction(()=>document.querySelector('#pref').value==='Browser draft')
  console.log('WAV, direct textarea, HTTP 400 preservation and browser retry OK')
  await p.getByRole('button',{name:/Offline/}).click()
  await p.locator('#layout').selectOption('A')
  await click('Review permissions')
  await p.getByText('Review folder access').waitFor();await click('Listen')
  await p.waitForFunction(()=>window.played>=2)
  await p.getByRole('button',{name:'Listen',exact:true}).waitFor()
  assert.match(spoken.join(''),/Allow access/)
  assert.match(spoken.join(''),/Course and Downloads/)
  assert.equal(await p.evaluate(()=>window.played),spoken.length*2)
  console.log('Full section and audio segments OK')
  await click('Allow access')
  await click('Approve plan')
  await click('Create ZIP & email draft')
  const url=new URL(await p.getByText('Compose in Gmail').getAttribute('href'))
  assert.equal(url.hostname,'mail.google.com')
  assert.equal(url.searchParams.has('to'),false)
  assert.match(url.searchParams.get('body'),/DEMO017_DSA_L04.zip/)
  assert.match(url.searchParams.get('su'),/Submission/)
  console.log('Gmail compose URL verified without opening or sending email')
 } catch(e){console.log((await browser.contexts()[0].pages()[0].locator('body').innerText()).slice(0,850));throw e} finally {await browser.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1})
