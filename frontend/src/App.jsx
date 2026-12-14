import { useState } from 'react'

function App() {
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)
  const [city, setCity] = useState('san_francisco')

  const handleUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return

    setUploading(true)
    setResult(null)

    const formData = new FormData()
    formData.append('file', file)
    formData.append('city', city)

    try {
      const response = await fetch('/api/analyze', {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()
      setResult(data)
    } catch (error) {
      console.error('Error:', error)
      setResult({ error: 'Failed to analyze image' })
    }

    setUploading(false)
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
          <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer bg-gray-50 hover:bg-gray-100 transition-colors">
            <svg className="w-10 h-10 mb-3 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 16a4 4 0 01-.68-8V10a6 6 0 0112 0v.28a4 4 0 11-8 0V12a2 2 0 00-2 2v4a2 2 0 004 0V16z"></path>
            </svg>
            <span className="text-sm text-gray-600">
              {uploading ? 'Analyzing...' : 'Click to upload image'}
            </span>
            <input
              type="file"
              accept="image/*"
              onChange={handleUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>
        </div>

        {/* Results */}
        {result && (
          <div className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Analysis Results</h2>
            {result.error ? (
              <div className="text-red-600">{result.error}</div>
            ) : (
              <div className="space-y-4">
                {result.responses?.map((r, i) => (
                  <div key={i} className="border border-gray-200 rounded-lg p-4">
                    <div className="flex items-start">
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
                            {r.accepted_in_area ? 'ACCEPTED' : 'NOT ACCEPTED'} in your area
                          </span>
                        </p>
                        {r.recycling_process && (
                          <p className="mt-1 text-sm text-gray-700">
                            {r.recycling_process}
                          </p>
                        )}
                        <p className="mt-2 text-xs text-gray-500">
                          Confidence: {(r.confidence * 100).toFixed(0)}%
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
                <div className="bg-blue-50 rounded-lg p-4">
                  <p className="text-sm text-blue-800">
                    <strong>Impact:</strong> {result.impact_estimate}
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