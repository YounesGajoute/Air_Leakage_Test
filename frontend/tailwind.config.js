/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Primary
        primary: {
          DEFAULT: '#00B2E3',
          dark: '#0891b2',
          light: '#E0F7FA',
        },
        // Status
        success: {
          DEFAULT: '#10b981',
          dark: '#059669',
        },
        error: {
          DEFAULT: '#ef4444',
          dark: '#dc2626',
        },
        warning: {
          DEFAULT: '#f59e0b',
          dark: '#d97706',
        },
        info: '#3b82f6',
        // Background
        background: '#f8fafc',
        surface: '#ffffff',
        surfaceElevated: '#f1f5f9',
        // Text
        textPrimary: '#1e293b',
        textSecondary: '#64748b',
        textTertiary: '#94a3b8',
        // Border
        border: '#e2e8f0',
        borderDark: '#cbd5e1',
        // Status backgrounds
        statusBg: '#e0f2f7',
        statusBorder: '#00B2E3',
        statusText: '#1e293b',
        // Test states
        idle: '#e2e8f0',
        filling: '#00B2E3',
        regulating: '#00B2E3',
        stabilizing: '#00B2E3',
        testing: '#00B2E3',
        emptying: '#f59e0b',
        complete: '#10b981',
      },
      fontSize: {
        'h1': ['32px', { lineHeight: '1.2', fontWeight: '700' }],
        'h2': ['24px', { lineHeight: '1.3', fontWeight: '600' }],
        'h3': ['20px', { lineHeight: '1.4', fontWeight: '600' }],
        'h4': ['18px', { lineHeight: '1.4', fontWeight: '600' }],
        'body': ['16px', { lineHeight: '1.5', fontWeight: '400' }],
        'bodyLarge': ['18px', { lineHeight: '1.5', fontWeight: '400' }],
        'bodySmall': ['14px', { lineHeight: '1.5', fontWeight: '400' }],
      },
      spacing: {
        'touch': '50px',      // Minimum touch target
        'touch-lg': '60px',    // Preferred touch target
      },
      minHeight: {
        'touch': '50px',
        'touch-lg': '60px',
      },
      minWidth: {
        'touch': '50px',
        'touch-lg': '60px',
      },
    },
  },
  plugins: [],
}

