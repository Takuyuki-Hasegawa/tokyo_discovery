"""型 C（今も残るもの）の候補を集めて絞る。LLM は使わない。

  python scripts/candidates_c.py

① 集める：data/sources.csv の CKAN の行（区市の文化財一覧など）から、CSV をすべて取る
② 絞る  ：史跡・旧跡・記念碑など、位置（緯度・経度）があるもの
           近くに Commons の写真があるか、Wikipedia の記事があるかを調べて点数にする
出力：data/candidates_c.csv（点数の高い順）

自治体の文化財一覧は、多くが「自治体標準オープンデータセット」の列名（文化財名称・緯度・経度・概要など）。
列名がちがうものは、近い名前の列を探して読む。
"""
import csv
import io
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_sources import fetch, UA, CACHE  # 保存して使い回す仕組みを共有  # noqa: E402
import geo_local  # noqa: E402  手元の位置の一覧（ダンプから）
import urllib.request  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'candidates_c.csv'
BASE = 'https://catalog.data.metro.tokyo.lg.jp'
KEEP = re.compile(r'史跡|旧跡|記念物|遺跡|跡|碑|塚')
DROP = re.compile(r'古文書|絵画|彫刻|工芸|書跡|典籍|仏像|民俗芸能|無形|有形民俗|考古資料|歴史資料|天然記念物|植物|樹|動物')


def get_bytes(url):
    import hashlib
    f = CACHE / ('raw-' + hashlib.sha1(url.encode()).hexdigest()[:16])
    if f.exists():
        return f.read_bytes()
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        b = r.read()
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b)
    return b


def decode(b):
    for enc in ('utf-8-sig', 'cp932'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode('utf-8', 'ignore')


def pick(row, *keys):
    for k in keys:
        for col, v in row.items():
            if col and k in col and v and v.strip():
                return v.strip()
    return ''


def to_float(v):
    try:
        x = float(v)
        return x if x else None
    except (TypeError, ValueError):
        return None


def records():
    src = [r for r in csv.DictReader((ROOT / 'data' / 'sources.csv').open(encoding='utf-8-sig')) if r['origin'] == 'ckan']
    for s in src:
        d = fetch(BASE + '/api/3/action/package_show?' + urllib.parse.urlencode({'id': s['origin_id']}))
        for res in d['result']['resources']:
            if (res.get('format') or '').upper() != 'CSV':
                continue
            try:
                text = decode(get_bytes(res['url']))
            except Exception as e:
                print('  取れない', s['operator'], e, file=sys.stderr)
                continue
            text = text.replace('\r\n', '\n').replace('\r', '\n')  # 改行の書き方がばらばらなのでそろえる
            try:
                table = list(csv.DictReader(io.StringIO(text, newline='')))
            except csv.Error as e:
                print('  読めない CSV', s['operator'], e, file=sys.stderr)
                continue
            for row in table:
                name = pick(row, '文化財名称', '名称', '名前')
                lat, lng = to_float(pick(row, '緯度')), to_float(pick(row, '経度'))
                yield {
                    'name': name, 'kind': pick(row, '文化財分類', '種別', '種類', '分類'), 'type2': pick(row, '種類'),
                    'operator': s['operator'], 'address': pick(row, '所在地_連結表記', '所在地', '住所'),
                    'lat': lat, 'lng': lng, 'summary': pick(row, '概要', '説明'),
                    'url': pick(row, 'URL', 'url'), 'dataset': s['url'], 'license': s['license'],
                }


def nearby_commons(lat, lng, name):
    """近く（150m）の Commons の写真。名前の一部が題名に入っているものだけ。
    手元にダンプから作った一覧（data/geo/）があればそれを使い、なければ API で1か所ずつ問い合わせる"""
    keys = [k for k in re.split(r'[\s・（）()跡碑之の]+', name) if len(k) >= 2]
    ids = geo_local.nearby_ids('commonswiki', lat, lng, 150)
    if ids is not None:
        hits = [t for t in geo_local.titles('commonswiki', ids) if t.startswith('File:')]
        good = [t for t in hits if any(k in t for k in keys)]
        return good, len(hits)
    d = fetch('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'list': 'geosearch', 'gscoord': f'{lat}|{lng}', 'gsradius': 150, 'gslimit': 50, 'gsnamespace': 6}))
    hits = [g['title'] for g in d.get('query', {}).get('geosearch', [])]
    good = [t for t in hits if any(k in t for k in keys)]
    return good, len(hits)


def nearby_wiki(lat, lng, name):
    keys0 = [k for k in re.split(r'[\s・（）()跡碑之の]+', name) if len(k) >= 2]
    ids = geo_local.nearby_ids('jawiki', lat, lng, 300)
    if ids is not None:
        return [t for t in geo_local.titles('jawiki', ids) if any(k in t for k in keys0)]
    d = fetch('https://ja.wikipedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'list': 'geosearch', 'gscoord': f'{lat}|{lng}', 'gsradius': 300, 'gslimit': 20}))
    keys = [k for k in re.split(r'[\s・（）()跡碑之の]+', name) if len(k) >= 2]
    return [g['title'] for g in d.get('query', {}).get('geosearch', []) if any(k in g['title'] for k in keys)]


def main():
    seen, rows = set(), []
    for r in records():
        if not r['name'] or r['lat'] is None or r['lng'] is None:
            continue
        label = r['name'] + ' ' + r['kind'] + ' ' + r['type2']
        if not KEEP.search(label) or DROP.search(r['kind'] + r['type2']):
            continue
        key = (r['name'], round(r['lat'], 3), round(r['lng'], 3))
        if key in seen:
            continue
        seen.add(key)
        rows.append(r)
    print(f'① 位置のある史跡・旧跡など：{len(rows)} 件', file=sys.stderr)
    for i, r in enumerate(rows):
        photos, n_near = nearby_commons(r['lat'], r['lng'], r['name'])
        wiki = nearby_wiki(r['lat'], r['lng'], r['name'])
        r['commons'] = ' | '.join(photos[:3])
        r['wiki'] = ' | '.join(wiki[:2])
        # 点数：写真がある（2）、記事がある（2）、説明が長い（1）
        r['score'] = (2 if photos else 0) + (2 if wiki else 0) + (1 if len(r['summary']) >= 60 else 0)
        if i % 50 == 0:
            print(f'  {i}/{len(rows)}', file=sys.stderr)
        pass  # 間は fetch の中で相手ごとに空ける
    rows.sort(key=lambda r: -r['score'])
    cols = ['score', 'name', 'kind', 'type2', 'operator', 'address', 'lat', 'lng', 'commons', 'wiki', 'summary', 'url', 'dataset', 'license']
    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print('② 点数ごとの数：', dict(sorted(Counter(r['score'] for r in rows).items(), reverse=True)), file=sys.stderr)
    print('出力：', OUT, file=sys.stderr)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
