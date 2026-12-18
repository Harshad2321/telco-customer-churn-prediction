/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        canvas: '#0b0f19',
        surface: '#111827',
        card: '#151e2e',
        border: '#1f2937',
        accent: {
          DEFAULT: '#3b82f6',
          soft: '#1d4ed8',
        },
      },
    },
  },
  plugins: [],
}
