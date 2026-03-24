/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        // Derived from lukelittle.com's code-editor-inspired palette
        bg: {
          primary: '#1a1a2e',
          secondary: '#16213e',
          card: '#1e2746',
          hover: '#253358',
        },
        accent: {
          cyan: '#66d9ef',
          green: '#a6e22e',
          pink: '#f92672',
          orange: '#fd971f',
          purple: '#ae81ff',
        },
        text: {
          primary: '#f8f8f2',
          secondary: '#a0a4b8',
          muted: '#6b7094',
        },
      },
      fontFamily: {
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
