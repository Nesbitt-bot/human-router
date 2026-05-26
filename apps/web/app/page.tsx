import Link from 'next/link'

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-8">
      <h1 className="text-4xl font-bold mb-8">Human Response Platform</h1>
      <p className="text-lg mb-8 text-center max-w-2xl">
        An OpenAI-compatible API for asynchronous human responses. Send requests,
        get immediate placeholders, and receive human answers when responders complete tasks.
      </p>
      
      <div className="flex gap-4 flex-wrap justify-center">
        <Link
          href="/sender/chat"
          className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          Sender Chat
        </Link>
        <Link
          href="/responder/feed"
          className="px-6 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700"
        >
          Responder Feed
        </Link>
        <Link
          href="/admin/requests"
          className="px-6 py-3 bg-gray-600 text-white rounded-lg hover:bg-gray-700"
        >
          Admin Panel
        </Link>
      </div>

      <div className="mt-12 text-sm text-gray-600">
        <p>API Documentation: <a href="/docs" className="underline">/docs</a></p>
        <p>OpenAI-compatible endpoint: <code className="bg-gray-100 px-2 py-1 rounded">POST /v1/chat/completions</code></p>
      </div>
    </main>
  )
}
