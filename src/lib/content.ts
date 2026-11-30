import { getCollection, type CollectionEntry } from 'astro:content';

export type Story = CollectionEntry<'stories'>;
export type Place = CollectionEntry<'places'>;

// 場所・関連ストーリーの参照先が存在するか確かめる。
// Astro は存在しない参照をログに出すだけでビルドを通してしまうので、ここで止める。
async function checkReferences(stories: Story[]) {
  const placeIds = new Set((await getCollection('places')).map((p) => p.id));
  const storyIds = new Set(stories.map((s) => s.id));
  const errors: string[] = [];
  for (const s of stories) {
    for (const p of s.data.places) {
      if (!placeIds.has(p.id)) errors.push(`${s.id}: 場所 "${p.id}" が content/places にありません`);
    }
    for (const sc of s.data.scenes) {
      if ((sc.kind === 'aerial' || sc.kind === 'compare') && !placeIds.has(sc.place.id)) {
        errors.push(`${s.id}: 場面の場所 "${sc.place.id}" が content/places にありません`);
      }
    }
    for (const r of s.data.related) {
      if (!storyIds.has(r.id)) errors.push(`${s.id}: 関連ストーリー "${r.id}" が content/stories にありません`);
    }
  }
  if (errors.length) throw new Error('コンテンツの参照エラー:\n' + errors.join('\n'));
}

// 下書きはサイトに出さない（確認待ちは「確認中」付きで出す）
export async function getVisibleStories(): Promise<Story[]> {
  const all = await getCollection('stories');
  await checkReferences(all);
  return all
    .filter((s) => s.data.status !== 'draft')
    .sort((a, b) => a.id.localeCompare(b.id));
}

export async function getPlaces(): Promise<Map<string, Place>> {
  const places = await getCollection('places');
  return new Map(places.map((p) => [p.id, p]));
}
