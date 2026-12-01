"""手元に残した位置付きのページ（data/geo/<wiki>_<地域>.csv、scripts/geo_dump.py で作る）から、近くのページを探す。

API で1か所ずつ問い合わせる代わりに使う。ページの名前だけは API でまとめて引く（50件ずつ、保存して使い回す）。
ファイルがなければ None を返す（呼ぶ側は API に戻す）。
"""
import csv
import math
import sys
import urllib.parse
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_sources import fetch  # noqa: E402

GEO = Path(__file__).resolve().parent.parent / 'data' / 'geo'
HOST = {'commonswiki': 'commons.wikimedia.org', 'jawiki': 'ja.wikipedia.org'}
_index = {}
_titles = {}


def index(wiki, region='tokyo'):
    """0.01度（約1km）の升目ごとに、ページを入れておく"""
    if (wiki, region) in _index:
        return _index[(wiki, region)]
    f = GEO / f'{wiki}_{region}.csv'
    if not f.exists():
        _index[(wiki, region)] = None
        return None
    grid = defaultdict(list)
    with f.open(encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            lat, lng = float(r['lat']), float(r['lng'])
            grid[(int(lat * 100), int(lng * 100))].append((int(r['page_id']), lat, lng))
    _index[(wiki, region)] = grid
    return grid


def nearby_ids(wiki, lat, lng, radius_m, region='tokyo'):
    grid = index(wiki, region)
    if grid is None:
        return None
    out = []
    ci, cj = int(lat * 100), int(lng * 100)
    for i in range(ci - 1, ci + 2):
        for j in range(cj - 1, cj + 2):
            for pid, a, b in grid.get((i, j), []):
                d = math.hypot((a - lat) * 111000, (b - lng) * 111000 * math.cos(math.radians(lat)))
                if d <= radius_m:
                    out.append(pid)
    return out


def titles(wiki, ids):
    """ページの番号から名前を、50件ずつまとめて引く"""
    need = [i for i in ids if (wiki, i) not in _titles]
    for k in range(0, len(need), 50):
        chunk = need[k:k + 50]
        d = fetch(f'https://{HOST[wiki]}/w/api.php?' + urllib.parse.urlencode({
            'action': 'query', 'format': 'json', 'pageids': '|'.join(map(str, chunk))}))
        for p in d.get('query', {}).get('pages', {}).values():
            _titles[(wiki, int(p.get('pageid', 0)))] = p.get('title', '')
    return [_titles.get((wiki, i), '') for i in ids]
