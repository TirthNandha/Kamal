import { useRef, useState } from 'react'

// Capture bar: type/paste a commitment, dictate it (Web Speech API), or upload a
// document (syllabus, brief, contract). Each funnels into the Watcher agent.

export default function CaptureBar({
  onText,
  onDocument,
  busy,
}: {
  onText: (text: string) => void
  onDocument: (file: File) => void
  busy: boolean
}) {
  const [text, setText] = useState('')
  const [listening, setListening] = useState(false)
  const fileRef = useRef<HTMLInputElement>(null)
  const recRef = useRef<any>(null)

  const speechSupported =
    typeof window !== 'undefined' &&
    ((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition)

  function submit() {
    const t = text.trim()
    if (!t || busy) return
    onText(t)
    setText('')
  }

  function toggleMic() {
    if (!speechSupported) return
    if (listening) {
      recRef.current?.stop()
      setListening(false)
      return
    }
    const Rec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
    const rec = new Rec()
    rec.lang = 'en-US'
    rec.interimResults = false
    rec.onresult = (e: any) => {
      const transcript = Array.from(e.results)
        .map((r: any) => r[0].transcript)
        .join(' ')
      setText((prev) => (prev ? prev + ' ' : '') + transcript)
    }
    rec.onend = () => setListening(false)
    recRef.current = rec
    rec.start()
    setListening(true)
  }

  return (
    <div className="rounded-2xl border border-edge bg-panel/70 p-2 backdrop-blur">
      <div className="flex items-center gap-2">
        <span className="pl-2 text-slate-500">＋</span>
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && submit()}
          placeholder="Add a commitment… type, paste, dictate, or upload a doc"
          className="min-w-0 flex-1 bg-transparent py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none"
        />
        <button
          onClick={toggleMic}
          disabled={!speechSupported || busy}
          title={speechSupported ? 'Dictate' : 'Speech recognition not supported in this browser'}
          className={`rounded-lg px-2.5 py-1.5 text-sm ${
            listening ? 'bg-risk-red/20 text-risk-red' : 'text-slate-400 hover:bg-panel-2'
          } disabled:opacity-40`}
        >
          {listening ? '● rec' : '🎤'}
        </button>
        <button
          onClick={() => fileRef.current?.click()}
          disabled={busy}
          title="Upload a document"
          className="rounded-lg px-2.5 py-1.5 text-sm text-slate-400 hover:bg-panel-2 disabled:opacity-40"
        >
          📎
        </button>
        <button
          onClick={submit}
          disabled={busy || !text.trim()}
          className="rounded-lg bg-brand px-4 py-1.5 text-sm font-medium text-ink hover:opacity-90 disabled:opacity-40"
        >
          Add
        </button>
      </div>
      <input
        ref={fileRef}
        type="file"
        accept=".pdf,.txt,.md"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0]
          if (f) onDocument(f)
          e.target.value = ''
        }}
      />
    </div>
  )
}
