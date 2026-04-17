/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // Neural Blue — The Predictive Atelier Design System
        neural: {
          bg: '#0b1326',
          dim: '#0b1326',
          surface: '#0b1326',
          'surface-low': '#131b2e',
          'surface-container': '#171f33',
          'surface-high': '#222a3d',
          'surface-highest': '#2d3449',
          'surface-bright': '#31394d',
          'surface-variant': '#2d3449',
        },
        primary: {
          DEFAULT: '#b7c4ff',
          container: '#0052ff',
          fixed: '#dde1ff',
          'fixed-dim': '#b7c4ff',
          on: '#002682',
          'on-container': '#dfe3ff',
        },
        secondary: {
          DEFAULT: '#b9c7e4',
          container: '#3c4962',
          on: '#233148',
          'on-container': '#abb9d6',
        },
        tertiary: {
          DEFAULT: '#4edea3',
          container: '#007550',
          on: '#003824',
          'on-container': '#72fec0',
        },
        on: {
          surface: '#dae2fd',
          'surface-variant': '#c3c5d9',
          background: '#dae2fd',
        },
        outline: {
          DEFAULT: '#8d90a2',
          variant: '#434656',
        },
        error: {
          DEFAULT: '#ffb4ab',
          container: '#93000a',
        },
      },
      fontFamily: {
        display: ['Lexend', 'sans-serif'],
        body: ['Inter', 'sans-serif'],
      },
      borderRadius: {
        'atelier': '1rem',
        'atelier-lg': '1.5rem',
      },
      backdropBlur: {
        'glass': '20px',
        'glass-lg': '30px',
      },
    },
  },
  plugins: [],
}
