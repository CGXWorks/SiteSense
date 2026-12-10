/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'dark-900': '#0a0e1a',
        'dark-800': '#0f1629',
        'dark-700': '#151f38',
        'dark-600': '#1e2d4a',
        'dark-500': '#243355',
        'accent-blue': '#3b82f6',
        'accent-cyan': '#06b6d4',
        'accent-green': '#10b981',
        'accent-amber': '#f59e0b',
        'accent-red': '#ef4444',
        'accent-purple': '#8b5cf6',
      },
    },
  },
  plugins: [],
}
