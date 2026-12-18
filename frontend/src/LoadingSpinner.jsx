import { Icons } from './Icons'

/**
 * Accessible loading spinner with configurable size and label.
 */
export function LoadingSpinner({ size = 'md', label = 'Loading...', className = '' }) {
  const sizeClasses = {
    sm: 'w-4 h-4',
    md: 'w-8 h-8',
    lg: 'w-12 h-12',
    xl: 'w-16 h-16',
  }

  const iconSizes = {
    sm: 'w-4 h-4',
    md: 'w-8 h-8',
    lg: 'w-12 h-12',
    xl: 'w-16 h-16',
  }

  return (
    <div
      className={`flex flex-col items-center gap-2 ${className}`}
      role="status"
      aria-live="polite"
      aria-busy="true"
    >
      <div
        className={`relative ${sizeClasses[size]} animate-spin text-forest`}
        aria-hidden="true"
      >
        <Icons.sparkles className={iconSizes[size]} />
      </div>
      <span className="sr-only">{label}</span>
      <span className="text-sm text-text-secondary">{label}</span>
    </div>
  )
}

/**
 * Inline loading indicator for buttons and small spaces.
 */
export function InlineLoadingSpinner({ size = 'sm', className = '' }) {
  const sizeClasses = {
    sm: 'w-4 h-4',
    md: 'w-5 h-5',
    lg: 'w-6 h-6',
  }

  return (
    <svg
      className={`animate-spin text-current ${sizeClasses[size]} ${className}`}
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      aria-hidden="true"
    >
      <circle
        className="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="4"
      />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
      />
    </svg>
  )
}

/**
 * Skeleton loader for content placeholders.
 */
export function Skeleton({ className = '', variant = 'text', width = '100%', height }) {
  const baseClass = 'animate-pulse bg-gray-200 rounded'
  const variantClasses = {
    text: 'h-4',
    title: 'h-6 w-3/4',
    card: 'h-32 w-full',
    image: 'aspect-video w-full',
    circular: 'rounded-full',
  }

  return (
    <div
      className={`${baseClass} ${variantClasses[variant]} ${className}`}
      style={{ width, height }}
      aria-hidden="true"
    />
  )
}

/**
 * Skeleton card for analysis results placeholder.
 */
export function ResultSkeleton() {
  return (
    <article className="border border-border rounded-lg p-4 md:p-5 animate-pulse space-y-4">
      <div className="flex items-start gap-3">
        <div className="w-10 h-10 rounded-lg bg-gray-200 shrink-0" />
        <div className="flex-1 space-y-2">
          <div className="h-5 w-1/3 bg-gray-200 rounded" />
          <div className="h-4 w-1/4 bg-gray-200 rounded" />
        </div>
        <div className="h-6 w-24 bg-gray-200 rounded-full shrink-0" />
      </div>
      <div className="h-4 w-full bg-gray-200 rounded" />
      <div className="h-4 w-3/4 bg-gray-200 rounded" />
      <div className="flex gap-2">
        <div className="h-5 w-20 bg-gray-200 rounded-full" />
        <div className="h-5 w-20 bg-gray-200 rounded-full" />
        <div className="h-5 w-24 bg-gray-200 rounded-full" />
      </div>
    </article>
  )
}