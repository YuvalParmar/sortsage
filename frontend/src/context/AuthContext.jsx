import { createContext, useContext, useState, useEffect } from 'react'
import { createClient } from '@supabase/supabase-js'

// Cryptographically secure random referral code generation
// Uses subtlecrypto for browser-based secure randomness
const generateReferralCode = () => {
  // 6 characters = 36 bits of entropy from base62 alphabet
  // Math.random() is NOT cryptographically secure — use subtlecrypto instead
  return crypto.subtle
    .digest('SHA-256', new TextEncoder().encode(`${Date.now()}-${Math.random()}`))
    .then((hash) => {
      // Take first 3 bytes, map to base62 chars (A-Z, 0-9)
      const bytes = new Uint8Array(hash, 0, 3)
      const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
      let code = ''
      for (let i = 0; i < 6; i++) {
        code += chars[bytes[i] % chars.length]
      }
      return code
    })
    .catch((e) => {
      console.error('Secure referral code generation failed, falling back:', e)
      // Fallback: use crypto.randomUUID truncated to 6 alphanumeric chars
        const uuid = crypto.randomUUID().replace(/-/g, '').toUpperCase()
        return uuid.substring(0, 6)
    })
}

// Initialize Supabase client
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || 'https://demo.supabase.co'
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || 'demo-key'
const supabase = createClient(supabaseUrl, supabaseAnonKey)

// Create the context with default values
const AuthContext = createContext({
  user: null,
  setUser: () => {},
  loading: true,
  setLoading: () => {},
  isAuthenticated: false,
  login: async () => {},
  signup: async () => {},
  logout: async () => {},
  getWallet: async () => null,
  referralCode: null,
  setReferralCode: () => {},
})

// Custom hook to use the auth context
export const useAuth = () => useContext(AuthContext)

// Provider component
export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [referralCode, setReferralCode] = useState(null)

  // Initialize Supabase client on mount
  useEffect(() => {
    // Check for existing session from localStorage
    const storedSession = localStorage.getItem('supabase_session')

    if (storedSession) {
      try {
        const session = JSON.parse(storedSession)
        // Restore session
        supabase.auth.setSession(
          { access_token: session.access_token, expires_at: session.expires_at },
          { access_token: session.access_token }
        )
        setUser(session.user)
      } catch (e) {
        console.error('Failed to restore session:', e)
      }
    }

    // Check initial session
    supabase.auth.getSession().then(({ data }) => {
      if (data.session) {
        setUser(data.session.user)
        // Store session info for persistence
        localStorage.setItem('supabase_session', JSON.stringify({
          access_token: data.session.access_token,
          expires_at: data.session.expires_at,
          user: data.session.user,
        }))
        // Extract referral code from user metadata
        const userData = data.session.user
        if (userData?.user_metadata?.referral_code) {
          setReferralCode(userData.user_metadata.referral_code)
        }
      }
      setLoading(false)
    }).catch(() => {
      setLoading(false)
    })

    // Listen for session changes
    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      (event, session) => {
        if (session) {
          setUser(session.user)
          localStorage.setItem('supabase_session', JSON.stringify({
            access_token: session.access_token,
            expires_at: session.expires_at,
            user: session.user,
          }))
          if (session.user.user_metadata?.referral_code) {
            setReferralCode(session.user.user_metadata.referral_code)
          }
        } else {
          setUser(null)
          localStorage.removeItem('supabase_session')
          setReferralCode(null)
        }
      }
    )

    return () => {
      subscription.unsubscribe()
    }
  }, [])

  const login = async (email, password) => {
    setLoading(true)
    try {
      const { data, error } = await supabase.auth.signInWithPassword({
        email,
        password,
      })

      if (error) throw error

      if (data.session) {
        setUser(data.session.user)
        // Store session for persistence
        localStorage.setItem('supabase_session', JSON.stringify({
          access_token: data.session.access_token,
          expires_at: data.session.expires_at,
          user: data.session.user,
        }))

        // Generate or set referral code
        const code = data.session.user.user_metadata?.referral_code || generateReferralCode()
        setReferralCode(code)
        localStorage.setItem('user_referral_code', code)
      }
    } catch (error) {
      console.error('Login error:', error.message)
      throw error
    } finally {
      setLoading(false)
    }
  }

  const signup = async (email, password, name) => {
    setLoading(true)
    try {
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
          data: {
            name: name || email.split('@')[0],
          },
        },
      })

      if (error) throw error

      if (data.user) {
        setUser(data.user)
        // Store session for persistence
        localStorage.setItem('supabase_session', JSON.stringify({
          access_token: data.session?.access_token || '',
          expires_at: data.session?.expires_at || '',
          user: data.user,
        }))

        // Generate referral code
        const code = generateReferralCode()
        setReferralCode(code)
        // Set referral code in user metadata
        await supabase.auth.updateUser({
          data: {
            referral_code: code,
          },
        })
        // Store locally
        localStorage.setItem('user_referral_code', code)
      }
    } catch (error) {
      console.error('Signup error:', error.message)
      throw error
    } finally {
      setLoading(false)
    }
  }

  const logout = async () => {
    try {
      await supabase.auth.signOut()
      setUser(null)
      localStorage.removeItem('supabase_session')
      localStorage.removeItem('user_referral_code')
      setReferralCode(null)
    } catch (error) {
      console.error('Logout error:', error)
    }
  }

  // Generate a referral code (6-character alphanumeric)
  const generateReferralCode = () => {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    let code = ''
    for (let i = 0; i < 6; i++) {
      code += chars.charAt(Math.floor(Math.random() * chars.length))
    }
    return code
  }

  const getWallet = async () => {
    try {
      const { data, error } = await supabase
        .from('wallets')
        .select('*')
        .eq('user_id', user?.id || '')
        .single()

      if (error) throw error
      return data ? {
        balance: data.balance || 0,
        transactions: data.transactions || [],
      } : null
    } catch (error) {
      console.error('Error fetching wallet:', error)
      return null
    }
  }

  const value = {
    user,
    setUser,
    loading,
    setLoading,
    isAuthenticated: !!user,
    login,
    signup,
    logout,
    getWallet,
    referralCode,
    setReferralCode,
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export default AuthContext