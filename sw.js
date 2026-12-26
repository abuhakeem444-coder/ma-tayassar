// ما تيسّر — يعمل الموقع بلا اتصال بعد أول زيارة
const V = "mt-v1";
const SHELL = ["/", "/manifest.webmanifest", "/icons/icon-192.png", "/fonts/qpc2/bsml.woff", "/fonts/surahs.woff"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

const put = (req, res) => { if (res && (res.ok || res.type === "opaque")) caches.open(V).then(c => c.put(req, res.clone())); return res; };

self.addEventListener("fetch", e => {
  const r = e.request; if (r.method !== "GET") return;
  const u = new URL(r.url);
  // الصفحة نفسها: الشبكة أولًا لتصل التحديثات، والنسخة المحفوظة عند انقطاع النت
  if (r.mode === "navigate") {
    e.respondWith(fetch(r).then(res => put("/", res)).catch(() => caches.match("/")));
    return;
  }
  // خطوط المصحف وصفحاته والأيقونات: من الذاكرة أولًا لأنها لا تتغير
  const sameStatic = u.origin === location.origin && /^\/(fonts|mushaf|icons|img|tafsir)\//.test(u.pathname);
  const gfonts = u.hostname === "fonts.googleapis.com" || u.hostname === "fonts.gstatic.com";
  if (sameStatic || gfonts) {
    e.respondWith(caches.match(r).then(hit => hit || fetch(r).then(res => put(r, res))));
  }
});
