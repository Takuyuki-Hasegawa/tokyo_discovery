// 全データを JSON で書き出す（仕様 7章：一般的な形式でエクスポート）
import type { APIRoute } from 'astro';
import { getPlaces, getVisibleStories } from '../lib/content';

export const GET: APIRoute = async () => {
  const stories = await getVisibleStories();
  const places = await getPlaces();
  const usedPlaceIds = new Set(stories.flatMap((s) => s.data.places.map((p) => p.id)));

  const body = {
    generated: new Date().toISOString(),
    license: 'CC BY 4.0（独自に作成した文章）。出典の資料はそれぞれの権利者に従う',
    places: [...places.values()]
      .filter((p) => usedPlaceIds.has(p.id))
      .map((p) => ({ id: p.id, ...p.data })),
    stories: stories.map((s) => ({
      id: s.id,
      ...s.data,
      places: s.data.places.map((p) => p.id),
      related: s.data.related.map((r) => r.id),
      body: s.body,
    })),
  };

  return new Response(JSON.stringify(body, null, 2), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
