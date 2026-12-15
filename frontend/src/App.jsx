import { useState, useEffect } from 'react'
import { apiClient } from './api/client'

function App() {
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)
  const [city, setCity] = useState('san_francisco')
  const [question, setQuestion] = useState('')
  const [chatResult, setChatResult] = useState(null)
  const [asking, setAsking] = useState(false)
  const [showFeedback, setShowFeedback] = useState(false)
  const [useRAG, setUseRAG] = useState(false)
  const [ragHealth, setRagHealth] = useState(null)

  // Handle geolocation for city detection
  const [hasGeolocation, setHasGeolocation] = useState(false)
  const [detectedCity, setDetectedCity] = useState('')

  useEffect(() => {
    // Check if browser supports geolocation
    if ('geolocation' in navigator) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const lat = position.coords.latitude
          const lng = position.coords.longitude
          // Simple city detection based on coordinates
          if (lat > 32 && lat < 42 && lng > -125 && lng > -114) {
            setDetectedCity('san_francisco')
          } else if (lat > 40 && lng < -73) {
            setDetectedCity('new_york')
          } else if (lat > 47 && lng < -122) {
            setDetectedCity('seattle')
          }
          setHasGeolocation(true)
        },
        (error) => {
          console.log('Geolocation error:', error)
          setHasGeolocation(true) // Still set to true to hide the prompt
        }
      )
    }
  }, [])

  // Check RAG health on mount
  useEffect(() => {
    apiClient.ragHealth().then(setRagHealth).catch(() => setRagHealth({ status: 'unavailable' }))
  }, [])

  const handleUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return

    // Validate file
    const maxSize = 10 * 1024 * 1024 // 10MB
    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp']
    if (file.size > maxSize) {
      setResult({ error: 'File too large. Maximum 10MB.' })
      return
    }
    if (!allowedTypes.includes(file.type)) {
      setResult({ error: 'Invalid file type. Use JPG, PNG, or WebP.' })
      return
    }

    setUploading(true)
    setResult(null)
    setShowFeedback(false)

    try {
      const data = await apiClient.analyze(file, city)
      setResult(data)
      setShowFeedback(true)
    } catch (error) {
      console.error('Error:', error)
      setResult({ error: error.message || 'Failed to analyze image' })
    }

    setUploading(false)
  }

  const handleAsk = async (e) => {
    e.preventDefault()
    if (!question.trim()) return

    setAsking(true)
    setChatResult(null)

    try {
      const data = useRAG
        ? await apiClient.ragAsk(question, city)
        : await apiClient.ask(question, city)
      setChatResult(data)
    } catch (error) {
      console.error('Error:', error)
      setChatResult({ error: error.message || 'Failed to get answer' })
    }

    setAsking(false)
  }

  const handleFeedbackSubmit = async (accepted) => {
    if (!result) return

    // Submit feedback to the backend
    try {
      const response = await apiClient.feedback({
        city: city,
        material_type: result.responses[0]?.material?.toLowerCase() || 'unknown',
        polymer_code: result.responses[0]?.polymer_code || null,
        user_correction: accepted,
        source_image: null,
        question: 'Image analysis feedback'
      })
      console.log('Feedback submitted:', response)
    } catch (error) {
      console.error('Feedback submission error:', error)
    }

    setShowFeedback(false)
  }

  const cities = ['san_francisco', 'new_york', 'seattle']

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-50">
      <div className="max-w-2xl mx-auto p-6">
        {/* Header */}
        <header className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            SortSage
          </h1>
          <p className="text-lg text-gray-600">
            Ask anything about recycling. Get expert answers.
          </p>
        </header>

        {/* Geolocation banner */}
        {hasGeolocation && detectedCity && (
          <div className="bg-green-100 border-green-400 border-2 rounded-lg p-4 mb-6 text-green-800">
            <p className="text-sm">
              <strong>Location detected:</strong> {detectedCity.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}</p>
            <p className="text-xs mt-1">
              Select a different city if needed, or continue with this one.
            </p>
          </div>
        )}

        {/* City Selector */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Select Your City</h2>
          <select
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
          >
            {cities.map((c) => (
              <option key={c} value={c}>
                {c.replace('_', ' ').toUpperCase()}
              </option>
            ))}
          </select>
        </div>

        {/* Upload Area */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Upload Item Image</h2>
          <p className="text-sm text-gray-600 mb-4">
            Shows: plastic bottle, metal can, or organic waste
          </p>
          <label className={`flex flex-col items-center justify-center w-full h-32 border-2 border-dashed rounded-lg cursor-pointer transition-colors ${
            uploading ? 'border-blue-400 bg-blue-50' : 'border-gray-300 bg-gray-50 hover:bg-gray-100'
          }`}>
            <svg className="w-10 h-10 mb-3 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 16a4 4 0 01-.68-8V10a6 6 0 0112 0v.28a4 4 0 11-8 0V12a2 2 0 00-2 2v4a2 2 0 004 0V16z"></path>
            </svg>
            <span className="text-sm text-gray-600">
              {uploading ? 'Analyzing...' : 'Click or drag to upload image'}
            </span>
            <input
              type="file"
              accept="image/*"
              onChange={handleUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>
          {showFeedback && result && !result.error && (
            <div className="mt-4 p-4 border border-green-200 rounded-lg bg-green-50">
              <p className="text-sm text-green-800 mb-2">
                Was this sorting advice correct?
              </p>
              <div className="flex gap-4 mt-2">
                <button
                  onClick={() => handleFeedbackSubmit(true)}
                  className="px-4 py-2 rounded bg-green-100 text-green-800 hover:bg-green-200 transition-colors"
                >
                  Yes, accepted
                </button>
                <button
                  onClick={() => handleFeedbackSubmit(false)}
                  className="px-4 py-2 rounded bg-red-100 text-red-800 hover:bg-red-200 transition-colors"
                >
                  No, not accepted
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Chat / Natural Language Query */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Ask a Question</h2>

          {/* RAG toggle */}
          {ragHealth && ragHealth.status === 'healthy' && (
            <label className="flex items-center gap-2 text-sm text-gray-600 mb-4">
              <input
                type="checkbox"
                checked={useRAG}
                onChange={(e) => setUseRAG(e.target.checked)}
                className="rounded border-gray-300 text-primary-500 focus:ring-primary-500"
              />
              <span>Use RAG (cited answers from municipal documents)</span>
            </label>
          )}

          <form onSubmit={handleAsk} className="flex gap-2">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Can I recycle an aluminum can in New York?"
              className="flex-1 p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
              disabled={asking}
            />
            <button
              type="submit"
              disabled={asking || !question.trim()}
              className="px-4 py-3 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {asking ? 'Thinking...' : 'Ask'}
            </button>
          </form>
          {chatResult && (
            <div className="mt-4 p-4 border border-gray-200 rounded-lg bg-gray-50 animate-fade-in">
              {chatResult.error ? (
                <div className="text-red-600">{chatResult.error}</div>
              ) : (
                <div className="space-y-2">
                  {chatResult.agents_consulted?.map((agent) => (
                    <div key={agent} className="flex items-center gap-2">
                      <span className="text-xs bg-white px-2 py-1 rounded border border-gray-300">
                        {agent.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                      </span>
                      <span className="text-xs text-gray-500">consulted</span>
                    </div>
                  ))}
                  <p className="text-sm text-gray-700 mt-2">
                    <strong>Answer:</strong> {chatResult.final_answer || chatResult.answer}
                  </p>
                  <p className="text-xs text-gray-500">
                    Confidence: {Math.round((chatResult.results?.[0]?.confidence ?? chatResult.confidence ?? 0) * 100)}%
                  </p>

                  {/* RAG citations */}
                  {useRAG && chatResult.citations && chatResult.citations.length > 0 && (
                    <details className="mt-2">
                      <summary className="text-xs text-gray-500 cursor-pointer">View sources ({chatResult.citations.length})</summary>
                      <ul className="text-xs text-gray-600 mt-1 space-y-1">
                        {chatResult.citations.map((c, i) => (
                          <li key={i}>
                            <a href={c.source_url} target="_blank" rel="noopener noreferrer" className="underline hover:text-primary-500">
                              {c.source_title || 'Municipal Rules'}
                            </a>
                            {c.similarity && (
                              <span className="text-gray-400 ml-1">- similarity: {(c.similarity * 100).toFixed(0)}%</span>
                            )}
                          </li>
                        ))}
                      </ul>
                    </details>
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Results */}
        {result && (
          <div className="bg-white rounded-lg shadow-md p-6 animate-slide-up">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Analysis Results</h2>
            {result.error ? (
              <div className="text-red-600 p-4 bg-red-50 rounded-lg">{result.error}</div>
            ) : (
              <div className="space-y-4">
                {result.responses?.map((r, i) => (
                  <div key={i} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <h3 className="font-medium text-gray-900">{r.material}</h3>
                        {r.polymer_code && (
                          <p className="text-sm text-gray-600">
                            Polymer #{r.polymer_code} ({r.polymer_name})
                          </p>
                        )}
                        <p className="mt-2 text-sm">
                          <span className={`inline px-2 py-1 rounded text-xs font-medium ${
                            r.accepted_in_area ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                          }`}>
                            {r.accepted_in_area ? '✓ ACCEPTED' : '✗ NOT ACCEPTED'} in your area
                          </span>
                        </p>
                        {r.recycling_process && (
                          <p className="mt-1 text-sm text-gray-700">
                            {r.recycling_process}
                          </p>
                        )}
                        <div className="mt-2 flex flex-wrap gap-2 text-xs text-gray-500">
                          {r.confidence && (
                            <span className="px-2 py-0.5 bg-gray-100 rounded-full">
                              AI Confidence: {(r.confidence * 100).toFixed(0)}%
                            </span>
                          )}
                          {r.cv_confidence && (
                            <span className="px-2 py-0.5 bg-blue-50 text-blue-700 rounded-full">
                              CV: {(r.cv_confidence * 100).toFixed(0)}%
                            </span>
                          )}
                          {r.sources && (
                            <span className="px-2 py-0.5 bg-gray-100 rounded-full">
                              {r.sources.length} sources
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg p-4 border border-blue-100">
                  <p className="text-sm text-blue-800">
                    <strong>Environmental Impact:</strong> {result.impact_estimate}
                  </p>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default App