'use client'

import { useState, useEffect } from 'react'

interface Request {
  id: number
  generation: number
  prompt_preview: string
  created_at: string
  expires_at: string | null
}

export default function ResponderFeedPage() {
  const [availableRequests, setAvailableRequests] = useState<Request[]>([])
  const [claimedRequests, setClaimedRequests] = useState<Request[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // TODO: Fetch available requests from API
    setLoading(false)
  }, [])

  const handleClaim = async (requestId: number) => {
    try {
      // TODO: Call API to claim request
    } catch (error) {
      console.error('Failed to claim request:', error)
    }
  }

  return (
    <div className="min-h-screen p-8">
      <h1 className="text-3xl font-bold mb-8">Responder Feed</h1>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Available requests */}
        <div>
          <h2 className="text-xl font-semibold mb-4">Available Requests</h2>
          {loading ? (
            <p>Loading...</p>
          ) : availableRequests.length === 0 ? (
            <p className="text-gray-500">No available requests at the moment.</p>
          ) : (
            <div className="space-y-4">
              {availableRequests.map((req) => (
                <div key={req.id} className="border rounded p-4">
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-sm text-gray-500">
                      Request #{req.id} (Gen {req.generation})
                    </span>
                    <span className="text-sm text-gray-500">
                      {new Date(req.created_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="text-gray-700 mb-4">{req.prompt_preview}</p>
                  <button
                    onClick={() => handleClaim(req.id)}
                    className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700"
                  >
                    Claim
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* My claimed tasks */}
        <div>
          <h2 className="text-xl font-semibold mb-4">My Claimed Tasks</h2>
          {claimedRequests.length === 0 ? (
            <p className="text-gray-500">You have no claimed tasks.</p>
          ) : (
            <div className="space-y-4">
              {claimedRequests.map((req) => (
                <div key={req.id} className="border rounded p-4">
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-sm text-gray-500">
                      Request #{req.id} (Gen {req.generation})
                    </span>
                    <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded text-sm">
                      Claimed
                    </span>
                  </div>
                  <p className="text-gray-700 mb-4">{req.prompt_preview}</p>
                  <div className="flex gap-2">
                    <button className="px-4 py-2 bg-blue-600 text-white rounded">
                      Answer
                    </button>
                    <button className="px-4 py-2 bg-gray-200 rounded">
                      Release
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
