"""出典の元（博物館・資料館・データベースなど）の一覧 data/sources.csv を作る。

地域の設定ファイルを差し替えれば、ほかの県・ほかの国でも同じ手順で作れる。

使い方:
  python scripts/collect_sources.py regions/tokyo.json

集める元:
  1. Wikidata   … 地域の中にある博物館・美術館・資料館・図書館など（世界共通）
  2. CKAN       … 自治体のオープンデータカタログ（世界で広く使われている仕組み）
  3. 手で足す行 … data/sources_seed.csv（国や世界のデータベース。Commons・国土地理院など）

もう一度流しても、手で埋めた列（利用条件・確かめた日・使った回数など）は消えない。
取ったデータは data/cache/ に保存し、同じ問い合わせを二度しない（--refresh で取り直す）。
"""
import csv
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import fetchlog

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / 'data' / 'cache'
OUT = ROOT / 'data' / 'sources.csv'
SEED = ROOT / 'data' / 'sources_seed.csv'
from ua import UA  # 名乗り（連絡先は .env から）

COLS = ['id', 'name', 'kind', 'operator', 'pref', 'city', 'url', 'archive_url', 'api', 'has', 'types',
        'license', 'commercial', 'license_url', 'checked', 'used', 'hits', 'origin', 'origin_id', 'lat', 'lng', 'memo']
# 手で埋める列。もう一度流しても上書きしない
MANUAL = ['archive_url', 'api', 'has', 'types', 'license', 'commercial', 'license_url', 'checked', 'used', 'hits', 'memo']
REFRESH = '--refresh' in sys.argv

# 相手ごとに、問い合わせのあいだを空ける秒数（断られないため。docs/timing.md の「断られないペース」で見直す）
HOST_GAP = {'commons.wikimedia.org': 2.0, 'ja.wikipedia.org': 1.0, 'en.wikipedia.org': 1.0, 'query.wikidata.org': 60.0}
_last = {}


def pace(url):
    host = urllib.parse.urlparse(url).hostname
    gap = HOST_GAP.get(host, 0)
    wait = _last.get(host, 0) + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.time()


def fetch(url, data=None):
    """取ったものは保存して使い回す（再現性と、問い合わせを減らすため）"""
    key = hashlib.sha1((url + (data.decode() if data else '')).encode()).hexdigest()[:16]
    f = CACHE / f'{key}.json'
    if f.exists() and not REFRESH:
        fetchlog.log(url, True, 200, 0, cache=True)
        return json.loads(f.read_text(encoding='utf-8'))
    for i in range(6):
        pace(url)
        t0 = time.time()
        try:
            req = urllib.request.Request(url, data=data, headers={**UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=180) as r:
                d = json.load(r)
            fetchlog.log(url, True, 200, (time.time() - t0) * 1000)
            CACHE.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
            return d
        except Exception as e:
            ms = (time.time() - t0) * 1000
            if i == 5:
                fetchlog.log(url, False, getattr(e, 'code', 0) or 0, ms)
                raise
            print('  やり直し', type(e).__name__, e, file=sys.stderr)
            # 429 は「待って」の合図。Wikidata は混んでいると1分に1回までになる
            wait = 65 if getattr(e, 'code', None) == 429 else 10 * (i + 1)
            ra = getattr(e, 'headers', None) and e.headers.get('Retry-After')
            if ra and ra.isdigit():
                wait = int(ra) + 2
            fetchlog.log(url, False, getattr(e, 'code', 0) or 0, ms, wait_ms=wait * 1000)
            time.sleep(wait)


def commercial_from(lic):
    l = (lic or '').lower()
    if not l:
        return ''
    if 'nc' in l.replace('non-commercial', 'nc') or '非営利' in l:
        return '×'
    if any(k in l for k in ('cc-by', 'cc by', 'cc0', 'public domain', 'pdm', 'creative commons attribution', '表示')):
        return '○'
    return '不明'


def from_wikidata(cfg):
    area = cfg['wikidata_area']
    types = cfg['wikidata_types']
    values = ' '.join(f'wd:{q}' for q in types)
    lang = cfg.get('lang', 'ja')
    q = f'''SELECT ?s ?t ?tLabel ?sLabel ?web ?coord ?cityLabel ?opLabel WHERE {{
  VALUES ?t {{ {values} }}
  ?s wdt:P31 ?t ; wdt:P131/wdt:P131* wd:{area} .
  OPTIONAL {{ ?s wdt:P856 ?web }}
  OPTIONAL {{ ?s wdt:P625 ?coord }}
  OPTIONAL {{ ?s wdt:P131 ?city }}
  OPTIONAL {{ ?s wdt:P137 ?op }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "{lang},en". }}
}}'''
    d = fetch('https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': q, 'format': 'json'}))
    rows = {}
    for b in d['results']['bindings']:
        qid = b['s']['value'].rsplit('/', 1)[-1]
        g = lambda k: b.get(k, {}).get('value', '')
        lat = lng = ''
        if g('coord').startswith('Point('):
            lng, lat = g('coord')[6:-1].split()
        r = rows.setdefault(qid, {
            'id': f'wd-{qid}', 'name': g('sLabel'), 'kind': g('tLabel'), 'operator': g('opLabel'),
            'pref': cfg['pref'], 'city': g('cityLabel'), 'url': g('web'), 'origin': 'wikidata', 'origin_id': qid,
            'lat': lat, 'lng': lng,
        })
        # 同じ施設が複数の種類に入っているときは、種類をつなげる
        k = g('tLabel')
        if k not in r['kind'].split('・'):
            r['kind'] += '・' + k
    return list(rows.values())


def from_ckan(cfg):
    base = cfg['ckan']
    rows = {}
    for word in cfg['ckan_queries']:
        start = 0
        while True:
            d = fetch(base + '/api/3/action/package_search?' + urllib.parse.urlencode({'q': word, 'rows': 100, 'start': start}))
            res = d['result']['results']
            for p in res:
                # CKAN の検索はあいまいで、関係ないもの（統計など）まで返す。題名かタグに検索語があるものだけ残す
                tags = ' '.join(t.get('name', '') for t in p.get('tags', []))
                if word not in p.get('title', '') + ' ' + tags:
                    continue
                lic = p.get('license_title') or p.get('license_id') or ''
                rows[p['id']] = {
                    'id': f"ckan-{p['name']}"[:80], 'name': p['title'], 'kind': 'オープンデータ',
                    'operator': (p.get('organization') or {}).get('title', ''), 'pref': cfg['pref'], 'city': '',
                    'url': f"{base}/dataset/{p['name']}", 'origin': 'ckan', 'origin_id': p['id'],
                    'license': lic, 'commercial': commercial_from(lic), 'license_url': p.get('license_url') or '',
                    'api': 'CKAN', 'has': '／'.join(sorted({(r.get('format') or '').upper() for r in p.get('resources', []) if r.get('format')})),
                    'memo': f'検索語：{word}',
                }
            start += len(res)
            if not res or start >= d['result']['count']:
                break
            time.sleep(1)
    return list(rows.values())


def main():
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    old = {}
    if OUT.exists():
        with OUT.open(encoding='utf-8-sig', newline='') as f:
            old = {r['id']: r for r in csv.DictReader(f)}
    rows = []
    # Wikidata は混んでいると長く待たされる。--skip-wikidata か、取れなかったときは、前に取った行を残して先へ進む
    if '--skip-wikidata' in sys.argv:
        print('Wikidata は飛ばす（前に取った行は残す）', file=sys.stderr)
        rows += [r for r in old.values() if r.get('origin') == 'wikidata']
    else:
        print('Wikidata …', file=sys.stderr)
        try:
            rows += from_wikidata(cfg)
        except Exception as e:
            print(f'  Wikidata が取れなかった（{type(e).__name__}）。前に取った行を残す', file=sys.stderr)
            rows += [r for r in old.values() if r.get('origin') == 'wikidata']
    print('CKAN …', file=sys.stderr)
    rows += from_ckan(cfg)
    if SEED.exists():
        with SEED.open(encoding='utf-8-sig', newline='') as f:
            rows += [dict(r, origin='seed') for r in csv.DictReader(f)]
    merged = {}
    for r in rows:
        r = {c: r.get(c, '') for c in COLS}
        o = old.get(r['id'])
        if o:  # 手で埋めた列は残す
            for c in MANUAL:
                if o.get(c):
                    r[c] = o[c]
        merged[r['id']] = r
    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for k in sorted(merged):
            w.writerow(merged[k])
    # 数を出す（振り返りの記録に使う）
    from collections import Counter
    c = Counter(r['origin'] for r in merged.values())
    k = Counter(r['kind'] for r in merged.values())
    print(f"{date.today()} {cfg['id']}: 全 {len(merged)} 行", dict(c))
    print('種類:', dict(k.most_common(12)))
    print('利用条件が埋まった行:', sum(1 for r in merged.values() if r['license']))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
