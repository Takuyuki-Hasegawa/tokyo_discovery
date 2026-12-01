"""発見を書くときの下調べ。LLM を使わずに、輪郭と写真の候補を集める。

使い方:
  python scripts/find_helpers.py osm "<名前の一部>" <緯度> <経度> [半径m]
      OpenStreetMap で、座標の近くにある名前の合う面（way/relation）を出す
  python scripts/find_helpers.py outline <way|relation> <id> <place_id>
      その面の輪郭を content/places/<place_id>.json の outline に書き込む（場所のファイルは先に作っておく）
  python scripts/find_helpers.py commons "<検索語>" [件数]
      Wikimedia Commons で写真を探し、撮った人・条件・もとのページを出す
  python scripts/find_helpers.py get <Commonsのファイル名> <保存名.jpg>
      写真を public/images/commons/ に幅1280で保存する
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {'User-Agent': 'tokyo-discovery-research/0.1 (personal project)'}
OVERPASS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']


def get_json(url, data=None, tries=4):
    # 続けて問い合わせると断られる（429）ので、間をあけてやり直す
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == tries - 1:
                raise
            time.sleep(10 * (i + 1))


def overpass(q):
    # サーバーが混んでいて止まることがあるので、もう一つのサーバーでもやってみる
    err = None
    for url in OVERPASS:
        try:
            return get_json(url, urllib.parse.urlencode({'data': q}).encode())
        except Exception as e:
            err = e
    raise err


def cmd_osm(name, lat, lng, radius='1500'):
    q = f'''[out:json][timeout:60];
(way(around:{radius},{lat},{lng})["name"~"{name}"];
 relation(around:{radius},{lat},{lng})["name"~"{name}"];);
out tags center;'''
    for e in overpass(q)['elements']:
        t = e.get('tags', {})
        c = e.get('center', {})
        kind = next((f'{k}={t[k]}' for k in ('leisure', 'landuse', 'amenity', 'building', 'natural', 'waterway', 'highway', 'tourism', 'railway', 'water') if k in t), '')
        print(f"{e['type']} {e['id']}\t{t.get('name')}\t{kind}\t{c.get('lat', ''):.5}, {c.get('lon', ''):.6}" if c else f"{e['type']} {e['id']}\t{t.get('name')}\t{kind}")


def rings_from(elem_type, elem_id):
    # 輪郭は OpenStreetMap 本体の API から取る（Overpass より止まりにくい）
    d = get_json(f'https://api.openstreetmap.org/api/0.6/{elem_type}/{elem_id}/full.json')
    nodes = {e['id']: (round(e['lat'], 6), round(e['lon'], 6)) for e in d['elements'] if e['type'] == 'node'}
    ways = {e['id']: e['nodes'] for e in d['elements'] if e['type'] == 'way'}
    if elem_type == 'way':
        return [[list(nodes[n]) for n in ways[int(elem_id)]]]
    rel = next(e for e in d['elements'] if e['type'] == 'relation')
    members = [m['ref'] for m in rel['members'] if m['type'] == 'way' and m.get('role') in ('outer', '')]
    # つながる線をつないで、閉じた輪にする
    segs = [list(ways[m]) for m in members if m in ways]
    rings = []
    while segs:
        cur = segs.pop(0)
        changed = True
        while cur[0] != cur[-1] and changed:
            changed = False
            for i, sg in enumerate(segs):
                if sg[0] == cur[-1]: cur += sg[1:]
                elif sg[-1] == cur[-1]: cur += sg[::-1][1:]
                elif sg[-1] == cur[0]: cur = sg[:-1] + cur
                elif sg[0] == cur[0]: cur = sg[::-1][:-1] + cur
                else: continue
                segs.pop(i); changed = True; break
        rings.append([list(nodes[n]) for n in cur])
    return rings


def cmd_outline(elem_type, elem_id, place_id, kind='area'):
    rings = rings_from(elem_type, elem_id)
    # 点が多すぎると重いので間引く（1本あたり最大120点）
    rings = [r if len(r) <= 120 else r[:: max(1, len(r) // 120)] + [r[-1]] for r in rings]
    p = ROOT / 'content' / 'places' / f'{place_id}.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    d['outline'] = {'kind': kind, 'parts': rings, 'source': f'OpenStreetMap {elem_type}/{elem_id}'}
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(p.name, 'rings', len(rings), 'points', sum(len(r) for r in rings))


def strip(html):
    return re.sub(r'<[^>]+>', '', html or '').strip()


def cmd_commons(query, n='8'):
    api = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': f'filetype:bitmap {query}',
        'gsrnamespace': 6, 'gsrlimit': n, 'prop': 'imageinfo', 'iiprop': 'extmetadata|size',
    })
    pages = get_json(api).get('query', {}).get('pages', {})
    for pg in sorted(pages.values(), key=lambda x: x.get('index', 0)):
        ii = pg['imageinfo'][0]
        m = ii.get('extmetadata', {})
        f = lambda k: strip(m.get(k, {}).get('value', ''))[:80]
        print(f"{pg['title']}\n  {ii['width']}x{ii['height']} | {f('LicenseShortName')} | {f('Artist')} | {f('DateTimeOriginal')}\n  {f('ImageDescription')}")


def cmd_get(filename, out):
    fn = filename.removeprefix('File:')
    api = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'titles': f'File:{fn}', 'prop': 'imageinfo', 'iiprop': 'url', 'iiurlwidth': 1280,
    })
    pg = next(iter(get_json(api)['query']['pages'].values()))
    url = pg['imageinfo'][0].get('thumburl') or pg['imageinfo'][0]['url']
    dest = ROOT / 'public' / 'images' / 'commons' / out
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
        dest.write_bytes(r.read())
    print(dest.name, dest.stat().st_size, 'bytes')
    print('source_url: https://commons.wikimedia.org/wiki/File:' + urllib.parse.quote(fn.replace(' ', '_')))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmd, *args = sys.argv[1:]
    {'osm': cmd_osm, 'outline': cmd_outline, 'commons': cmd_commons, 'get': cmd_get}[cmd](*args)
