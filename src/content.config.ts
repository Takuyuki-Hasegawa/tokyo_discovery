// コンテンツの形の定義。ここに合わないデータがあるとビルドが止まる。
import { defineCollection, reference } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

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

const image = z.object({
  src: z.string(),
  alt: z.string(),
  credit: z.string(),
  license: z.string(),
  source_url: z.url().optional(),
});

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
      visit_tips: z.array(z.string()).default([]),
      claims: z.array(claim).min(1),
      sources: z.array(source).min(1),
      images: z.array(image).default([]),
      related: z.array(reference('stories')).default([]),
      status: z.enum(STATUSES),
      author: z.string(),
      created: z.coerce.date(),
      updated: z.coerce.date(),
      feature_date: z.coerce.date().optional(), // 今日の発見に出す日を指定したいとき
    })
    .superRefine((s, ctx) => {
      const ids = new Set(s.sources.map((x) => x.id));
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
