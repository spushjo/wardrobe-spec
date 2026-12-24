Third-party files that model3d.py puts inside «Модель шкафа.html», so that the page needs no network.

- three.vendor.js: three.js 0.188.0, MIT. Only the exports listed in three.entry.js, built with
  `npx esbuild three.entry.js --bundle --minify --format=iife --global-name=THREE --target=es2020 --legal-comments=inline --outfile=three.vendor.js`
- golos-*.woff2: Golos Text, sofia-*.woff2: Sofia Sans Condensed. SIL Open Font License 1.1, from the npm packages @fontsource-variable/golos-text and @fontsource-variable/sofia-sans-condensed
