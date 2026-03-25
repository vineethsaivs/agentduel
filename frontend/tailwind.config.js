/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        'duel-bg': '#0a0a1a',
        'duel-card': '#141428',
        'duel-border': '#1e1e3a',
        'duel-accent': '#6366f1',
        'duel-agent1': '#3b82f6',
        'duel-agent2': '#f59e0b',
        'duel-success': '#10b981',
        'duel-error': '#ef4444',
        'duel-text': '#e2e8f0',
        'duel-muted': '#64748b',
      },
    },
  },
  plugins: [],
}
