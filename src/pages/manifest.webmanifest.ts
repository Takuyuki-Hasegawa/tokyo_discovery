// ホーム画面に追加したときの名前・アイコン・色。
import { url } from '../lib/url';

export function GET() {
  const manifest = {
    name: '東京の発見',
    short_name: '東京の発見',
    description: 'いつもの街に、知らなかった面白さを。',
    lang: 'ja',
    start_url: url('/'),
    scope: url('/'),
    display: 'standalone',
    background_color: '#faf8f4',
    theme_color: '#faf8f4',
    icons: [
      { src: url('/icons/icon-192.png'), sizes: '192x192', type: 'image/png', purpose: 'any maskable' },
      { src: url('/icons/icon-512.png'), sizes: '512x512', type: 'image/png', purpose: 'any maskable' },
    ],
  };
  return new Response(JSON.stringify(manifest, null, 2), {
    headers: { 'content-type': 'application/manifest+json' },
  });
}
