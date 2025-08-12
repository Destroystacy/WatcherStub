/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./*.html",
    "./templates/*.html",
    "./static/js/*.js",
    "./src/**/*.{js,ts,jsx,tsx}",
    "./abraham_operator.html"
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        'abraham': '#C7A96B',           /* accent yellow */
        'abraham-dark': '#B89955',      /* darker accent */
        'bg-primary': '#160A0A',        /* black-maroon */
        'bg-secondary': '#241112',      /* card background */
        'bg-tertiary': '#2C1718',       /* card alt */
        'text-primary': '#E7DCAB',      /* soft tooth-yellow */
        'text-secondary': '#CBBF91',    /* muted tooth-yellow */
        'text-muted': '#A69773',        /* very muted yellow */
        'border-subtle': '#3A1E20',     /* subtle border */
        'success-muted': '#7BA05B',     /* muted green */
        'warning-muted': '#D4A052',     /* muted yellow */
        'error-muted': '#C65D5D'        /* muted red */
      },
      borderRadius: {
        'sm': '10px',
        'md': '16px',
        'lg': '22px'
      },
      boxShadow: {
        'soft': '0 2px 6px rgba(0,0,0,0.15)',
        'medium': '0 6px 20px rgba(0,0,0,0.35)',
        'large': '0 12px 32px rgba(0,0,0,0.45)'
      },
      animation: {
        'bounce': 'bounce 1s infinite',
        'fadeIn': 'fadeIn 0.3s ease-in-out'
      },
      fontFamily: {
        'sans': ['Inter Tight', 'Inter', 'system-ui', 'sans-serif'],
        'mono': ['JetBrains Mono', 'SF Mono', 'Monaco', 'monospace']
      }
    }
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
  ],
}