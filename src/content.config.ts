// コンテンツの形の定義。ここに合わないデータがあるとビルドが止まる。
import { defineCollection, reference } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';
import { AERIAL_LAYER_KEYS } from './lib/aerial';

export const GENRES = [
  '歴史',
  '建築',
  '地形',
  '文化',
  '人物',
  '出来事',
  '街の変遷',
  '隠れた名所',
] as const;

// 主張の確かさ（仕様 6章「情報の信頼性」）
export const CLAIM_TYPES = {
  fact: '確認できた事実',
  interpretation: '資料からの解釈',
  legend: '言い伝え',
  unverified: '未確認',
} as const;

// draft: 出さない / review: 「確認中」付きで出す / published: 普通に出す
export const STATUSES = ['draft', 'review', 'published'] as const;

const places = defineCollection({
  loader: glob({ pattern: '**/*.json', base: './content/places' }),
  schema: z.object({
    name: z.string(),
    area: z.string(), // 例: 明大前
    address: z.string(),
    lat: z.number().min(-90).max(90),
    lng: z.number().min(-180).max(180),
    // exact: 地点が確定 / approximate: おおよそ（現地で確認する）
    precision: z.enum(['exact', 'approximate']).default('exact'),
    note: z.string().optional(),
  }),
});

const source = z.object({
  id: z.string(),
  title: z.string(),
  publisher: z.string().optional(),
  author: z.string().optional(),
  published: z.coerce.date().optional(),
  url: z.url().optional(),
  accessed: z.coerce.date(), // 確認日
});

const claim = z.object({
  text: z.string(),
  type: z.enum(Object.keys(CLAIM_TYPES) as [keyof typeof CLAIM_TYPES]),
  sources: z.array(z.string()).default([]),
});

// 場面：写真＋短い文。上から順にめくって読む
const AERIAL = z.enum(AERIAL_LAYER_KEYS);
const scene = z.discriminatedUnion('kind', [
  // 空中写真（国土地理院）。場所の座標を中心に切り出す
  z.object({
    kind: z.literal('aerial'),
    layer: AERIAL,
    place: reference('places'),
    zoom: z.number().int().min(14).max(17).default(17),
    caption: z.string(),
  }),
  // 昔と今の空中写真を、つまみで見比べる
  z.object({
    kind: z.literal('compare'),
    before: AERIAL,
    after: AERIAL,
    place: reference('places'),
    zoom: z.number().int().min(14).max(17).default(17),
    caption: z.string(),
  }),
  // 写真（自分で撮ったもの、または利用条件を確かめたもの）
  z.object({
    kind: z.literal('photo'),
    src: z.string(),
    alt: z.string(),
    credit: z.string(),
    license: z.string(),
    source_url: z.url().optional(),
    year: z.string().optional(),
    caption: z.string(),
  }),
  // AI による想像図。実際の記録と取り違えないよう、もとにした資料と作り方を必ず残す
  z.object({
    kind: z.literal('ai'),
    src: z.string(),
    alt: z.string(),
    year: z.string(),
    caption: z.string(),
    model: z.string(),
    prompt: z.string(),
    based_on: z.array(z.string()).min(1), // sources の id
  }),
  // 年表
  z.object({
    kind: z.literal('timeline'),
    caption: z.string().optional(),
    items: z.array(z.object({ year: z.string(), text: z.string() })).min(2),
  }),
]);

const stories = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './content/stories' }),
  schema: z
    .object({
      title: z.string(),
      hook: z.string().max(120), // 導入文は短く
      genres: z.array(z.enum(GENRES)).min(1),
      era: z.object({
        label: z.string(),
        from: z.number().int().optional(),
        to: z.number().int().optional(),
      }),
      places: z.array(reference('places')).min(1),
      scenes: z.array(scene).min(1),
      visit_tips: z.array(z.string()).default([]),
      claims: z.array(claim).min(1),
      sources: z.array(source).min(1),
      related: z.array(reference('stories')).default([]),
      status: z.enum(STATUSES),
      author: z.string(),
      created: z.coerce.date(),
      updated: z.coerce.date(),
      feature_date: z.coerce.date().optional(), // 今日の発見に出す日を指定したいとき
    })
    .superRefine((s, ctx) => {
      const ids = new Set(s.sources.map((x) => x.id));
      s.scenes.forEach((sc, i) => {
        if (sc.kind !== 'ai') return;
        sc.based_on.forEach((id) => {
          if (!ids.has(id)) {
            ctx.addIssue({
              code: 'custom',
              path: ['scenes', i, 'based_on'],
              message: `AI 想像図のもとにした出典 "${id}" が sources にありません`,
            });
          }
        });
      });
      s.claims.forEach((c, i) => {
        c.sources.forEach((id) => {
          if (!ids.has(id)) {
            ctx.addIssue({
              code: 'custom',
              path: ['claims', i, 'sources'],
              message: `出典 "${id}" が sources にありません`,
            });
          }
        });
        if (c.type !== 'unverified' && c.type !== 'legend' && c.sources.length === 0) {
          ctx.addIssue({
            code: 'custom',
            path: ['claims', i, 'sources'],
            message: '事実・解釈には出典が必要です（なければ unverified にする）',
          });
        }
      });
    }),
});

export const collections = { places, stories };
