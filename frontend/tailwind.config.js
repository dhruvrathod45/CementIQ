/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        charcoal: {
          950: 'rgb(var(--charcoal-950) / <alpha-value>)',
          900: 'rgb(var(--charcoal-900) / <alpha-value>)',
          850: 'rgb(var(--charcoal-850) / <alpha-value>)',
          800: 'rgb(var(--charcoal-800) / <alpha-value>)',
          700: 'rgb(var(--charcoal-700) / <alpha-value>)',
          600: 'rgb(var(--charcoal-600) / <alpha-value>)',
        },
        gold: {
          400: 'rgb(var(--gold-400) / <alpha-value>)',
          500: 'rgb(var(--gold-500) / <alpha-value>)',
          600: 'rgb(var(--gold-600) / <alpha-value>)',
        },
        cement: 'rgb(var(--cement) / <alpha-value>)',
        limestone: 'rgb(var(--limestone) / <alpha-value>)',
        operational: {
          400: 'rgb(var(--operational) / <alpha-value>)',
          500: 'rgb(var(--operational) / <alpha-value>)',
        },
        warning: {
          400: 'rgb(var(--warning) / <alpha-value>)',
          500: 'rgb(var(--warning) / <alpha-value>)',
        },
        critical: {
          400: 'rgb(var(--critical) / <alpha-value>)',
          500: 'rgb(var(--critical) / <alpha-value>)',
        },
        slate: {
          50: 'rgb(var(--slate-50) / <alpha-value>)',
          100: 'rgb(var(--slate-100) / <alpha-value>)',
          200: 'rgb(var(--slate-200) / <alpha-value>)',
          300: 'rgb(var(--slate-300) / <alpha-value>)',
          400: 'rgb(var(--slate-400) / <alpha-value>)',
          500: 'rgb(var(--slate-500) / <alpha-value>)',
          600: 'rgb(var(--slate-600) / <alpha-value>)',
        },
        amber: {
          200: 'rgb(var(--warning-200) / <alpha-value>)',
          300: 'rgb(var(--warning-300) / <alpha-value>)',
          400: 'rgb(var(--warning) / <alpha-value>)',
          500: 'rgb(var(--warning) / <alpha-value>)',
        },
        emerald: {
          400: 'rgb(var(--operational) / <alpha-value>)',
          500: 'rgb(var(--operational) / <alpha-value>)',
        },
        red: {
          300: 'rgb(var(--critical-300) / <alpha-value>)',
          400: 'rgb(var(--critical) / <alpha-value>)',
          500: 'rgb(var(--critical) / <alpha-value>)',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Bahnschrift', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        display: ['Bahnschrift', 'Roboto Condensed', 'Arial Narrow', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
    },
  },
  plugins: [],
};
