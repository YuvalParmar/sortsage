import { Component } from 'react'
import { Icons } from './Icons'

/**
 * Error Boundary for catching React component errors.
 * Provides graceful degradation with user-friendly fallback UI.
 */
class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null, errorInfo: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo)
    this.setState({ error, errorInfo })
  }

  render() {
    if (this.state.hasError) {
      return (
        <div
          className="min-h-screen bg-background font-body antialiased flex items-center justify-center p-4"
          role="alert"
          aria-live="assertive"
        >
          <div className="max-w-md w-full text-center">
            <div className="w-20 h-20 mx-auto mb-4 rounded-full bg-error/10 flex items-center justify-center">
              <Icons.x className="w-10 h-10 text-error" aria-hidden="true" />
            </div>
            <h2 className="font-display text-xl font-medium text-text-primary mb-2">
              Something went wrong
            </h2>
            <p className="text-text-secondary mb-6">
              We caught an unexpected error. The team has been notified.
            </p>
            <button
              onClick={() => this.setState({ hasError: false, error: null, errorInfo: null })}
              className="px-6 py-3 bg-forest text-white rounded-md font-medium hover:bg-forest-light focus:outline-none focus:ring-2 focus:ring-forest focus:ring-offset-2 transition-colors"
            >
              Try Again
            </button>
            {import.meta.env.MODE === 'development' && this.state.error && (
              <details className="mt-6 text-left text-xs text-text-secondary">
                <summary className="cursor-pointer mb-2">Error Details (Development)</summary>
                <pre className="bg-gray-100 p-3 rounded overflow-auto max-h-40">
                  {this.state.error.toString()}
                  {this.state.errorInfo?.componentStack}
                </pre>
              </details>
            )}
          </div>
        </div>
      )
    }

    return this.props.children
  }
}

export default ErrorBoundary