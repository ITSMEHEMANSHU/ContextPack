// Normalize the browser's actual recording format before sending it to Sarvam.
export async function wav16k(blob) {
  const ctx = new AudioContext()
  let decoded
  try { decoded = await ctx.decodeAudioData(await blob.arrayBuffer()) }
  finally { await ctx.close() }
  if (decoded.duration < 0.35) throw Error('Recording too short. Speak a full sentence.')
  const mix = new OfflineAudioContext(1, Math.ceil(decoded.duration * 16000), 16000)
  const src = mix.createBufferSource()
  src.buffer = decoded
  src.connect(mix.destination)
  src.start()
  const pcm = (await mix.startRendering()).getChannelData(0)
  const bytes = new DataView(new ArrayBuffer(44 + 2 * pcm.length))
  const tag = (offset, text) => [...text].forEach((ch, i) => bytes.setUint8(offset + i, ch.charCodeAt(0)))
  tag(0, 'RIFF')
  bytes.setUint32(4, bytes.byteLength - 8, true)
  tag(8, 'WAVEfmt ')
  bytes.setUint32(16, 16, true)
  bytes.setUint16(20, 1, true)
  bytes.setUint16(22, 1, true)
  bytes.setUint32(24, 16000, true)
  bytes.setUint32(28, 32000, true)
  bytes.setUint16(32, 2, true)
  bytes.setUint16(34, 16, true)
  tag(36, 'data')
  bytes.setUint32(40, 2 * pcm.length, true)
  pcm.forEach((v,i) => bytes.setInt16(44 + i*2, Math.max(-1, Math.min(1,v)) * 32767, true))
  return new Blob([bytes.buffer], {type:'audio/wav'})
}

export function sectionText(section) {
  const copy = section.cloneNode(true)
  copy.querySelectorAll('.steps, [data-silent], details:not([open]), svg, [hidden]').forEach(n=>n.remove())
  const fields = section.querySelectorAll('input:not([hidden]), select, textarea')
  copy.querySelectorAll('input, select, textarea').forEach((el,i)=>{
    const field = fields[i]
    const value = field.tagName === 'SELECT' ? field.selectedOptions[0]?.text :
      field.type === 'checkbox' ? (field.checked ? 'on' : 'off') : field.value
    el.replaceWith(' ' + (value || '') + '. ')
  })
  copy.querySelectorAll('h2,p,div,small,button,a,br,label,summary').forEach(el=>el.after('. '))
  return copy.textContent.replace(/\s+/g,' ').replace(/([.!?])(?:\s*\.)+/g,'$1').trim()
}

// Keep spoken requests short and play each returned WAV separately.
export async function readAloud(text, lang, sarvam, signal, fallback) {
  for (const chunk of text.match(/.{1,240}(?:\s|$)|\S{1,240}/gu) || []) {
    if (signal.aborted) return
    if (sarvam) {
      try {
        const res = await fetch('/voice/tts',{method:'POST', signal,
          headers:{'Content-Type':'application/json'},body:JSON.stringify({text:chunk,lang})})
        if (!res.ok) throw Error('Voice service unavailable')
        const data = await res.json()
        for (const part of data.audio_parts || [data.audio_base64]) {
          if (signal.aborted) return
          await new Promise((resolve,reject)=>{
            const audio = new Audio('data:' + data.mime_type + ';base64,' + part)
            const stop = () => { audio.pause(); resolve() }
            signal.addEventListener('abort',stop,{once:true})
            audio.onended = resolve
            audio.onerror = reject
            audio.play().catch(reject)
          })
        }
        continue
      } catch {
        if (signal.aborted) return
        sarvam = false
        fallback()
      }
    }
    if (!window.speechSynthesis) throw Error('Speech playback unavailable.')
    await new Promise((resolve,reject)=>{
      const utter = new SpeechSynthesisUtterance(chunk)
      utter.lang = lang === 'hi' ? 'hi-IN' : 'en-IN'
      utter.onend = resolve
      utter.onerror = () => reject(Error('Browser speech could not play.'))
      signal.addEventListener('abort',()=>{resolve(); window.speechSynthesis.cancel()},{once:true})
      window.speechSynthesis.speak(utter)
    })
  }
}
