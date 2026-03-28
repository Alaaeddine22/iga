import { useState, useCallback } from 'react'

const API = 'http://localhost:8000/api'
const ACCEPT = 'image/*,.txt,.md,.py,.js,.json,.csv,.log'

export default function FileUpload({ onAnalysis, onClose }) {
  const [dragging, setDragging]     = useState(false)
  const [uploading, setUploading]   = useState(false)
  const [result, setResult]         = useState(null)
  const [error, setError]           = useState(null)
  const [preview, setPreview]       = useState(null)

  const processFile = useCallback(async (file) => {
    setUploading(true)
    setError(null)
    setResult(null)

    const isImage = file.type.startsWith('image/')

    // Show preview for images
    if (isImage) {
      const reader = new FileReader()
      reader.onload = e => setPreview(e.target.result)
      reader.readAsDataURL(file)
    }

    try {
      const form = new FormData()
      form.append('file', file)

      const endpoint = isImage ? '/upload/image' : '/upload/file'
      const res = await fetch(`${API}${endpoint}`, { method: 'POST', body: form })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || 'Upload failed')
      }
      const data = await res.json()
      setResult(data)
      if (onAnalysis) onAnalysis(data.agent_analysis || data.description)
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }, [onAnalysis])

  const onDrop = useCallback(e => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) processFile(file)
  }, [processFile])

  const onFileSelect = e => {
    const file = e.target.files[0]
    if (file) processFile(file)
  }

  return (
    <div className="file-upload-overlay" onClick={onClose}>
      <div className="file-upload-modal" onClick={e => e.stopPropagation()}>
        <div className="file-upload-header">
          <h3>📎 Upload File or Image</h3>
          <button className="close-btn" onClick={onClose}>✕</button>
        </div>

        {/* Drop zone */}
        {!result && (
          <div
            className={`drop-zone ${dragging ? 'dragging' : ''} ${uploading ? 'uploading' : ''}`}
            onDragOver={e => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            {uploading ? (
              <div className="upload-spinner">
                <div className="spinner-ring" />
                <p>Analyzing with AI…</p>
              </div>
            ) : (
              <>
                <div className="drop-icon">
                  {dragging ? '⬇️' : '📁'}
                </div>
                <p className="drop-text">
                  {dragging ? 'Drop it!' : 'Drag & drop a file here, or click to browse'}
                </p>
                <p className="drop-hint">Images (PNG, JPG, WEBP) · Text (TXT, PY, MD, JSON)</p>
                <label className="browse-btn">
                  Browse Files
                  <input type="file" accept={ACCEPT} onChange={onFileSelect} style={{ display: 'none' }} />
                </label>
              </>
            )}
          </div>
        )}

        {/* Preview & result */}
        {preview && (
          <div className="file-preview">
            <img src={preview} alt="Preview" className="img-preview" />
          </div>
        )}

        {result && (
          <div className="upload-result">
            <div className="result-file">
              📄 <strong>{result.filename}</strong>
              {result.size_mb && <span className="result-size"> · {result.size_mb}MB</span>}
            </div>
            {result.description && (
              <div className="result-section">
                <div className="result-label">🔍 CLIP Analysis</div>
                <div className="result-text">{result.description}</div>
              </div>
            )}
            {result.agent_analysis && (
              <div className="result-section">
                <div className="result-label">🧠 Agent Analysis</div>
                <div className="result-text">{result.agent_analysis}</div>
              </div>
            )}
            <button className="upload-again-btn" onClick={() => { setResult(null); setPreview(null) }}>
              Upload Another
            </button>
          </div>
        )}

        {error && <div className="upload-error">⚠️ {error}</div>}
      </div>
    </div>
  )
}
