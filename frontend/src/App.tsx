import { useCallback, useEffect, useReducer, useRef, useState } from 'react'
import {
  deleteKnowledge,
  getHealth,
  listKnowledge,
  streamChat,
  uploadKnowledge,
  type KBFile,
} from './api/client'
import { ChatPane } from './components/ChatPane'
import { SetupBanner } from './components/SetupBanner'
import { Sidebar } from './components/Sidebar'
import { chatReducer, initialChatState } from './state/chat'

type Theme = 'light' | 'dark'

function initialTheme(): Theme {
  const saved = localStorage.getItem('theme')
  if (saved === 'light' || saved === 'dark') return saved
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

const message = (e: unknown) => (e instanceof Error ? e.message : String(e))

export default function App() {
  const [chat, dispatch] = useReducer(chatReducer, initialChatState)
  const [files, setFiles] = useState<KBFile[]>([])
  const [storeName, setStoreName] = useState('')
  const [uploading, setUploading] = useState<string[]>([])
  const [uploadError, setUploadError] = useState<string>()
  const [webSearch, setWebSearch] = useState(true)
  const [fileSearch, setFileSearch] = useState(true)
  const [setupProblem, setSetupProblem] = useState<string>()
  const [theme, setTheme] = useState<Theme>(initialTheme)

  const controller = useRef<AbortController | null>(null)
  const conversation = useRef(chat.conversationId)
  conversation.current = chat.conversationId

  const streaming = chat.messages.some((m) => m.streaming)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    getHealth()
      .then((h) => {
        if (!h.configOk) setSetupProblem('Azure settings are missing. Copy backend/.env.example to backend/.env and fill it in.')
        else if (!h.authOk) setSetupProblem('Not signed in to Azure. Run az login in a terminal, then reload this page.')
      })
      .catch(() => setSetupProblem('The backend is not running. Start it with scripts/dev.sh, then reload.'))
    listKnowledge()
      .then((k) => {
        setFiles(k.files)
        setStoreName(k.storeName)
      })
      .catch(() => {
        /* surfaced by the health banner */
      })
  }, [])

  const send = useCallback(
    async (text: string) => {
      if (streaming) return
      const convId = conversation.current
      dispatch({ type: 'send', text })
      const ctrl = new AbortController()
      controller.current = ctrl
      try {
        await streamChat(
          {
            message: text,
            previousResponseId: chat.previousResponseId,
            webSearch,
            fileSearch: fileSearch && files.length > 0,
          },
          (e) => dispatch({ type: 'sse', conversationId: convId, event: e.event, data: e.data }),
          ctrl.signal,
        )
      } catch (e) {
        if (!ctrl.signal.aborted) {
          dispatch({ type: 'sse', conversationId: convId, event: 'error', data: { message: message(e) } })
        }
      } finally {
        // Covers a stream that closed without a final event.
        if (conversation.current === convId) dispatch({ type: 'stop' })
        if (controller.current === ctrl) controller.current = null
      }
    },
    [streaming, chat.previousResponseId, webSearch, fileSearch, files.length],
  )

  const stop = () => {
    controller.current?.abort()
    dispatch({ type: 'stop' })
  }

  const newChat = () => {
    controller.current?.abort()
    dispatch({ type: 'reset' })
  }

  const upload = async (picked: File[]) => {
    setUploadError(undefined)
    setUploading(picked.map((f) => f.name))
    try {
      const k = await uploadKnowledge(picked)
      setFiles(k.files)
      setFileSearch(true)
    } catch (e) {
      setUploadError(message(e))
    } finally {
      setUploading([])
    }
  }

  const remove = async (id: string) => {
    setUploadError(undefined)
    try {
      setFiles((await deleteKnowledge(id)).files)
    } catch (e) {
      setUploadError(message(e))
    }
  }

  return (
    <div className="app">
      <Sidebar
        storeName={storeName}
        files={files}
        uploading={uploading}
        uploadError={uploadError}
        webSearch={webSearch}
        fileSearch={fileSearch}
        theme={theme}
        onUpload={upload}
        onDelete={remove}
        onWebSearch={setWebSearch}
        onFileSearch={setFileSearch}
        onNewChat={newChat}
        onToggleTheme={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
      />
      <div className="main">
        {setupProblem && <SetupBanner message={setupProblem} />}
        <ChatPane messages={chat.messages} streaming={streaming} onSend={send} onStop={stop} />
      </div>
    </div>
  )
}
