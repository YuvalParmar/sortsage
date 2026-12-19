import { useState, useEffect } from 'react'
import QRCode from 'qrcode'
import { Icons } from '../Icons'
import { apiClient } from '../api/client'

const REFERRAL_CODE_KEY = 'sortsage_referral_code'

function ReferralBanner({ referralCode, isLoading }) {
  const [copied, setCopied] = useState(false)
  const [qrCodeUrl, setQrCodeUrl] = useState('')
  const [showQr, setShowQr] = useState(false)
  const [stats, setStats] = useState(null)

  // Load cached code from localStorage for instant display
  useEffect(() => {
    try {
      if (!referralCode) {
        const cached = localStorage.getItem(REFERRAL_CODE_KEY)
        // Only use cache if server hasn't provided a code yet
        if (cached && !referralCode) {
          // Cached code shown while server responds; server value wins
          setQrCodeUrl('')
        }
      } else {
        // Persist latest server-provided code
        localStorage.setItem(REFERRAL_CODE_KEY, referralCode)
      }
    } catch {
      // localStorage unavailable (private mode) - banner still works
    }
  }, [referralCode])

  // Generate QR code when referral code is available
  useEffect(() => {
    if (!referralCode) return

    const generateQrCode = async () => {
      try {
        const baseUrl = window.location.origin
        const referralLink = `${baseUrl}/ref/${referralCode}`
        const qrDataUrl = await QRCode.toDataURL(referralLink, {
          width: 320,
          margin: 2,
          color: {
            dark: '#1B4D3E', // forest brand color
            light: '#FFFFFF',
          },
        })
        setQrCodeUrl(qrDataUrl)
      } catch (err) {
        console.error('Error generating QR code:', err)
      }
    }

    generateQrCode()
  }, [referralCode])

  // Fetch referral stats when code is available
  useEffect(() => {
    if (!referralCode) return
    apiClient.getReferralStats().then(setStats).catch(() => setStats(null))
  }, [referralCode])

  // Copy referral code to clipboard
  const handleCopyCode = async () => {
    if (!referralCode) return
    try {
      await navigator.clipboard.writeText(referralCode)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      // Fallback for browsers without clipboard API
      try {
        const textarea = document.createElement('textarea')
        textarea.value = referralCode
        document.body.appendChild(textarea)
        textarea.select()
        document.execCommand('copy')
        document.body.removeChild(textarea)
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
      } catch (err) {
        console.error('Failed to copy code:', err)
      }
    }
  }

  // Share using Web Share API (mobile), fallback to copy
  const handleShare = async () => {
    if (!referralCode) return

    const referralLink = `${window.location.origin}/ref/${referralCode}`
    const shareData = {
      title: 'SortSage Referral',
      text: `Join SortSage with my code ${referralCode} and get 50 Recoins!`,
      url: referralLink,
    }

    try {
      if (navigator.share) {
        await navigator.share(shareData)
      } else {
        await navigator.clipboard.writeText(referralLink)
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
      }
    } catch (err) {
      // User cancelled share - not an error
      if (err.name !== 'AbortError') {
        console.error('Share failed:', err)
      }
    }
  }

  // Build referral link (memoized value for render)
  const referralLink = referralCode
    ? `${window.location.origin}/ref/${referralCode}`
    : ''

  if (isLoading && !referralCode) {
    return (
      <div
        className="bg-surface rounded-lg border border-border p-4 md:p-5 shadow-sm animate-pulse"
        role="status"
        aria-label="Loading referral code"
      >
        <div className="h-5 bg-gray-200 rounded w-1/3 mb-4"></div>
        <div className="h-12 bg-gray-200 rounded mb-3"></div>
        <div className="h-9 bg-gray-200 rounded w-1/4"></div>
      </div>
    )
  }

  if (!referralCode) {
    return null
  }

  return (
    <div className="bg-surface rounded-lg border border-forest/20 shadow-sm overflow-hidden">
      <div className="bg-forest-pale p-4 md:p-5">
        <div className="flex items-center justify-between flex-wrap gap-2 mb-3">
          <div className="flex items-center gap-2">
            <Icons.sparkles className="text-forest" aria-hidden="true" />
            <h3 className="font-display text-lg font-medium text-text-primary">
              Invite Friends, Earn Recoins
            </h3>
          </div>
          <span className="px-2 py-1 text-xs bg-forest/10 text-forest rounded-full font-medium">
            50 + 50 Recoins
          </span>
        </div>

        {/* Referral Code Display */}
        <div className="flex items-center gap-3">
          <div className="bg-forest rounded-md px-4 py-2.5 flex-1 min-w-0">
            <span
              className="font-mono text-xl md:text-2xl font-bold text-white tracking-[0.2em]"
              data-testid="referral-code"
            >
              {referralCode}
            </span>
          </div>
          <button
            onClick={handleCopyCode}
            className="px-3 py-2.5 bg-surface border border-forest/30 rounded-md text-forest hover:bg-forest-pale transition-colors focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-1 shrink-0"
            aria-label={copied ? 'Copied' : 'Copy referral code to clipboard'}
            title="Copy code"
          >
            {copied ? <Icons.check className="w-5 h-5" /> : <Icons.copy className="w-5 h-5" />}
          </button>
          <button
            onClick={handleShare}
            className="px-4 py-2.5 bg-forest text-white rounded-md text-sm font-medium hover:bg-forest-light transition-colors focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-1 flex items-center gap-2 shrink-0"
            aria-label="Share referral link"
          >
            <Icons.share className="w-4 h-4" aria-hidden="true" />
            Share
          </button>
        </div>

        {copied && (
          <p className="text-xs text-success mt-2 animate-fade-in" role="status">
            Copied to clipboard!
          </p>
        )}
      </div>

      <div className="p-4 md:p-5">
        {/* Referral Link */}
        <label className="text-xs text-text-secondary mb-1 block" htmlFor="referral-link">
          Referral link
        </label>
        <div className="flex items-center gap-2 mb-4">
          <input
            id="referral-link"
            type="text"
            readOnly
            value={referralLink}
            onFocus={(e) => e.target.select()}
            className="flex-1 px-3 py-2 text-xs sm:text-sm bg-background border border-border rounded-md font-mono text-text-secondary min-w-0"
          />
          <button
            onClick={() => setShowQr((v) => !v)}
            className="px-3 py-2 bg-surface border border-border rounded-md text-text-secondary hover:text-forest hover:border-forest/30 transition-colors focus:outline-none focus:ring-2 focus:ring-forest shrink-0"
            aria-label={showQr ? 'Hide QR code' : 'Show QR code'}
            aria-expanded={showQr}
            title="Show QR code"
          >
            <Icons.qrcode className="w-5 h-5" />
          </button>
        </div>

        {/* QR Code */}
        {showQr && (
          <div className="flex flex-col items-center py-4 animate-fade-in" data-testid="referral-qr">
            {qrCodeUrl ? (
              <img
                src={qrCodeUrl}
                alt={`QR code linking to referral ${referralCode}`}
                className="w-40 h-40 rounded-md border border-border"
              />
            ) : (
              <div className="w-40 h-40 rounded-md border border-border bg-gray-100 flex items-center justify-center">
                <div className="w-6 h-6 border-2 border-forest border-t-transparent rounded-full animate-spin" />
              </div>
            )}
            <p className="text-xs text-text-secondary mt-2">Scan to join SortSage</p>
          </div>
        )}

        {/* Stats */}
        {stats && (
          <div className="grid grid-cols-3 gap-2 mb-4" data-testid="referral-stats">
            <div className="bg-background rounded-md p-3 text-center">
              <p className="font-display text-lg font-semibold text-forest">
                {stats.completed ?? 0}
              </p>
              <p className="text-xs text-text-secondary">Referred</p>
            </div>
            <div className="bg-background rounded-md p-3 text-center">
              <p className="font-display text-lg font-semibold text-forest">
                {stats.total_earned ?? 0}
              </p>
              <p className="text-xs text-text-secondary">Recoins earned</p>
            </div>
            <div className="bg-background rounded-md p-3 text-center">
              <p className="font-display text-lg font-semibold text-forest">
                {stats.remaining_uses ?? 50}
              </p>
              <p className="text-xs text-text-secondary">Uses left</p>
            </div>
          </div>
        )}

        {/* Benefits */}
        <ul className="text-xs text-text-secondary space-y-1">
          <li>• You get 50 Recoins when a friend joins with your code</li>
          <li>• Your friend gets 50 Recoins as a welcome bonus</li>
          <li>• Up to 50 uses per code</li>
        </ul>
      </div>
    </div>
  )
}

export default ReferralBanner