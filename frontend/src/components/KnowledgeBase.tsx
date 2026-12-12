import { useRef, useState } from 'react'
import type { KBFile } from '../api/client'

interface Props {
  files: KBFile[]
  uploading: string[]
  error?: string
  onUpload: (files: File[]) => void
  onDelete: (id: string) => void
}

const ACCEPT = '.pdf,.docx,.md,.txt'

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export function KnowledgeBase({ files, uploading, error, onUpload, onDelete }: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  return (
    <section className="side-section" aria-labelledby="kb-heading">
      <h2 id="kb-heading" className="side-heading">Documents</h2>

      <div
        className={`dropzone${dragging ? ' dropzone--over' : ''}`}
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          if (e.dataTransfer.files.length) onUpload([...e.dataTransfer.files])
        }}
      >
        <p>Drop a CV or other PDF, Word, Markdown or text file here</p>
        <button type="button" className="link-button" onClick={() => input.current?.click()}>
          Choose a file
        </button>
        <input
          ref={input}
          type="file"
          accept={ACCEPT}
          multiple
          hidden
          onChange={(e) => {
            if (e.target.files?.length) onUpload([...e.target.files])
            e.target.value = ''
          }}
        />
      </div>

      {error && (
        <p className="inline-error" role="alert">
          {error}
        </p>
      )}

      <ul className="file-list">
        {uploading.map((name) => (
          <li key={`up-${name}`} className="file file--pending">
            <span className="file__name">{name}</span>
            <span className="file__meta">Uploading and indexing…</span>
          </li>
        ))}
        {files.map((f) => (
          <li key={f.id} className="file">
            <span className="file__name" title={f.filename}>
              {f.filename}
            </span>
            <span className="file__meta">
              {f.status === 'completed' ? formatSize(f.bytes) : f.status}
            </span>
            <button
              type="button"
              className="file__remove"
              aria-label={`Remove ${f.filename}`}
              onClick={() => onDelete(f.id)}
            >
              Remove
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
