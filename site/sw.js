// Service worker : l'interface marche hors ligne, les données sont prises en priorité sur le réseau.
const V = 156;
const CACHE = "veille-v" + V;
const SHELL = ["./", "index.html", `style.css?v=${V}`, `i18n.js?v=${V}`, `app.js?v=${V}`, `lg.js?v=${V}`, `icons/logo.png?v=${V}`, "manifest.webmanifest"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  // réseau d'abord (données et interface à jour), cache en secours hors ligne
  e.respondWith(
    // la page (pré-remplie à chaque mise à jour) est toujours redemandée au serveur, jamais servie depuis le cache HTTP,
    // pour rester assortie aux données
    (e.request.mode === "navigate" ? fetch(url.href, { cache: "no-cache", credentials: "same-origin" }) : fetch(e.request)).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(e.request, copy));
      return res;
    }).catch(() => caches.match(e.request, { ignoreSearch: true }))
  );
});
