/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        fgv: {
          50: '#eef3f8',
          100: '#d8e3ee',
          200: '#b1c7dd',
          300: '#7fa3c4',
          400: '#4e7fa8',
          500: '#003a78',
          600: '#002D4D',
          700: '#002D4B',
          800: '#001f36',
          900: '#001629',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.04)',
        'card-hover': '0 4px 12px rgba(15, 23, 42, 0.08)',
      },
    },
  },
  plugins: [],
};
