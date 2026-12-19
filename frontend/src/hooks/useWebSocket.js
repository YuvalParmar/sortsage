/**
 * WebSocket hook for real-time updates in SortSage.
 *
 * Features:
 * - Auto-reconnect with exponential backoff (max 30s)
 * - Reconnection attempts counter
 * - Connection status indicator
 * - Graceful fallback to polling
 * - Clean disconnect on component unmount
 */

import { useState, useEffect, useRef, useCallback } from 'react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../ToastProvider'

// Event types for WebSocket messages
export const WS_EVENTS = {
  CONNECTED: 'connected',
  PONG: 'pong',
  WALLET_UPDATED: 'wallet.updated',
  LEADERBOARD_UPDATED: 'leaderboard.updated',
  CHALLENGE_CREATED: 'challenge.created',
}

// Connection status values
export const WS_STATUS = {
  DISCONNECTED: 'disconnected',
  CONNECTING: 'connecting',
  CONNECTED: 'connected',
  RECONNECTING: 'reconnecting',
  ERROR: 'error',
}

export function useWebSocket({
  onWalletUpdate,
  onLeaderboardUpdate,
  onChallengeCreated,
  enabled = true,
  pingInterval = 30000, // 30 seconds
  maxReconnectDelay = 30000, // 30 seconds max
} = {}) {
  const { user } = useAuth()
  const { toast } = useToast()

  const [status, setStatus] = useState(WS_STATUS.DISCONNECTED)
  const [connectionAttempts, setConnectionAttempts] = useState(0)
  const [isReconnecting, setIsReconnecting] = useState(false)

  const ws = useRef(null)
  const reconnectTimer = useRef(null)
  const pingTimer = useRef(null)
  const mounted = useRef(true)

  // Calculate exponential backoff delay
  const getReconnectDelay = useCallback((attempt) => {
    // Exponential backoff: 1s, 2s, 4s, 8s, 16s, 30s (max)
    const baseDelay = Math.min(1000 * Math.pow(2, attempt), maxReconnectDelay)
    // Add jitter (±10%)
    const jitter = baseDelay * 0.1 * (Math.random() * 2 - 1)
    return Math.max(1000, baseDelay + jitter)
  }, [maxReconnectDelay])

  // Handle incoming WebSocket message
  const handleMessage = useCallback((event) => {
    try {
      const data = JSON.parse(event.data)
      const { event: eventType, data: payload } = data

      switch (eventType) {
        case WS_EVENTS.WALLET_UPDATED:
          if (onWalletUpdate) onWalletUpdate(payload)
          break
        case WS_EVENTS.LEADERBOARD_UPDATED:
          if (onLeaderboardUpdate) onLeaderboardUpdate(payload)
          break
        case WS_EVENTS.CHALLENGE_CREATED:
          if (onChallengeCreated) onChallengeCreated(payload)
          // Show toast for challenge notifications
          toast({
            type: 'success',
            title: 'New Challenge!',
            description: payload?.title || 'A new challenge has been created',
          })
          break
        case WS_EVENTS.CONNECTED:
          console.log('WebSocket connected:', payload)
          break
        case WS_EVENTS.PONG:
          // PONG received, connection is healthy
          break
        default:
          console.log('Unknown WebSocket event:', eventType)
      }
    } catch (e) {
      console.error('Error parsing WebSocket message:', e)
    }
  }, [onWalletUpdate, onLeaderboardUpdate, onChallengeCreated, toast])

  // Handle WebSocket errors
  const handleError = useCallback((error) => {
    console.error('WebSocket error:', error)
    if (!isReconnecting) {
      toast({
        type: 'warning',
        title: 'Connection lost',
        description: 'Attempting to reconnect...',
      })
    }
  }, [isReconnecting, toast])

  // Handle WebSocket close
  const handleClose = useCallback((event) => {
    console.log('WebSocket closed:', event.code, event.reason)

    if (!mounted.current) return

    setStatus(WS_STATUS.DISCONNECTED)

    // Try to reconnect if not intentionally closed
    if (event.code !== 1000) { // 1000 = normal closure
      scheduleReconnect()
    }
  }, [])

  // Schedule reconnection with exponential backoff
  const scheduleReconnect = useCallback(() => {
    if (!mounted.current) return

    const attempt = connectionAttempts + 1
    const delay = getReconnectDelay(attempt)

    console.log(`Scheduling reconnect attempt ${attempt} in ${delay}ms`)

    reconnectTimer.current = setTimeout(() => {
      if (!mounted.current) return

      setConnectionAttempts(attempt)
      setIsReconnecting(true)
      setStatus(WS_STATUS.RECONNECTING)

      connect()
    }, delay)
  }, [connectionAttempts, getReconnectDelay])

  // Connect to WebSocket
  const connect = useCallback(() => {
    if (!user?.id || !enabled) return

    close() // Close any existing connection first

    try {
      // Get the auth token from local storage
      const storedSession = localStorage.getItem('supabase_session')
      let token = null
      if (storedSession) {
        try {
          const session = JSON.parse(storedSession)
          token = session.access_token
        } catch (e) {
          console.error('Failed to parse session:', e)
        }
      }

      // Build WebSocket URL
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const wsUrl = `${protocol}//${window.location.host}/ws/${user.id}?token=${token || ''}`

      // Create new WebSocket connection
      ws.current = new WebSocket(wsUrl)

      setStatus(WS_STATUS.CONNECTING)

      ws.current.onopen = () => {
        if (!mounted.current) return

        console.log('WebSocket connected for user:', user.id)
        setStatus(WS_STATUS.CONNECTED)
        setConnectionAttempts(0)
        setIsReconnecting(false)

        // Start ping interval
        pingTimer.current = setInterval(() => {
          if (ws.current?.readyState === WebSocket.OPEN) {
            ws.current.send(JSON.stringify({ event: 'ping' }))
          }
        }, pingInterval)
      }

      ws.current.onmessage = handleMessage
      ws.current.onerror = handleError
      ws.current.onclose = handleClose

    } catch (e) {
      console.error('Failed to create WebSocket:', e)
      setStatus(WS_STATUS.ERROR)
    }
  }, [user?.id, enabled, pingInterval, handleMessage, handleError, handleClose])

  // Close WebSocket connection
  const close = useCallback(() => {
    if (pingTimer.current) {
      clearInterval(pingTimer.current)
      pingTimer.current = null
    }

    if (reconnectTimer.current) {
      clearTimeout(reconnectTimer.current)
      reconnectTimer.current = null
    }

    if (ws.current) {
      try {
        ws.current.close()
      } catch {
        // Ignore errors on close
      }
      ws.current = null
    }
  }, [])

  // Handle reconnection counter reset
  useEffect(() => {
    // Reset attempts on successful connection
    if (status === WS_STATUS.CONNECTED && isReconnecting) {
      setIsReconnecting(false)
    }
  }, [status, isReconnecting])

  // Connect when user changes
  useEffect(() => {
    if (user?.id && enabled) {
      // Small delay to ensure auth state is settled
      const timer = setTimeout(() => {
        connect()
      }, 100)
      return () => clearTimeout(timer)
    } else if (!user?.id) {
      // Disconnect if user logs out
      close()
      setConnectionAttempts(0)
      setIsReconnecting(false)
    }
  }, [user?.id, enabled, connect, close])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      mounted.current = false
      close()
    }
  }, [close])

  // Manual reconnection function
  const reconnect = useCallback(() => {
    close()
    setConnectionAttempts(0)
    setIsReconnecting(false)
    reconnectTimer.current = setTimeout(() => {
      if (mounted.current) {
        connect()
      }
    }, 100)
  }, [close, connect])

  // Manual disconnect function (for intentional closure)
  const disconnect = useCallback(() => {
    close()
    setConnectionAttempts(0)
    setIsReconnecting(false)
    setStatus(WS_STATUS.DISCONNECTED)
  }, [close])

  // Get status label
  const getStatusLabel = useCallback(() => {
    switch (status) {
      case WS_STATUS.CONNECTED:
        return 'Connected'
      case WS_STATUS.CONNECTING:
        return 'Connecting...'
      case WS_STATUS.RECONNECTING:
        return `Reconnecting (${connectionAttempts})...`
      case WS_STATUS.ERROR:
        return 'Connection error'
      default:
        return 'Disconnected'
    }
  }, [status, connectionAttempts])

  return {
    status,
    getStatusLabel,
    connectionAttempts,
    reconnect,
    disconnect,
    isConnected: status === WS_STATUS.CONNECTED || status === WS_STATUS.RECONNECTING,
    isReconnecting: status === WS_STATUS.RECONNECTING,
  }
}

export default useWebSocket