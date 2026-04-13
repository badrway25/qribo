#!/usr/bin/env node
/**
 * Copies only the runtime files we actually serve (JS + CSS) from
 * node_modules into static/vendor/. Keeps node_modules out of production
 * while still giving Django a stable static path for Swiper / Tom Select.
 */
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
const dest = path.join(root, 'static', 'vendor');

const files = [
  // Swiper bundled build (all modules, single JS + CSS file).
  ['node_modules/swiper/swiper-bundle.min.js',  'swiper/swiper-bundle.min.js'],
  ['node_modules/swiper/swiper-bundle.min.css', 'swiper/swiper-bundle.min.css'],
  // Tom Select bundled build (complete plugins + styled).
  ['node_modules/tom-select/dist/js/tom-select.complete.min.js',
   'tom-select/tom-select.complete.min.js'],
  ['node_modules/tom-select/dist/css/tom-select.min.css',
   'tom-select/tom-select.min.css'],
  // Flatpickr (premium date picker — used on the quote-request form).
  ['node_modules/flatpickr/dist/flatpickr.min.js',  'flatpickr/flatpickr.min.js'],
  ['node_modules/flatpickr/dist/flatpickr.min.css', 'flatpickr/flatpickr.min.css'],
];

for (const [src, rel] of files) {
  const from = path.join(root, src);
  const to = path.join(dest, rel);
  fs.mkdirSync(path.dirname(to), { recursive: true });
  fs.copyFileSync(from, to);
  console.log(`✓ ${rel}`);
}
