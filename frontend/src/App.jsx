import { useState, useEffect, useCallback } from 'react'
import { apiClient } from './api/client'
import { LoadingSpinner, InlineLoadingSpinner, ResultSkeleton } from './LoadingSpinner'
import { Icons } from './Icons'
import { useToast } from './ToastProvider'
import { useAuth } from './context/AuthContext'
import { useWebSocket } from './hooks/useWebSocket'
import ReferralBanner from './components/ReferralBanner'
import EnterpriseDashboard from './pages/Enterprise'

// Material category configuration
const MATERIAL_CONFIG = {
  plastic: {
    label: 'Plastic',
    icon: Icons.bottle,
    color: 'pet',
    bgColor: 'bg-pet/10',
    textColor: 'text-pet',
    borderColor: 'border-pet/20',
  },
  metal: {
    label: 'Metal',
    icon: Icons.factory,
    color: 'steel',
    bgColor: 'bg-steel/10',
    textColor: 'text-steel',
    borderColor: 'border-steel/20',
  },
  organic: {
    label: 'Organic',
    icon: Icons.leaf,
    color: 'soil',
    bgColor: 'bg-soil/10',
    textColor: 'text-soil',
    borderColor: 'border-soil/20',
  },
  glass: {
    label: 'Glass',
    icon: Icons.bottle,
    color: 'pet',
    bgColor: 'bg-pet/10',
    textColor: 'text-pet',
    borderColor: 'border-pet/20',
  },
  paper: {
    label: 'Paper',
    icon: Icons.paper,
    color: 'paper',
    bgColor: 'bg-paper/10',
    textColor: 'text-paper',
    borderColor: 'border-paper/20',
  },
  unknown: {
    label: 'Unknown',
    icon: Icons.search,
    color: 'gray',
    bgColor: 'bg-gray-100',
    textColor: 'text-gray-600',
    borderColor: 'border-gray-200',
  },
}

const CITIES = [
  { value: 'san_francisco', label: 'San Francisco' },
  { value: 'new_york', label: 'New York' },
  { value: 'seattle', label: 'Seattle' },
]

function App() {
  const { toast } = useToast()
  const { user } = useAuth()

  // Client-side routing for /enterprise/* pages
  const [path, setPath] = useState(window.location.pathname)
  useEffect(() => {
    const handlePopState = () => setPath(window.location.pathname)
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  if (path.startsWith('/enterprise')) {
    return <EnterpriseDashboard />
  }

  const [uploading, setUploading] = useState(false)
  const [stillWorking, setStillWorking] = useState(false)
  const [dragActive, setDragActive] = useState(false)
  const [result, setResult] = useState(null)
  const [city, setCity] = useState('san_francisco')
  const [question, setQuestion] = useState('')
  const [chatResult, setChatResult] = useState(null)
  const [asking, setAsking] = useState(false)
  const [showFeedback, setShowFeedback] = useState(false)
  const [useRAG, setUseRAG] = useState(false)
  const [ragHealth, setRagHealth] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [isOnline, setIsOnline] = useState(navigator.onLine)
  const [walletBalance, setWalletBalance] = useState(0)

// Share results state
const [shareLink, setShareLink] = useState('')

// Copy to clipboard helper
const copyToClipboard = async (text: string) => {
  try {
    await navigator.clipboard.writeText(text)
    toast({ type: 'success', title: 'Copied!', description: 'Link copied to clipboard' })
  } catch {
    toast({ type: 'error', title: 'Copy failed', description: 'Could not copy link' })
  }
}

// Image history state
const [imageHistory, setImageHistory] = useState([])
const MAX_HISTORY = 10

// Keyboard shortcuts
const handleKeyDown = useCallback(
  (e: KeyboardEvent) => {
    // Escape: close modals/dismiss
    if (e.key === 'Escape') {
      setShowFeedback(false)
      setAsking(false)
    }
    // Enter: submit question when input in focus
    if (e.key === 'Enter' && document.activeElement?.tagName === 'INPUT') {
      // Let the form handle submit naturally
    }
    // r: re-focus upload area
    if (e.key === 'r') {
      const uploadInput = document.querySelector('input[type="file"]')
      if (uploadInput) uploadInput.focus()
    }
    // /: focus question input (when not on a form control)
    if (e.key === '/' && !document.activeElement?.closest('form')) {
      const questionInput = document.querySelector('#question-input')
      if (questionInput) questionInput.focus()
    }
  },
  []
)
// Add global keydown listener
useEffect(() => {
  document.addEventListener('keydown', handleKeyDown)
  return () => document.removeEventListener('keydown', handleKeyDown)
}, [handleKeyDown])
  const [leaderboard, setLeaderboard] = useState([])
  const [referralCode, setReferralCode] = useState(null)

  // PWA Install prompt state
  const [deferredPrompt, setDeferredPrompt] = useState(null)
  const [showInstallPrompt, setShowInstallPrompt] = useState(false)

  // Detect standalone mode (PWA installed)
  // setIsStandalone is defined for API consistency but state is managed via window.matchMedia
  // eslint-disable-next-line no-unused-vars
  const [isStandalone, setIsStandalone] = useState(
    window.matchMedia('(display-mode: standalone)').matches ||
    window.navigator.standalone === true
  )

  // Geolocation
  const [hasGeolocation, setHasGeolocation] = useState(false)
  const [detectedCity, setDetectedCity] = useState('')

  // WebSocket handlers for real-time updates
  const handleWalletUpdate = useCallback((payload) => {
    if (payload.balance !== undefined) {
      setWalletBalance(payload.balance)
      toast({
        type: 'success',
        title: 'Wallet Updated',
        description: `New balance: ${payload.balance.toFixed(2)} Recoins`,
      })
    }
  }, [toast])

  // Refresh leaderboard data
  const refreshLeaderboard = () => {
    apiClient.getLeaderboard().then(setLeaderboard).catch(console.error)
  }

  const handleChallengeCreated = useCallback((_payload) => {
    toast({
      type: 'success',
      title: 'Challenge Created!',
      description: 'Check out the new challenge',
    })
  }, [toast])

  // WebSocket connection
  const { status, connectionAttempts } = useWebSocket({
    onWalletUpdate: handleWalletUpdate,
    onLeaderboardUpdate: refreshLeaderboard,
    onChallengeCreated: handleChallengeCreated,
    enabled: !!user?.id,
  })

  // Online/offline detection
  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true)
      toast({ type: 'success', title: 'Back online', description: 'Your connection has been restored.' })
    }
    const handleOffline = () => {
      setIsOnline(false)
      toast({ type: 'warning', title: 'Offline', description: 'Check your connection. Actions will retry when you are back online.' })
    }
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)
    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [toast])

  // PWA Install prompt handling
  useEffect(() => {
    const handler = (e) => {
      e.preventDefault()
      setDeferredPrompt(e)
      setShowInstallPrompt(true)
    }
    window.addEventListener('beforeinstallprompt', handler)
    return () => window.removeEventListener('beforeinstallprompt', handler)
  }, [])

  const handleInstall = async () => {
    if (!deferredPrompt) return
    deferredPrompt.prompt()
    const { outcome } = await deferredPrompt.userChoice
    if (outcome === 'accepted') {
      toast({ type: 'success', title: 'App installed!', description: 'SortSage is now available from your home screen.' })
    }
    setShowInstallPrompt(false)
    setDeferredPrompt(null)
  }

  useEffect(() => {
    if ('geolocation' in navigator) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const lat = position.coords.latitude
          const lng = position.coords.longitude
          if (lat > 32 && lat < 42 && lng > -125 && lng > -114) {
            setDetectedCity('san_francisco')
          } else if (lat > 40 && lng < -73) {
            setDetectedCity('new_york')
          } else if (lat > 47 && lng < -122) {
            setDetectedCity('seattle')
          }
          setHasGeolocation(true)
        },
        () => setHasGeolocation(true)
      )
    }
  }, [])

  useEffect(() => {
    apiClient.ragHealth().then(setRagHealth).catch(() => setRagHealth({ status: 'unavailable' }))
  }, [])

  // Timer for "Still working"
  useEffect(() => {
    let timer
    if (uploading || asking) {
      timer = setTimeout(() => setStillWorking(true), 10000)
    } else {
      setStillWorking(false)
    }
    return () => clearTimeout(timer)
  }, [uploading, asking])

  // Load initial wallet balance when user is authenticated
  useEffect(() => {
    if (user?.id) {
      apiClient.getWallet()
        .then((w) => setWalletBalance(w?.balance || 0))
        .catch(() => setWalletBalance(0))

      // Load leaderboard
      apiClient.getLeaderboard().then(setLeaderboard).catch(() => setLeaderboard([]))

      // Generate referral code
      apiClient.generateReferralCode()
        .then((data) => setReferralCode(data.referral_code))
        .catch(() => console.error('Failed to generate referral code'))
    } else {
      setWalletBalance(0)
      setLeaderboard([])
      setReferralCode(null)
    }
  }, [user?.id])

  const handleDrag = useCallback((e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }, [])

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleUpload({ target: { files: e.dataTransfer.files } })
    }
  }, [])

  const handleUpload = async (e) => {
    const file = e.target.files?.[0] || e.dataTransfer?.files?.[0]
    if (!file) return

    const maxSize = 10 * 1024 * 1024
    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp']
    if (file.size > maxSize) {
      toast({ type: 'error', title: 'File too large', description: 'Maximum size is 10MB.' })
      return
    }
    if (!allowedTypes.includes(file.type)) {
      toast({ type: 'error', title: 'Invalid file type', description: 'Use JPG, PNG, or WebP.' })
      return
    }

    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    setUploading(true)
    setResult(null)
    setShowFeedback(false)

    try {
      const data = await apiClient.analyze(file, city)
      setResult(data)
      setShowFeedback(true)
    } catch (error) {
      toast({ type: 'error', title: 'Analysis failed', description: error.message || 'Please try again.' })
      setResult({ error: error.message || 'Failed to analyze image' })
    } finally {
      setUploading(false)
      setTimeout(() => {
        if (url) URL.revokeObjectURL(url)
        setPreviewUrl(null)
      }, 5000)
    }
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
    } catch {
      toast({ type: 'error', title: 'Question failed', description: 'Please try again.' })
      setChatResult({ error: 'Failed to get answer' })
    } finally {
      setAsking(false)
    }
  }

  const handleFeedbackSubmit = async (accepted) => {
    if (!result) return
    try {
      await apiClient.feedback({
        city,
        material_type: result.responses[0]?.material?.toLowerCase() || 'unknown',
        user_correction: accepted
      })
      toast({ type: 'success', title: 'Thank you!', description: 'Your feedback helps us improve.' })
    } catch {
      toast({ type: 'error', title: 'Feedback error', description: 'Could not send feedback.' })
    }
    setShowFeedback(false)
  }

  const getMaterialConfig = (material) => {
    const key = material?.toLowerCase() || 'unknown'
    return MATERIAL_CONFIG[key] || MATERIAL_CONFIG.unknown
  }

  const formatCityName = (cityValue) => {
    const city = CITIES.find(c => c.value === cityValue)
    return city ? city.label : cityValue.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())
  }

  return (
  <div className="min-h-screen bg-background font-body antialiased">
      {/* PWA Install Banner */}
      {showInstallPrompt && !isStandalone && (
        <div className="bg-forest text-white p-3 sm:p-4 border-b border-border flex flex-col sm:flex-row items-center justify-between gap-3 z-40 animate-slide-up">
          <div className="flex items-center gap-3">
            <Icons.sparkles className="w-6 h-6 flex-shrink-0" />
            <div>
              <p className="font-medium text-sm">Install SortSage for better experience</p>
              <p className="text-xs opacity-90">Use offline and get quick access from home screen</p>
            </div>
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleInstall}
              className="px-4 py-2 bg-white text-forest rounded-md font-medium text-sm hover:bg-forest/10 focus:outline-none focus:ring-2 focus:ring-white focus:ring-offset-2 transition-colors"
            >
              Install
            </button>
            <button
              onClick={() => setShowInstallPrompt(false)}
              className="px-4 py-2 bg-forest/30 text-white rounded-md font-medium text-sm hover:bg-forest/40 focus:outline-none focus:ring-2 focus:ring-white/30 transition-colors"
            >
              Maybe later
            </button>
          </div>
        </div>
      )}
      {!isOnline && (
        <div className="bg-warning text-white p-2 text-center text-sm font-medium z-40">
          You are offline. Reconnecting...
        </div>
      )}
      <main className="max-w-3xl mx-auto px-4 py-6 sm:py-8 md:py-10">
        <header className="mb-8 md:mb-10 animate-fade-in">
          <div className="flex items-center gap-3 mb-3">
            <Icons.sparkles className="text-forest" />
            <h1 className="font-display text-3xl sm:text-4xl font-semibold text-text-primary tracking-tight">
              SortSage
            </h1>
          </div>
          <p className="text-lg text-text-secondary max-w-xl mx-auto">
            Ask anything about recycling. Get expert answers. Earn Recoins through referrals!
          </p>
        </header>

        {/* Referral Banner */}
        {user && (
          <section className="mb-6 animate-slide-up" aria-labelledby="referral-heading">
            <ReferralBanner
              referralCode={referralCode}
              isLoading={!referralCode}
            />
          </section>
        )}

        {/* User Info Section - Wallet and WebSocket Status */}
        {user && (
          <section className="mb-6 animate-slide-up" aria-labelledby="user-info-heading">
            <div className="bg-surface rounded-lg border border-border p-4 md:p-5 shadow-sm">
              <div className="flex items-center justify-between flex-wrap gap-4">
                {/* Wallet Balance */}
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-forest/10 flex items-center justify-center">
                    <Icons.coin className="text-forest" aria-hidden="true" />
                  </div>
                  <div>
                    <p className="text-sm text-text-secondary">Balance</p>
                    <p className="font-display text-xl font-semibold text-forest">
                      {walletBalance.toFixed(2)} Recoins
                    </p>
                  </div>
                </div>

                {/* WebSocket Status */}
                <div className="flex items-center gap-2 text-sm">
                  <span className={`w-2 h-2 rounded-full ${
                    status === 'connected' ? 'bg-success' :
                    status === 'connecting' || status === 'reconnecting' ? 'bg-warning' :
                    'bg-error'
                  }`} aria-hidden="true"></span>
                  <span className="text-text-secondary">
                    {status === 'connected' ? 'Real-time connected' :
                     status === 'connecting' ? 'Connecting...' :
                     status === 'reconnecting' ? `Reconnecting (${connectionAttempts})` :
                     'Real-time offline'}
                  </span>
                </div>
              </div>
            </div>
          </section>
        )}

        {hasGeolocation && detectedCity && (
          <div
            className="mb-6 p-4 rounded-lg border border-forest/20 bg-forest-pale animate-slide-up"
            role="status"
            aria-live="polite"
          >
            <div className="flex items-center gap-2 text-sm text-forest">
              <Icons.location aria-hidden="true" />
              <span>
                <strong>Location detected:</strong> {formatCityName(detectedCity)}
              </span>
            </div>
            <p className="text-xs text-text-secondary mt-1">
              Select a different city if needed, or continue with this one.
            </p>
          </div>
        )}

        <section className="mb-6 animate-slide-up" aria-labelledby="city-heading">
          <div className="bg-surface rounded-lg border border-border p-4 md:p-5 shadow-sm">
            <h2 id="city-heading" className="font-display text-lg font-medium text-text-primary mb-3">
              Select Your City
            </h2>
            <div className="relative">
              <select
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="w-full appearance-none px-4 py-3 pr-10 border border-border rounded-md bg-surface text-text-primary text-base focus:outline-none focus:ring-2 focus:ring-forest focus:border-transparent transition-colors"
                aria-label="Select your city for local recycling rules"
              >
                {CITIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
              <Icons.chevronDown className="absolute right-3 top-1/2 -translate-y-1/2 text-text-secondary pointer-events-none" aria-hidden="true" />
            </div>
          </div>
        </section>

        <div className="grid gap-6 md:grid-cols-2 md:gap-8">
          {/* Upload Section */}
          <section className="animate-slide-up" aria-labelledby="upload-heading">
            <div className="bg-surface rounded-lg border border-border shadow-sm overflow-hidden">
              <div className="p-4 md:p-5 border-b border-border">
                <h2 id="upload-heading" className="font-display text-lg font-medium text-text-primary flex items-center gap-2">
                  <Icons.upload className="text-forest" aria-hidden="true" />
                  Upload Item Image
                </h2>
              </div>

              <div className="p-4 md:p-5">
                <p className="text-sm text-text-secondary mb-4">
                  Plastic bottle, metal can, organic waste, paper, or glass
                </p>

                <label
                  className={`relative flex flex-col items-center justify-center w-full min-h-[200px] border-2 border-dashed rounded-lg cursor-pointer transition-all duration-150 ${
                    dragActive
                      ? 'border-forest bg-forest-pale'
                      : uploading
                        ? 'border-forest/50 bg-forest-pale'
                        : 'border-border hover:border-forest/50 hover:bg-forest-pale/50'
                  }`}
                  onDragEnter={handleDrag}
                  onDragLeave={handleDrag}
                  onDragOver={handleDrag}
                  onDrop={handleDrop}
                >
                  <input
                    type="file"
                    accept="image/*"
                    onChange={handleUpload}
                    disabled={uploading}
                    className="absolute inset-0 opacity-0 cursor-pointer"
                    aria-label="Upload waste item image"
                  />

                  {previewUrl ? (
                    <div className="relative w-full h-full max-w-xs mx-auto">
                      {uploading && (
                        <div className="absolute inset-0 bg-black/30 rounded-md flex items-center justify-center z-10" role="status" aria-live="polite">
                          <LoadingSpinner size="lg" label="Analyzing image..." />
                          {stillWorking && <p className="text-xs text-white mt-2">Still working...</p>}
                        </div>
                      )}
                      <img
                        src={previewUrl}
                        alt="Preview of uploaded waste item"
                        className="w-full h-auto rounded-md object-contain"
                      />
                      <div className="absolute bottom-2 right-2">
                        <span className="px-2 py-1 text-xs bg-black/70 text-white rounded">Preview</span>
                      </div>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center gap-3 text-center">
                      <div className={`w-16 h-16 rounded-full flex items-center justify-center transition-colors ${
                        dragActive ? 'bg-forest text-white' : 'bg-forest-pale text-forest'
                      }`}>
                        {Icons.upload}
                      </div>
                      <span className="text-sm text-text-secondary">
                        {uploading ? 'Analyzing...' : dragActive ? 'Drop to upload' : 'Click or drag to upload image'}
                      </span>
                      <p className="text-xs text-text-secondary">JPG, PNG, WebP · Max 10MB</p>
                    </div>
                  )}
                </label>

                {/* Feedback */}
                {showFeedback && result && !result.error && (
                  <div className="mt-4 p-4 rounded-lg border border-success/20 bg-success/5 animate-fade-in">
                    <p className="text-sm text-success font-medium mb-3">Was this sorting advice correct?</p>
                    <div className="flex gap-3">
                      <button
                        onClick={() => handleFeedbackSubmit(true)}
                        className="flex-1 px-4 py-2 rounded-md bg-success text-white text-sm font-medium hover:bg-success/90 focus:outline-none focus:ring-2 focus:ring-success focus:ring-offset-2 transition-colors"
                      >
                        <Icons.check className="inline mr-1" aria-hidden="true" />
                        Yes, accepted
                      </button>
                      <button
                        onClick={() => handleFeedbackSubmit(false)}
                        className="flex-1 px-4 py-2 rounded-md border border-error text-error text-sm font-medium hover:bg-error/5 focus:outline-none focus:ring-2 focus:ring-error focus:ring-offset-2 transition-colors"
                      >
                        <Icons.x className="inline mr-1" aria-hidden="true" />
                        No, not accepted
                      </button>
                    </div>
                  </div>
                )}

                {result?.error && (
                  <div className="mt-4 p-4 rounded-lg border border-error/20 bg-error/5 animate-fade-in" role="alert">
                    <p className="text-sm text-error">{result.error}</p>
                  </div>
                )}
              </div>
            </div>
          </section>

          {/* Chat Section */}
          <section className="animate-slide-up" aria-labelledby="chat-heading">
            <div className="bg-surface rounded-lg border border-border shadow-sm overflow-hidden h-full flex flex-col">
              <div className="p-4 md:p-5 border-b border-border">
                <h2 id="chat-heading" className="font-display text-lg font-medium text-text-primary flex items-center gap-2">
                  <Icons.search className="text-forest" aria-hidden="true" />
                  Ask a Question
                </h2>
              </div>

              <div className="p-4 md:p-5 flex flex-col flex-1">
                {/* RAG toggle */}
                {ragHealth && ragHealth.status === 'healthy' && (
                  <label className="flex items-center gap-2 text-sm text-text-secondary mb-4">
                    <input
                      type="checkbox"
                      checked={useRAG}
                      onChange={(e) => setUseRAG(e.target.checked)}
                      className="w-4 h-4 rounded border-border text-forest focus:ring-forest focus:ring-2"
                    />
                    <span>Use RAG (cited answers from municipal documents)</span>
                  </label>
                )}

                <form onSubmit={handleAsk} className="flex gap-2 mb-4">
                  <label htmlFor="question-input" className="sr-only">Recycling question</label>
                  <input
                    id="question-input"
                    type="text"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder="Can I recycle an aluminum can in New York?"
                    className="flex-1 px-4 py-3 border border-border rounded-md bg-surface text-text-primary text-base placeholder-text-secondary focus:outline-none focus:ring-2 focus:ring-forest focus:border-transparent transition-colors disabled:opacity-50"
                    disabled={asking}
                    aria-describedby="question-hint"
                    aria-busy={asking}
                    maxLength={500}
                  />
                  <button
                    type="submit"
                    disabled={asking || !question.trim()}
                    className="px-6 py-3 bg-forest text-white rounded-md text-base font-medium hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors animate-scale-in flex items-center gap-2"
                  >
                    {asking && <InlineLoadingSpinner />}
                    {asking ? 'Thinking...' : 'Ask'}
                  </button>
                </form>
                <p id="question-hint" className="text-xs text-text-secondary mb-4">
                  Try: "Can I recycle pizza boxes in Seattle?" or "What plastics does SF accept?"
                </p>

                {/* Chat Result */}
                {chatResult && (
                  <div className="mt-auto animate-fade-in" role="region" aria-live="polite" aria-label="Answer">
                    {chatResult.error ? (
                      <div className="p-4 rounded-lg border border-error/20 bg-error/5 text-error text-sm">
                        {chatResult.error}
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {chatResult.agents_consulted?.map((agent) => (
                          <div key={agent} className="flex items-center gap-2">
                            <span className="px-2 py-1 text-xs bg-forest-pale text-forest rounded border border-forest/20 font-medium">
                              {agent.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                            </span>
                            <span className="text-xs text-text-secondary">consulted</span>
                          </div>
                        ))}
                        <div className="prose prose-sm max-w-none text-text-primary">
                          <strong>Answer:</strong> {chatResult.final_answer || chatResult.answer}
                        </div>
                        <p className="text-xs text-text-secondary">
                          Confidence: {Math.round((chatResult.results?.[0]?.confidence ?? chatResult.confidence ?? 0) * 100)}%
                        </p>

                        {/* RAG citations */}
                        {useRAG && chatResult.citations && chatResult.citations.length > 0 && (
                          <details className="mt-2 group">
                            <summary className="flex items-center gap-1 text-xs text-text-secondary cursor-pointer hover:text-forest transition-colors">
                              <Icons.sources aria-hidden="true" />
                              View sources ({chatResult.citations.length})
                            </summary>
                            <ul className="mt-2 text-xs text-text-secondary space-y-1 pl-5 border-l border-border/50">
                              {chatResult.citations.map((c, i) => (
                                <li key={i} className="flex items-start gap-2">
                                  <a
                                    href={c.source_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="underline hover:text-forest transition-colors flex-1"
                                  >
                                    {c.source_title || 'Municipal Rules'}
                                  </a>
                                  {c.similarity && (
                                    <span className="text-text-secondary/60 whitespace-nowrap">
                                      {(c.similarity * 100).toFixed(0)}% match
                                    </span>
                                  )}
                                  <Icons.externalLink className="text-text-secondary/40 mt-0.5 shrink-0" aria-hidden="true" />
                                </li>
                              ))}
                            </ul>
                          </details>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {asking && !chatResult && stillWorking && (
                  <p className="text-xs text-forest text-center animate-pulse">Still working...</p>
                )}
              </div>
            </div>
          </section>
        </div>

        {/* Results Section */}
        {result && !result.error && (
          <section className="mt-6 animate-slide-up" aria-labelledby="results-heading" aria-live="polite">
            <div className="bg-surface rounded-lg border border-border shadow-sm overflow-hidden">
              <div className="p-4 md:p-5 border-b border-border">
                <h2 id="results-heading" className="font-display text-lg font-medium text-text-primary flex items-center gap-2">
                  <Icons.sparkles className="text-forest" aria-hidden="true" />
                  Analysis Results
                </h2>
              </div>

              <div className="p-4 md:p-5">
                <div className="space-y-4">
                  {result.responses?.map((r, i) => {
                    const config = getMaterialConfig(r.material)
                    const Icon = config.icon
                    const accepted = r.accepted_in_area ?? r.accepted ?? false

                    return (
                      <article
                        key={i}
                        className={`border rounded-lg p-4 md:p-5 transition-shadow hover:shadow-md ${
                          config.borderColor
                        }`}
                      >
                        <div className="flex items-start justify-between gap-4">
                          <div className="flex items-start gap-3 flex-1 min-w-0">
                            <div className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 ${config.bgColor}`}>
                              <Icon className={config.textColor} aria-hidden="true" />
                            </div>
                            <div className="min-w-0">
                              <h3 className="font-display font-medium text-text-primary truncate">
                                {r.material}
                              </h3>
                              {r.polymer_code && (
                                <p className="text-sm font-mono text-text-secondary mt-0.5">
                                  Polymer #{r.polymer_code} ({r.polymer_name})
                                </p>
                              )}
                            </div>
                          </div>
                          <span className={`inline-flex items-center px-3 py-1.5 rounded-full text-xs font-medium shrink-0 ${
                            accepted
                              ? 'bg-success/10 text-success border border-success/20'
                              : 'bg-error/10 text-error border border-error/20'
                          }`}>
                            {accepted ? (
                              <>
                                <Icons.check className="mr-1" aria-hidden="true" />
                                Accepted
                              </>
                            ) : (
                              <>
                                <Icons.x className="mr-1" aria-hidden="true" />
                                Not Accepted
                              </>
                            )}
                          </span>
                        </div>

                        {r.recycling_process && (
                          <p className="mt-3 text-sm text-text-secondary">{r.recycling_process}</p>
                        )}

                        <div className="mt-3 flex flex-wrap gap-2">
                          {r.confidence && (
                            <span className="px-2 py-1 text-xs font-mono bg-gray-100 text-text-secondary rounded-full">
                              AI: {(r.confidence * 100).toFixed(0)}%
                            </span>
                          )}
                          {r.cv_confidence && (
                            <span className="px-2 py-1 text-xs font-mono bg-forest-pale text-forest rounded-full">
                              CV: {(r.cv_confidence * 100).toFixed(0)}%
                            </span>
                          )}
                          {r.sources && (
                            <span className="px-2 py-1 text-xs font-mono bg-gray-100 text-text-secondary rounded-full">
                              {r.sources.length} sources
                            </span>
                          )}
                        </div>
                      </article>
                    )
                  })}
                </div>

                {/* Impact Card */}
                <div className="mt-6 p-4 md:p-5 rounded-lg border border-forest/20 bg-forest-pale">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-forest/10 flex items-center justify-center">
                      <Icons.leaf className="text-forest" aria-hidden="true" />
                    </div>
                    <div>
                      <p className="font-display font-medium text-forest">Environmental Impact</p>
                      <p className="text-sm text-text-secondary mt-0.5">{result.impact_estimate}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </section>
        )}

        {result?.error && !result.responses && (
          <section className="mt-6 animate-fade-in" aria-live="assertive">
            <div className="bg-surface rounded-lg border border-error/20 bg-error/5 p-4 md:p-5 text-center" role="alert">
              <Icons.x className="w-10 h-10 mx-auto text-error mb-2" aria-hidden="true" />
              <p className="text-error font-medium">{result.error}</p>
              <p className="text-sm text-text-secondary mt-1">Please try again with a clearer image</p>
            </div>
          </section>
        )}
        {result && result.impact_estimate && !result.error && (
          <section className="mt-4 animate-fade-in" aria-live="polite">
            <div className="bg-surface rounded-lg border border-forest/20 bg-forest-pale p-4 md:p-5 text-center">
              <Icons.leaf className="w-8 h-8 mx-auto text-forest mb-3" aria-hidden="true" />
              <p className="font-display text-semibold text-forest">{result.impact_estimate}</p>
            </div>
          </section>
        )}

        {/* Empty State */}
        {!result && !chatResult && !uploading && !asking && (
          <section className="mt-10 animate-fade-in text-center">
            <div className="w-20 h-20 mx-auto mb-4 rounded-full bg-forest-pale flex items-center justify-center">
              <Icons.sparkles className="w-10 h-10 text-forest" aria-hidden="true" />
            </div>
            <h3 className="font-display text-xl font-medium text-text-primary mb-2">Ready to sort?</h3>
            <p className="text-text-secondary max-w-sm mx-auto">
              Upload a photo of your waste item or ask a question above to get started.
            </p>
          </section>
        )}

        {/* Loading skeleton for results when uploading */}
        {uploading && !result && (
          <section className="mt-6 animate-slide-up" aria-labelledby="results-heading" aria-live="polite">
            <div className="bg-surface rounded-lg border border-border shadow-sm overflow-hidden">
              <div className="p-4 md:p-5 border-b border-border">
                <h2 id="results-heading" className="font-display text-lg font-medium text-text-primary flex items-center gap-2">
                  <Icons.sparkles className="text-forest" aria-hidden="true" />
                  Analysis Results
                </h2>
              </div>
              <div className="p-4 md:p-5">
                <div className="space-y-4">
                  <ResultSkeleton />
                  <ResultSkeleton />
                </div>
              </div>
            </div>
          </section>
        )}

        {/* Loading skeleton for chat when asking */}
        {asking && !chatResult && (
          <section className="mt-6 animate-slide-up" aria-labelledby="chat-result-heading" aria-live="polite">
            <div className="bg-surface rounded-lg border border-border shadow-sm overflow-hidden">
              <div className="p-4 md:p-5 border-b border-border">
                <h2 id="chat-result-heading" className="font-display text-lg font-medium text-text-primary flex items-center gap-2">
                  <Icons.search className="text-forest" aria-hidden="true" />
                  Answer
                </h2>
              </div>
              <div className="p-4 md:p-5">
                <div className="animate-pulse space-y-4">
                  <div className="h-4 w-1/4 bg-gray-200 rounded" />
                  <div className="h-4 w-full bg-gray-200 rounded" />
                  <div className="h-4 w-3/4 bg-gray-200 rounded" />
                  <div className="h-4 w-1/2 bg-gray-200 rounded" />
                </div>
              </div>
            </div>
          </section>
        )}
      </main>
    </div>
  )
}

export default App