import { createContext, useContext, useState, useCallback } from 'react'
import { Icons } from './Icons'

/**
 * Toast notification context.
 */
const ToastContext = createContext(null)

/**
 * Toast item component.
 */
function ToastItem({ toast, onDismiss }) {
  const getIcon = () => {
    switch (toast.type) {
      case 'success':
        return <Icons.check className="w-5 h-5 text-green-500" />
      case 'error':
        return <Icons.x className="w-5 h-5 text-red-500" />
      case 'warning':
        return <Icons.warning className="w-5 h-5 text-yellow-500" />
      default:
        return <Icons.sparkles className="w-5 h-5 text-forest" />
    }
  }

  const bgClasses = {
    success: 'bg-green-50 border-green-200 text-green-800',
    error: 'bg-red-50 border-red-200 text-red-800',
    warning: 'bg-yellow-50 border-yellow-200 text-yellow-800',
    info: 'bg-blue-50 border-blue-200 text-blue-800',
  }

  const classes = `fixed top-4 right-4 max-w-xs w-full ${bgClasses[toast.type]} rounded-lg border p-3 shadow-lg animate-in slide-in-right z-50`

  return (
    <div
      className={classes}
      role="alert"
      aria-live="polite"
    >
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0">
          {getIcon()}
        </div>
        <div className="flex-1 min-w-0">
          {toast.title && <p className="font-medium text-sm">{toast.title}</p>}
          {toast.description && (
            <p className="text-sm opacity-90">{toast.description}</p>
          )}
          {toast.action && typeof toast.action === 'function' && (
            <button
              onClick={toast.action}
              className="mt-2 text-xs font-medium underline hover:text-opacity-80"
            >
              Retry
            </button>
          )}
        </div>
        <button
          onClick={() => onDismiss(toast.id)}
          className="flex-shrink-0 text-current/60 hover:text-current"
          aria-label="Dismiss notification"
        >
          <Icons.x className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}

/**
 * Toast container - renders all active toasts.
 */
export const ToastContainer = () => {
  const { toasts, dismiss } = useContext(ToastContext)

  return (
    <>
      {toasts.map((t) => (
        <ToastItem key={t.id} toast={t} onDismiss={dismiss} />
      ))}
    </>
  )
}

/**
 * Toast provider component.
 */
export const ToastProvider = ({ children }) => {
  const [toasts, setToasts] = useState([])

  const toast = useCallback((options) => {
    const {
      type = 'info',
      title,
      description,
      action,
      duration = 5000,
      autoClose = true,
    } = options

    const id = `${Date.now()}-${Math.random().toString(36).slice(2)}$`

    setToasts((prev) => [...prev, { id, type, title, description, action, duration, autoClose }])

    if (autoClose && duration > 0) {
      setTimeout(() => {
        setToasts((prev) => prev.filter((t) => t.id !== id))
      }, duration)
    }

    return id
  }, [])

  const dismiss = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const dismissAll = useCallback(() => {
    setToasts([])
  }, [])

  return (
    <ToastContext.Provider value={{ toasts, toast, dismiss, dismissAll }}>
      {children}
      <ToastContainer />
    </ToastContext.Provider>
  )
}

/**
 * Hook to use toast in any component.
 */
export const useToast = () => {
  const context = useContext(ToastContext)
  if (!context) {
    throw new Error('useToast must be used within a ToastProvider')
  }
  return context
}