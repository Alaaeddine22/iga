import { useState, useRef } from 'react'

const API = 'http://localhost:8000/api'

export default function VoiceInput({ onTranscribed, disabled }) {
  const [recording, setRecording]   = useState(false)
  const [processing, setProcessing] = useState(false)
  const [error, setError]           = useState(null)
  const mediaRef                    = useRef(null)
  const chunksRef                   = useRef([])

  const startRecording = async () => {
    setError(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mime   = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/ogg'
      const rec    = new MediaRecorder(stream, { mimeType: mime })
      mediaRef.current  = rec
      chunksRef.current = []

      rec.ondataavailable = e => { if (e.data.size > 0) chunksRef.current.push(e.data) }
      rec.onstop = async () => {
        stream.getTracks().forEach(t => t.stop())
        const blob = new Blob(chunksRef.current, { type: mime })
        await sendAudio(blob, mime)
      }

      rec.start()
      setRecording(true)
    } catch (err) {
      setError('Microphone access denied')
    }
  }

  const stopRecording = () => {
    if (mediaRef.current && recording) {
      mediaRef.current.stop()
      setRecording(false)
      setProcessing(true)
    }
  }

  const sendAudio = async (blob, mime) => {
    try {
      const ext  = mime.includes('webm') ? '.webm' : '.ogg'
      const form = new FormData()
      form.append('file', blob, `recording${ext}`)

      const res  = await fetch(`${API}/voice`, { method: 'POST', body: form })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || 'Transcription failed')
      }
      const data = await res.json()
      if (data.text) onTranscribed(data.text)
    } catch (err) {
      setError(err.message)
    } finally {
      setProcessing(false)
    }
  }

  const handleClick = () => {
    if (recording) stopRecording()
    else startRecording()
  }

  return (
    <div className="voice-container">
      <button
        className={`voice-btn ${recording ? 'recording' : ''} ${processing ? 'processing' : ''}`}
        onClick={handleClick}
        disabled={disabled || processing}
        title={recording ? 'Click to stop recording' : 'Click to start voice input'}
      >
        {processing ? (
          <span className="voice-spinner">⟳</span>
        ) : recording ? (
          <span className="voice-stop">■</span>
        ) : (
          <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
            <path d="M19 10v2a7 7 0 0 1-14 0v-2M12 19v4M8 23h8"/>
          </svg>
        )}
      </button>

      {recording && (
        <div className="recording-indicator">
          <span className="rec-dot" />
          <span className="rec-text">Recording…</span>
        </div>
      )}

      {error && <div className="voice-error">{error}</div>}
    </div>
  )
}
