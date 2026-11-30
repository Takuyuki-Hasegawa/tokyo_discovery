// GitHub Pages ではサイトが /tokyo_discovery/ の下にあるので、リンクは必ずこれを通す
const base = import.meta.env.BASE_URL.replace(/\/$/, '');

export function url(path: string): string {
  return base + (path.startsWith('/') ? path : '/' + path);
}

export function formatDate(d: Date): string {
  return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日`;
}
