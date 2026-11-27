#!/usr/bin/env node
// Graphiques de la campagne du 27/11 aux sous-compteurs, en images.
//
// La page tools/graphiques-sous-compteurs.html est celle du tableau de bord
// publié sur claude.ai. Ce script la fait tourner hors de claude.ai, avec une
// petite imitation de l'API `dash` de la page, puis exporte chaque figure en
// PNG pour les documents Word et les présentations.
//
// Prérequis : playwright (déjà installé) et d3 v7, par exemple
//   npm install --prefix /tmp/d3 d3@7 && D3=/tmp/d3/node_modules/d3/dist/d3.min.js node tools/build-graphiques-sous-compteurs.js
//
// Options : --largeur 1000 (px), --echelle 2, --sortie docs/img-sous-compteurs,
//           --apercu chemin.png (capture de la page entière en plus),
//           --html chemin.html (la page autonome, à ouvrir dans un navigateur).

const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const RACINE = path.resolve(__dirname, "..");
const args = process.argv.slice(2);
const opt = (nom, defaut) => {
  const i = args.indexOf("--" + nom);
  return i >= 0 ? args[i + 1] : defaut;
};
const LARGEUR = Number(opt("largeur", 1000));
const ECHELLE = Number(opt("echelle", 2));
const SORTIE = path.resolve(RACINE, opt("sortie", "docs/img-sous-compteurs"));
const APERCU = opt("apercu", null);
const HTML = opt("html", null);

const FIGURES = [
  ["chiffres-cles", "0-chiffres-cles.png"],
  ["matrice", "1-chaque-passerelle-chaque-compteur.png"],
  ["critere", "2-critere-de-fiabilite.png"],
  ["sc3", "3-sc3-pertes-de-la-e70.png"],
  ["evolution", "4-evolution-depuis-le-08-10.png"],
];

// CSV simple : pas de guillemets dans nos fichiers. Une cellule vide vaut null,
// comme dans le tableau de bord.
function lireCsv(fichier) {
  const lignes = fs.readFileSync(fichier, "utf8").trim().split(/\r?\n/);
  const colonnes = lignes[0].split(",");
  const rows = lignes.slice(1).map((l) => {
    const cellules = l.split(",");
    return Object.fromEntries(colonnes.map((c, i) => [c, cellules[i] === "" || cellules[i] == null ? null : cellules[i]]));
  });
  return { rows, columns: colonnes };
}

function cheminD3() {
  const candidats = [process.env.D3];
  for (const base of [process.cwd(), RACINE, __dirname]) {
    try { candidats.push(require.resolve("d3/dist/d3.min.js", { paths: [base] })); } catch { /* absent */ }
  }
  const trouve = candidats.find((c) => c && fs.existsSync(c));
  if (!trouve) throw new Error("d3 introuvable : installer d3@7 et donner son chemin dans la variable D3.");
  return trouve;
}

// Imitation minimale de l'API `dash` du tableau de bord.
const SHIM = `
(function () {
  const fichiers = window.__SOURCES__;
  const calculs = {}, resultats = {}, dessins = new Map(), ecouteurs = [];
  function data(id) {
    if (fichiers[id]) return { status: 'ok', data: fichiers[id].rows, columns: fichiers[id].columns };
    if (calculs[id]) {
      if (!resultats[id]) {
        const entrees = calculs[id].inputs.map((i) => data(i));
        if (entrees.some((e) => e.status !== 'ok')) return { status: 'missing', data: null };
        const v = calculs[id].fn(...entrees.map((e) => e.data));
        resultats[id] = { status: 'ok', data: v, columns: Array.isArray(v) && v[0] ? Object.keys(v[0]) : [] };
      }
      return resultats[id];
    }
    return { status: 'missing', data: [] };
  }
  function dessiner(nom) {
    const fn = dessins.get(nom);
    for (const el of document.querySelectorAll('[data-draw="' + nom + '"]')) fn(el);
  }
  window.dash = {
    colors: ['var(--h-serie-1)', 'var(--h-serie-2)', 'var(--h-serie-3)', 'var(--h-serie-4)'],
    data,
    calc(id, def) { calculs[id] = def; },
    loader() {},
    draw(nom, fn) { if (fn) dessins.set(nom, fn); else dessiner(nom); },
    onData(fn) { ecouteurs.push(fn); },
    params: () => ({}), setParams() {}, resetParams() {}, setLink() {}, refresh() {},
    __lancer() { ecouteurs.forEach((f) => f()); for (const nom of dessins.keys()) dessiner(nom); },
  };
})();
`;

// Jetons de la page, valeurs du mode clair de la palette de référence.
const JETONS = `
  body { margin: 0; background: #f9f9f9; }
  #dash-root {
    --color-fg: #191919; --color-fg-muted: #666666; --color-bg: #f9f9f9; --color-panel: #ffffff; --color-border-line: #e4e4e4;
    --color-ok: #0aac23; --color-warn: #fbb315; --color-bad: #dc3c3d;
    --font-anthropic-sans: "Inter", system-ui, sans-serif; --font-anthropic-serif: "Inter Display", "Inter", sans-serif;
    --cds-font-size-caption: 12px; --cds-font-size-body: 14px; --cds-font-size-heading: 18px; --cds-font-size-title: 28px;
    --cds-font-weight-medium: 600;
    --cds-gap-xs: 4px; --cds-gap-sm: 8px; --cds-gap-md: 12px; --cds-gap-lg: 16px; --cds-gap-xl: 24px;
    --cds-pad-xs: 4px; --cds-pad-sm: 8px; --cds-pad-md: 12px; --cds-pad-lg: 18px; --cds-pad-xl: 24px; --cds-radius: 10px;
    --cds-chart-muted: #b4b4b4; --cds-chart-status-critical: #dc3c3d; --cds-chart-grid: #ececec; --cds-chart-axis: #c2c2c2;
    --cds-chart-reference: #8a8a8a; --cds-text-secondary: #666666;
    --cds-surface-popover: #ffffff; --cds-border: #e2e2e2; --cds-shadow-popover: 0 4px 14px rgba(0,0,0,.12);
    --h-serie-1: #257de0; --h-serie-2: #f47230; --h-serie-3: #00b894; --h-serie-4: #f2a600;
    padding: 24px; color: var(--color-fg); font-family: var(--font-anthropic-sans);
    -webkit-font-smoothing: antialiased;
  }
  .dash-skeleton { background: #eee; border-radius: 4px; min-height: 1em; display: inline-block; min-width: 2ch; }
`;

async function main() {
  const page = fs.readFileSync(path.join(__dirname, "graphiques-sous-compteurs.html"), "utf8");
  const sources = {
    mesures: lireCsv(path.join(RACINE, "docs/sous-compteurs-2026-11-27.csv")),
    campagne0810: lireCsv(path.join(RACINE, "docs/campagne-2026-10-08-resume.csv")),
  };
  const html = `<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><style>${JETONS}</style>
<script>${fs.readFileSync(cheminD3(), "utf8")}</script>
<script>window.__SOURCES__ = ${JSON.stringify(sources)};</script>
<script>${SHIM}</script></head>
<body><div id="dash-root">${page}</div>
<script>document.fonts.ready.then(() => { dash.__lancer(); window.__pret = true; });</script></body></html>`;

  if (HTML) fs.writeFileSync(HTML, html);

  const navigateur = await chromium.launch();
  const contexte = await navigateur.newContext({ viewport: { width: LARGEUR, height: 900 }, deviceScaleFactor: ECHELLE });
  const onglet = await contexte.newPage();
  const erreurs = [];
  onglet.on("pageerror", (e) => erreurs.push(e.message));
  onglet.on("console", (m) => { if (m.type() === "error") erreurs.push(m.text()); });
  await onglet.setContent(html, { waitUntil: "load" });
  await onglet.waitForFunction(() => window.__pret === true);
  await onglet.waitForTimeout(200);
  if (erreurs.length) throw new Error("Erreurs dans la page :\n" + erreurs.join("\n"));

  fs.mkdirSync(SORTIE, { recursive: true });
  for (const [id, nom] of FIGURES) {
    await onglet.locator("#" + id).screenshot({ path: path.join(SORTIE, nom) });
    console.log("écrit", path.relative(RACINE, path.join(SORTIE, nom)));
  }
  if (APERCU) {
    await onglet.screenshot({ path: APERCU, fullPage: true });
    console.log("aperçu", APERCU);
  }
  await navigateur.close();
}

main().catch((e) => { console.error(e.message); process.exit(1); });
