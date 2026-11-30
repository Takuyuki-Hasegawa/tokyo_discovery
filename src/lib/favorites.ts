// お気に入り。サーバーもアカウントも使わず、見ている人の端末（localStorage）にだけ残す。
const KEY = 'tokyo-discovery:favorites';

export function getFavorites(): Set<string> {
  try {
    return new Set(JSON.parse(localStorage.getItem(KEY) ?? '[]'));
  } catch {
    return new Set();
  }
}

export function toggleFavorite(id: string): boolean {
  const favs = getFavorites();
  const on = !favs.has(id);
  if (on) favs.add(id);
  else favs.delete(id);
  localStorage.setItem(KEY, JSON.stringify([...favs]));
  // 同じページのほかのボタンや一覧にも知らせる
  window.dispatchEvent(new CustomEvent('favorites-change'));
  return on;
}
