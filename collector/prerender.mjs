// Pré-remplit la page au déploiement : on fait tourner le vrai app.js dans un navigateur simulé (jsdom) sur les données
// du jour, pour chaque langue (FR, EN), chaque veille (Cyber, IA) et chaque vue (À la une, Tout le fil), et on glisse le
// résultat dans index.html.
// Le script de fin de page (index.html) pose la bonne version avant le premier affichage. Usage : node prerender.mjs _site
import fs from "node:fs";
import path from "node:path";
import { JSDOM, VirtualConsole } from "jsdom";

const dir = path.resolve(process.argv[2] || "_site");
const file = (p) => path.join(dir, p.replace(/^\.?\//, "").split("?")[0]);
const htmlPath = file("index.html");
const html = fs.readFileSync(htmlPath, "utf8");
const IDS = ["cats", "listTitle", "listCount", "list", "pager", "dist", "brief", "kev"];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const vc = new VirtualConsole();
vc.on("jsdomError", (e) => { if (!/Not implemented|Could not parse CSS/.test(e.message)) console.error("jsdom:", e.message); });
// scripts externes : seul app.js nous intéresse (lg.js et le service worker sont inutiles ici)
const page = html.replace(/<script src="(app\.js)[^"]*"><\/script>/, () => `<script>${fs.readFileSync(file("app.js"), "utf8")}</script>`)
  .replace(/<script src="(i18n\.js)[^"]*"><\/script>/, () => `<script>${fs.readFileSync(file("i18n.js"), "utf8")}</script>`)
  .replace(/<script src="lg\.js[^"]*"><\/script>/, "");
const dom = new JSDOM(page, {
  url: "https://example.org/veille/#cyber", runScripts: "dangerously", pretendToBeVisual: true, virtualConsole: vc,
  beforeParse(w) {
    w.fetch = async (u) => { const t = fs.readFileSync(file(String(u)), "utf8"); return { ok: true, json: async () => JSON.parse(t), text: async () => t }; };
    Object.defineProperty(w.navigator, "language", { value: "fr-FR" });
    w.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
    w.scrollTo = () => {};
    w.Element.prototype.scrollTo = function () {};
    w.Element.prototype.scrollIntoView = function () {};
    w.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
    w.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
    Object.defineProperty(w.document, "fonts", { value: { ready: Promise.resolve(), load: async () => [] } });
  },
});
const w = dom.window, d = w.document;
for (let i = 0; i < 100 && d.querySelector(".listhead.wait"); i++) await sleep(50);
if (d.querySelector(".listhead.wait")) throw new Error("app.js n'a pas fini de charger les données");

const items = JSON.parse(fs.readFileSync(file("data/items.json"), "utf8"));
const out = { generated: items.generated };
for (const lang of ["fr", "en"]) {
  d.querySelector(`.lng[data-lang="${lang}"]`).click();
  if (w.UI !== lang) throw new Error(`langue ${lang} non appliquée`);
  out[lang] = {};
  for (const dm of ["cyber", "ia"]) {
    out[lang][dm] = {};
    for (const view of ["une", "tout"]) {
      d.querySelector(`.switch button[data-domain="${dm}"]`).click();
      d.querySelector(`#views button[data-view="${view}"]`).click();
      await sleep(30);
      const snap = {};
      for (const id of IDS) snap[id] = d.getElementById(id).innerHTML.replace(/ style="--[id]:[^"]*"/g, "");
      const pg = d.getElementById("pager"); snap.pages = pg.hidden ? 0 : +pg.dataset.n || 0;
      out[lang][dm][view] = snap;
    }
  }
}
const json = JSON.stringify(out).replace(/</g, "\\u003c");
const res = html.replace("<!--PRE-->", `<script type="application/json" id="pre">${json}</script>`);
if (res === html) throw new Error("repère <!--PRE--> introuvable dans index.html");
fs.writeFileSync(htmlPath, res);
console.log(`page pré-remplie : ${(json.length / 1024).toFixed(0)} Ko`);
w.close();
process.exit(0);
