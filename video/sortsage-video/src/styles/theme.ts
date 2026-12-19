/**
 * SortSage Design System - Apple Keynote Style
 * Deep, sophisticated, high-contrast aesthetic with subtle emerald/teal accents
 */

// Color palette
export const colors = {
  // Backgrounds
  ground: '#090D16',      // Deep obsidian background
  card: '#0E141F',        // Card surface
  border: '#1E2A3A',      // Card border

  // Text
  ink: '#F8FAFC',         // Primary text (off-white)
  muted: '#94A3B8',       // Secondary/muted text (slate)

  // Semantic status badges
  recyclable: {
    bg: 'rgba(16, 185, 129, 0.15)',
    text: '#10B981',        // Emerald
    border: 'rgba(16, 185, 129, 0.3)',
    accent: '#10B981',
    glow: 'rgba(16, 185, 129, 0.5)',
  },
  prep: {
    bg: 'rgba(245, 158, 11, 0.15)',
    text: '#F59E0B',        // Amber
    border: 'rgba(245, 158, 11, 0.3)',
    accent: '#F59E0B',
    glow: 'rgba(245, 158, 11, 0.5)',
  },
  waste: {
    bg: 'rgba(239, 68, 68, 0.15)',
    text: '#EF4444',        // Red
    border: 'rgba(239, 68, 68, 0.3)',
    accent: '#EF4444',
    glow: 'rgba(239, 68, 68, 0.5)',
  },

  // Accents
  emerald: '#10B981',
  teal: '#06B6D4',
}

// Gradients
export const gradients = {
  glow: {
    emerald: 'radial-gradient(ellipse 60% 40% at 50% 20%, rgba(16, 185, 129, 0.15), transparent 70%)',
    teal: 'radial-gradient(ellipse 50% 30% at 80% 80%, rgba(6, 182, 212, 0.1), transparent 60%)',
    combined: 'radial-gradient(ellipse 60% 40% at 50% 20%, rgba(16, 185, 129, 0.15), transparent 70%), radial-gradient(ellipse 50% 30% at 80% 80%, rgba(6, 182, 212, 0.1), transparent 60%)',
  },
  stat: 'linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(6, 182, 212, 0.1))',
  text: {
    gradient: 'linear-gradient(135deg, var(--ink), var(--accent-emerald))',
  },
}

// Typography
export const typography = {
  fontDisplay: "'Inter', system-ui, sans-serif",
  fontMono: "'JetBrains Mono', 'Fira Code', monospace",

  sizes: {
    h1: '56px',    // Main titles
    h2: '48px',    // Section titles
    h3: '32px',    // Subtitles
    body: '20px',  // Body text
    muted: '16px', // Muted text
    mono: '14px',  // Monospace (postcodes, etc.)
    micro: '12px', // Fine print
  },

  weights: {
    regular: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
    black: 800,
  },

  tracking: {
    tight: '-0.03em',
    normal: '0',
    loose: '0.02em',
  },
}

// Spacing
export const spacing = {
  xs: '4px',
  sm: '8px',
  md: '12px',
  lg: '16px',
  xl: '24px',
  '2xl': '32px',
  '3xl': '48px',
}

// Border radius
export const radius = {
  sm: '8px',
  md: '12px',
  lg: '20px',
  xl: '32px',
  full: '9999px',
}

// Shadows
export const shadows = {
  card: '0 40px 80px -20px rgba(0,0,0,0.6), inset 0 1px 0 rgba(255,255,255,0.1)',
  glow: {
    emerald: '0 0 30px rgba(16, 185, 129, 0.3)',
    teal: '0 0 30px rgba(6, 182, 212, 0.2)',
  },
}