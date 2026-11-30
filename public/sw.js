// オフラインでも、一度開いたページと写真は見られるようにする。
// ページ：まずネットから取り、つながらなければ前に保存したもの。
// 写真・スクリプトなど：保存したものをすぐ出し、裏で新しいものに入れ替える。
// 地図タイルなどほかのサイトのものは保存しない（量が多く、利用条件もあるため）。
const CACHE = 'tokyo-discovery-v1';
const SCOPE = new URL(self.registration.scope).pathname; // 例: /tokyo_discovery/

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE).then((c) => c.addAll([SCOPE, `${SCOPE}stories/`, `${SCOPE}map/`])).then(() => self.skipWaiting()),
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  const u = new URL(req.url);
  if (req.method !== 'GET' || u.origin !== location.origin || !u.pathname.startsWith(SCOPE)) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
          return res;
        })
        .catch(() => caches.match(req).then((r) => r ?? caches.match(SCOPE))),
    );
    return;
  }

  e.respondWith(
    caches.open(CACHE).then(async (c) => {
      const cached = await c.match(req);
      const fresh = fetch(req)
        .then((res) => {
          if (res.ok) c.put(req, res.clone());
          return res;
        })
        .catch(() => cached);
      return cached ?? fresh;
    }),
  );
});
