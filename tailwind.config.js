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
        // Display: Fraunces — variable serif, gives Qribo a real editorial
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
        // M15 — Qribo brand reset.
        // Primary shifts from emerald forest to deep teal to match the
        // crescent "Q" in the logoQribo wordmark. Calm, premium, trustworthy.
        primary: {
          50:  '#EEF7F9',
          100: '#D5EAEF',
          200: '#A9D3DD',
          300: '#74B4C4',
          400: '#4995A9',
          500: '#1E7A8C',
          600: '#166274',
          700: '#114F5E',
          800: '#0D3F4B',
          900: '#0A2E37',
        },
        accent: {
          300: '#E5C48A',
          400: '#D6AD63',
          500: '#BE9140',
          600: '#A07430',
        },
        // M15 — clay (terracotta) family. Anchored on the "ribo" wordmark.
        // Used for warm secondary CTAs and editorial accents; coexists with
        // accent (gold star) and primary (teal crescent).
        clay: {
          50:  '#FDF3EE',
          100: '#FBE7DD',
          200: '#F6CAB6',
          300: '#EDA383',
          400: '#DB7B58',
          500: '#C85A3E',
          600: '#A84629',
          700: '#873620',
          800: '#662919',
          900: '#471C11',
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
