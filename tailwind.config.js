/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./apps/**/templates/**/*.html",
    "./apps/**/*.py",
  ],
  theme: {
    extend: {
      fontFamily: {
        // M11.6 — premium pairing reset.
        // Display: Fraunces — variable serif, gives Souk a real editorial
        //   identity that stops it from reading like another SaaS landing.
        // Text: Inter — crisp, neutral, holds 14–16px well and pairs with
        //   Fraunces without competing.
        display: ['Fraunces', 'ui-serif', 'Georgia', 'serif'],
        sans:    ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        arabic:  ['Amiri', '"Noto Naskh Arabic"', 'serif'],
      },
      letterSpacing: {
        // Slightly tighter display tracking — Fraunces breathes well at -0.01em.
        tightish: '-0.01em',
      },
      colors: {
        primary: {
          50:  '#F3F8F5',
          100: '#E1EEE6',
          200: '#C3DDCE',
          300: '#97C2A9',
          400: '#66A27F',
          500: '#45855F',
          600: '#336749',
          700: '#26513A',
          800: '#1C3E2D',
          900: '#132D21',
        },
        accent: {
          300: '#E5C48A',
          400: '#D6AD63',
          500: '#BE9140',
          600: '#A07430',
        },
        sand: {
          50:  '#FDFAF3',
          100: '#F7F0DF',
          200: '#ECE3CB',
        },
        ink: {
          50:  '#F8F4ED',
          100: '#ECE6D9',
          200: '#D8D1C3',
          300: '#A89E92',
          400: '#8F8678',
          500: '#6D6457',
          600: '#574D42',
          700: '#3B332B',
          800: '#2C2620',
          900: '#1C1711',
        },
      },
      boxShadow: {
        soft:    '0 1px 2px rgba(0,0,0,0.04), 0 8px 24px -12px rgba(28,23,17,0.08)',
        raised:  '0 2px 4px rgba(0,0,0,0.04), 0 24px 48px -24px rgba(28,23,17,0.18)',
      },
      borderRadius: {
        xl:  '0.875rem',
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
    require('@tailwindcss/aspect-ratio'),
  ],
};
