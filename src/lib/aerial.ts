// 国土地理院の空中写真タイル（出典を書けば利用可：国土地理院コンテンツ利用規約）
// https://maps.gsi.go.jp/development/ichiran.html

export const AERIAL_LAYERS = {
  '1945': { id: 'ort_USA10', ext: 'png', maxZoom: 17, label: '1945〜1950年', note: '米軍撮影' },
  '1960s': { id: 'ort_old10', ext: 'png', maxZoom: 17, label: '1961〜1969年', note: '' },
  '1970s': { id: 'gazo1', ext: 'jpg', maxZoom: 17, label: '1974〜1978年', note: '' },
  now: { id: 'seamlessphoto', ext: 'jpg', maxZoom: 18, label: '現在', note: '全国最新写真' },
} as const;

export type AerialLayer = keyof typeof AERIAL_LAYERS;
export const AERIAL_LAYER_KEYS = Object.keys(AERIAL_LAYERS) as [AerialLayer, ...AerialLayer[]];

export const GSI_CREDIT = '国土地理院 空中写真';
export const GSI_URL = 'https://maps.gsi.go.jp/development/ichiran.html';

export interface Tile {
  src: string;
  left: number; // 中心点からの px
  top: number;
  size: number; // 表示する大きさ（px）。写真がない細かさまで寄るときは、粗いタイルを引き伸ばす
}

// 経緯度を、その寄せ方（zoom）での世界のピクセル座標にする
export function worldPx(lat: number, lng: number, zoom: number): [number, number] {
  const n = 256 * 2 ** zoom;
  const r = (lat * Math.PI) / 180;
  return [((lng + 180) / 360) * n, ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n];
}

// 中心の座標のまわりのタイルを、中心点からの位置つきで返す。
// zoom がその年の写真の細かさを超えるときは、いちばん細かいタイルを引き伸ばして使う（少しぼやける）
export function tilesAround(lat: number, lng: number, zoom: number, layer: AerialLayer): Tile[] {
  const { id, ext, maxZoom } = AERIAL_LAYERS[layer];
  const z = Math.min(zoom, maxZoom);
  const px = 256 * 2 ** (zoom - z);
  const size = px > 256 ? 3 : 5;
  const n = 2 ** z;
  const fx = ((lng + 180) / 360) * n;
  const r = (lat * Math.PI) / 180;
  const fy = ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n;
  const cx = Math.floor(fx);
  const cy = Math.floor(fy);
  const half = Math.floor(size / 2);
  const tiles: Tile[] = [];
  for (let dy = -half; dy <= half; dy++) {
    for (let dx = -half; dx <= half; dx++) {
      tiles.push({
        src: `https://cyberjapandata.gsi.go.jp/xyz/${id}/${z}/${cx + dx}/${cy + dy}.${ext}`,
        left: Math.round((cx + dx - fx) * px),
        top: Math.round((cy + dy - fy) * px),
        size: px,
      });
    }
  }
  return tiles;
}
