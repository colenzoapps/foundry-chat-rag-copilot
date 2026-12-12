import type { KBFile } from '../api/client'
import { KnowledgeBase } from './KnowledgeBase'
import { ToolToggles } from './ToolToggles'

interface Props {
  storeName: string
  files: KBFile[]
  uploading: string[]
  uploadError?: string
  webSearch: boolean
  fileSearch: boolean
  theme: 'light' | 'dark'
  onUpload: (files: File[]) => void
  onDelete: (id: string) => void
  onWebSearch: (on: boolean) => void
  onFileSearch: (on: boolean) => void
  onNewChat: () => void
  onToggleTheme: () => void
}

export function Sidebar(p: Props) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand__mark" aria-hidden="true" />
        <div>
          <h1 className="brand__name">Career Copilot</h1>
          <p className="brand__sub">Streaming RAG on Azure AI Foundry</p>
        </div>
      </div>

      <button type="button" className="button button--primary" onClick={p.onNewChat}>
        New chat
      </button>

      <ToolToggles
        webSearch={p.webSearch}
        fileSearch={p.fileSearch}
        hasFiles={p.files.length > 0}
        onWebSearch={p.onWebSearch}
        onFileSearch={p.onFileSearch}
      />

      <KnowledgeBase
        files={p.files}
        uploading={p.uploading}
        error={p.uploadError}
        onUpload={p.onUpload}
        onDelete={p.onDelete}
      />

      <footer className="sidebar__footer">
        {p.storeName && <span className="store-name">Vector store: {p.storeName}</span>}
        <button type="button" className="link-button" onClick={p.onToggleTheme}>
          {p.theme === 'dark' ? 'Light theme' : 'Dark theme'}
        </button>
      </footer>
    </aside>
  )
}
