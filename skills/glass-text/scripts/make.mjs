#!/usr/bin/env node
// Writes one glass title into a HyperFrames project and prints what index.html needs.
//   node make.mjs --project <dir> --text "Let’s bring your | *creative* ideas" [options]
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const PRESETS = {
  gold: { tint: "#fbdc93", shimmer: "#ffbd99", light: "#fff7e1", shade: "#ce882f" },
  "rose-gold": { tint: "#f6c3b1", shimmer: "#ff9fb0", light: "#fff0ea", shade: "#b4604f" },
  ice: { tint: "#bfe3ff", shimmer: "#b9b5ff", light: "#f4fbff", shade: "#3f7fb5" },
  emerald: { tint: "#8fe3bd", shimmer: "#9fd8ff", light: "#effff6", shade: "#1f7d58" },
  violet: { tint: "#cdb4ff", shimmer: "#ff9fe6", light: "#f8f2ff", shade: "#6038b8" },
  pink: { tint: "#f45cf0", shimmer: "#ff8ad0", light: "#ffd9fb", shade: "#a312a0" },
  clear: { tint: "#eef2f6", shimmer: "#d5dcff", light: "#ffffff", shade: "#7d8896" },
  smoke: { tint: "#6d7480", shimmer: "#8a86b8", light: "#dfe5ee", shade: "#1d222b" },
};
// Newsreader ships with the skill; the rest are bundled with HyperFrames.
const FONTS = ["Newsreader", "Playfair Display", "EB Garamond", "Montserrat", "Poppins", "Outfit", "Oswald", "Archivo Black"];

const arg = {};
const KNOWN = ["project", "text", "id", "preset", "tint", "shimmer", "light", "shade", "opacity", "depth", "font", "font-file", "font-file-italic", "weight", "accent-weight", "size", "y", "start", "duration", "hold", "force"];
for (let i = 2; i < process.argv.length; i++) {
  const k = process.argv[i].replace(/^--/, "");
  if (!process.argv[i].startsWith("--") || !KNOWN.includes(k)) die(`unknown option ${process.argv[i]}. Options: ${KNOWN.map((x) => "--" + x).join(" ")}`);
  arg[k] = k === "hold" || k === "force" ? true : process.argv[++i];
}
function die(m) { console.error(m); process.exit(1); }
const hexOf = (v, n) => (/^#[0-9a-f]{6}$/i.test(v) ? v : die(`--${n} needs a colour like #fbdc93, got ${v}`));
const num = (v, d, n, lo, hi) => { const x = v === undefined ? d : Number(v); return x >= lo && x <= hi ? x : die(`--${n} needs a number from ${lo} to ${hi}, got ${v}`); };
const esc = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

const project = path.resolve(arg.project || ".");
const indexFile = path.join(project, "index.html");
if (!fs.existsSync(indexFile)) die(`no index.html in ${project}: pass --project <the HyperFrames project folder>`);
if (!arg.text) die('--text is required, e.g. --text "Let’s bring your | *creative* ideas" ( | is a new line, *word* is italic)');
const index = fs.readFileSync(indexFile, "utf8");
const W = Number((index.match(/data-width="(\d+)"/) || [])[1]) || 1920;
const H = Number((index.match(/data-height="(\d+)"/) || [])[1]) || 1080;
const id = arg.id || "glass-title";
if (!/^[a-z][a-z0-9-]*$/.test(id)) die("--id is lower-case letters, digits and dashes");
const out = path.join(project, "compositions", `${id}.html`);
if (fs.existsSync(out) && !arg.force) die(`compositions/${id}.html already exists: pass another --id, or --force to replace it`);

if (arg.preset && !PRESETS[arg.preset]) die(`--preset is one of ${Object.keys(PRESETS).join(", ")}`);
// one glass colour is enough: the other three are worked out from it
function fromTint(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn, l = (mx + mn) / 2;
  const s = d ? d / (1 - Math.abs(2 * l - 1)) : 0;
  const h = !d ? 0 : mx === r ? ((g - b) / d + 6) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  const out = (hh, ss, ll) => "#" + [0, 8, 4].map((n) => {
    const k = (n + ((hh * 60 + 360) % 360) / 30) % 12;
    return Math.round(255 * (ll - ss * Math.min(ll, 1 - ll) * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, "0");
  }).join("");
  return { tint: hex, shimmer: out(h - 0.45, s, Math.min(0.82, l + 0.04)), light: out(h, s * 0.8, Math.max(0.93, l)), shade: out(h - 0.15, s * 0.75, l * 0.52) };
}
const col = !arg.preset && arg.tint ? fromTint(hexOf(arg.tint, "tint")) : { ...PRESETS[arg.preset || "gold"] };
for (const k of Object.keys(col)) if (arg[k]) col[k] = hexOf(arg[k], k);
const opacity = num(arg.opacity, 0.5, "opacity", 0, 1);
const depth = num(arg.depth, 0, "depth", 0, 1);
const y = num(arg.y, 50, "y", 0, 100);
const size = num(arg.size, Math.round(Math.min(W * 0.1407, H * 0.24)), "size", 20, 900);
const font = arg.font || "Newsreader";
if (arg["font-file-italic"] && !arg["font-file"]) die("--font-file-italic goes with --font-file");
if (!FONTS.includes(font) && !arg["font-file"]) die(`"${font}" is not one of ${FONTS.join(", ")}: give its file with --font-file <path.ttf|otf|woff2>`);
const weight = num(arg.weight, font === "Newsreader" ? 560 : 600, "weight", 100, 900);
const accentWeight = num(arg["accent-weight"], font === "Newsreader" ? 500 : weight, "accent-weight", 100, 900);

// fonts → project assets/fonts
const fontsDir = path.join(project, "assets", "fonts");
fs.mkdirSync(fontsDir, { recursive: true });
const copy = (from) => {
  const name = path.basename(from).replace(/[^\w.-]+/g, "-");
  if (!fs.existsSync(from)) die(`no font file at ${from}`);
  if (path.resolve(from) !== path.join(fontsDir, name)) fs.copyFileSync(from, path.join(fontsDir, name));
  return name;
};
const face = (family, file, style, w) => `    @font-face {\n      font-family: "${family}";\n      src: url("assets/fonts/${file}");\n      font-weight: ${w};\n      font-style: ${style};\n    }`;
const faces = [
  face("Newsreader", copy(path.join(HERE, "fonts", "Newsreader-Roman.ttf")), "normal", "200 800"),
  face("Newsreader", copy(path.join(HERE, "fonts", "Newsreader-Italic.ttf")), "italic", "200 800"),
];
const families = [...FONTS];
if (arg["font-file"]) {
  faces.push(face(font, copy(path.resolve(arg["font-file"])), "normal", "100 900"));
  if (arg["font-file-italic"]) faces.push(face(font, copy(path.resolve(arg["font-file-italic"])), "italic", "100 900"));
  if (!families.includes(font)) families.unshift(font);
}

// words
const vars = [];
let n = 0;
const rows = arg.text.split("|").map((l) => l.trim()).filter(Boolean);
if (!rows.length) die("--text has no words");
const anyAccent = /\*[^*]+\*/.test(arg.text);
const lines = rows.map((row) => {
  const big = !anyAccent || /\*[^*]+\*/.test(row);
  let on = false;
  const words = row.split(/\s+/).map((raw) => {
    let t = raw;
    if (t.startsWith("*")) { on = true; t = t.slice(1); }
    const accent = on;
    const close = t.match(/\*([^\w*]*)$/);
    if (close) { on = false; t = t.slice(0, close.index) + close[1]; }
    n++;
    vars.push({ id: `${id}-w${n}`, type: "string", label: `Word ${n}${accent ? " (italic)" : ""}`, default: t });
    return `          <span id="${id}-word${n}" class="${id}-word${accent ? ` ${id}-accent` : ""}"><span class="${id}-ghost" data-layout-ignore data-var-text="${id}-w${n}">${esc(t)}</span></span>`;
  });
  return `        <div class="${id}-line" data-big="${big ? 1 : 0}">\n${words.join("\n")}\n        </div>`;
});
vars.push(
  { id: `${id}-tint`, type: "color", label: "Glass color", default: col.tint },
  { id: `${id}-shimmer`, type: "color", label: "Color it shifts to", default: col.shimmer },
  { id: `${id}-light`, type: "color", label: "Highlights", default: col.light },
  { id: `${id}-shade`, type: "color", label: "Dark edges", default: col.shade },
  { id: `${id}-opacity`, type: "number", label: "Opacity (0 clear, 1 solid)", default: opacity, min: 0, max: 1, step: 0.05 },
  { id: `${id}-depth`, type: "number", label: "Depth for light footage", default: depth, min: 0, max: 1, step: 0.05 },
  { id: `${id}-font`, type: "enum", label: "Font", default: font, options: families.map((f) => ({ value: f, label: f })) },
);

const fill = {
  ID: id, W, H, SIZE: size, Y: y, FONT: `"${font}"`, WEIGHT: weight, ACCENT_WEIGHT: accentWeight,
  TINT: col.tint, SHIMMER: col.shimmer, LIGHT: col.light, SHADE: col.shade, OPACITY: opacity, DEPTH: depth,
  FONT_FACES: faces.join("\n"),
  FONT_BANK: families.map((f, i) => `.${id}-font${i} { font-family: "${f}"; }`).join("\n    "),
  LINES: lines.join("\n"),
};
const html = fs.readFileSync(path.join(HERE, "template", "glass-text.tpl"), "utf8").replace(/\{\{(\w+)\}\}/g, (m, k) => (k in fill ? String(fill[k]) : die(`template has an unknown ${m}`)));
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, html);

const start = num(arg.start, 0, "start", 0, 1e6), dur = num(arg.duration, 5, "duration", 0.5, 1e6);
console.log(`Wrote compositions/${id}.html (${W}x${H}, ${n} words, ${font}).

1. Add these to the array in <html data-composition-variables='[ ... ]'> of index.html:
${vars.map((v) => "  " + JSON.stringify(v).replace(/'/g, "&#39;")).join(",\n")}

2. Add inside the root element, after any video it should bend (set data-track-index to a free lane):
  <div id="${id}" data-composition-id="${id}" data-composition-src="compositions/${id}.html"
       data-start="${start}" data-duration="${dur}" data-track-index="1" data-track-kind="graphics"
       ${arg.hold ? 'data-glass-hold="true" ' : ""}data-width="${W}" data-height="${H}" style="z-index: 100"></div>

3. Raise the root's data-duration to at least ${start + dur}. For a transparent overlay, html and body need background: transparent.`);
