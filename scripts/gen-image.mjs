// AI の想像図を1枚作る（Cloudflare Workers AI の FLUX.1 schnell。無料枠あり）。
// 使い方: node scripts/gen-image.mjs <出力名> "<指示文（英語がおすすめ）>"
// 例:     node scripts/gen-image.mjs meidaimae-1947 "A street-level photo of ..."
// キーはリポジトリ直下の .env から読む（.env は GitHub に上げない）。
//   CLOUDFLARE_API_TOKEN=...   （権限は Workers AI の Read / Write だけ）
//   CLOUDFLARE_ACCOUNT_ID=...
import { writeFileSync, mkdirSync } from 'node:fs';

process.loadEnvFile('.env');
const { CLOUDFLARE_API_TOKEN: token, CLOUDFLARE_ACCOUNT_ID: account } = process.env;
if (!token || !account) throw new Error('.env に CLOUDFLARE_API_TOKEN と CLOUDFLARE_ACCOUNT_ID を書いてください');

const MODEL = '@cf/black-forest-labs/flux-1-schnell';
const [name, prompt] = process.argv.slice(2);
if (!name || !prompt) {
  console.error('使い方: node scripts/gen-image.mjs <出力名> "<指示文>"');
  process.exit(1);
}

const res = await fetch(`https://api.cloudflare.com/client/v4/accounts/${account}/ai/run/${MODEL}`, {
  method: 'POST',
  headers: { 'content-type': 'application/json', authorization: `Bearer ${token}` },
  body: JSON.stringify({ prompt, steps: 8 }),
});
const json = await res.json();
if (!res.ok || !json.result?.image) throw new Error(`${res.status} ${JSON.stringify(json.errors ?? json).slice(0, 500)}`);

mkdirSync('public/images/ai', { recursive: true });
const out = `public/images/ai/${name}.jpg`;
writeFileSync(out, Buffer.from(json.result.image, 'base64'));
console.log(`保存: ${out}（${MODEL}）`);
