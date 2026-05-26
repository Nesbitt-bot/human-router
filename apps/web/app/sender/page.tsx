'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'

interface Message {
  role: string
  content: string
  type: string
  created_at: string
}

interface Conversation {
  id: number
  title: string
  messages: Message[]
}

export default function SenderChatPage() {
  const router = useRouter()
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)

  // Poll for updates
  useEffect(() => {
    const interval = setInterval(() => {
      // TODO: Poll for conversation updates
    }, 5000)
    return () => clearInterval(interval)
  }, [currentConversation])

  const handleSend = async () => {
    if (!input.trim() || loading) return

    setLoading(true)
    try {
      // TODO: Call API to create request
      setInput('')
    } catch (error) {
      console.error('Failed to send message:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex h-screen">
      {/* Sidebar */}
      <aside className="w-64 bg-gray-800 text-white p-4">
        <h2 className="text-xl font-bold mb-4">Conversations</h2>
        <button
          onClick={() => {
            // TODO: Create new conversation
          }}
          className="w-full px-4 py-2 bg-blue-600 rounded mb-4"
        >
          New Conversation
        </button>
        <div className="space-y-2">
          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => setCurrentConversation(conv)}
              className={`w-full text-left px-3 py-2 rounded ${
                currentConversation?.id === conv.id
                  ? 'bg-blue-600'
                  : 'hover:bg-gray-700'
              }`}
            >
              {conv.title}
            </button>
          ))}
        </div>
      </aside>

      {/* Chat area */}
      <main className="flex-1 flex flex-col">
        {currentConversation ? (
          <>
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {currentConversation.messages.map((msg, i) => (
                <div
                  key={i}
                  className={`p-3 rounded ${
                    msg.role === 'user'
                      ? 'bg-blue-100 ml-auto max-w-2xl'
                      : 'bg-gray-100 max-w-2xl'
                  }`}
                >
                  <p>{msg.content}</p>
                  <span className="text-xs text-gray-500">
                    {new Date(msg.created_at).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>

            <div className="border-t p-4">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                  placeholder="Type your message..."
                  className="flex-1 px-4 py-2 border rounded"
                />
                <button
                  onClick={handleSend}
                  disabled={loading}
                  className="px-6 py-2 bg-blue-600 text-white rounded disabled:bg-blue-300"
                >
                  {loading ? 'Sending...' : 'Send'}
                </button>
              </div>
            </div>
          </>
        ) : (
          <div className="flex items-center justify-center h-full">
            <p className="text-gray-500">Select a conversation or start a new one</p>
          </div>
        )}
      </main>
    </div>
  )
}
