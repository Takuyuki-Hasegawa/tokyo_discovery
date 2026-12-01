"""型 D（昔の絵・写真）の候補を集めて絞る。LLM は使わない。

  python scripts/candidates_d.py

① 集める：広重「名所江戸百景」（1856〜1858年、パブリックドメイン）の一覧を、
           英語版 Wikipedia の表（One Hundred Famous Views of Edo）から取る。番号・題名（日本語）・描かれたもの・場所（座標）・絵のファイル
② 絞る  ：描かれた場所の近く（200m）に、今の写真が Commons にあるか（浮世絵そのものは除く）
出力：data/candidates_d.csv（点数の高い順）

ほかの絵のシリーズ（江戸名所図会など）も、同じ形の一覧があれば足せる。
"""
import csv
import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_sources import fetch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'candidates_d.csv'
PRINT_WORDS = re.compile(r'hiroshige|ukiyo|edo hyakkei|famous views|meisho|広重|浮世絵|woodblock|print', re.I)


def wikitext(host, title):
    d = fetch(f'https://{host}/w/api.php?' + urllib.parse.urlencode({'action': 'parse', 'page': title, 'prop': 'wikitext', 'format': 'json', 'formatversion': 2}))
    return d['parse']['wikitext']


def plain(s):
    s = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'\{\{sort\|[^|]*\|([^}]*)\}\}', r'\1', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'\{\{[^}]*\}\}', '', s)
    return re.sub(r'\s+', ' ', s).strip(' |')


def dms(parts):
    nums = [float(x) for x in parts if re.fullmatch(r'[\d.]+', x)]
    v = 0
    for i, n in enumerate(nums):
        v += n / (60 ** i)
    return v


def rows_edo100():
    w = wikitext('en.wikipedia.org', 'One Hundred Famous Views of Edo')
    for block in w.split('\n|-\n'):
        m = re.match(r'!style="[^"]*"\|(\d+)', block)
        if not m:
            continue
        cells = [c.strip() for c in re.split(r'\n\|', '\n' + block.split('\n', 1)[1])][1:]
        if len(cells) < 6:
            continue
        nih = re.search(r'\{\{nihongo\|(.*?)\|(.*?)\|(.*?)\}\}', cells[0])
        coord = re.search(r'\{\{coord\|([^}]*)\}\}', cells[4])
        lat = lng = None
        if coord:
            ps = coord.group(1).split('|')
            if 'N' in ps and 'E' in ps:
                lat, lng = dms(ps[:ps.index('N')]), dms(ps[ps.index('N') + 1:ps.index('E')])
            else:
                nums = [p for p in ps if re.fullmatch(r'[\d.]+', p)]
                if len(nums) >= 2:
                    lat, lng = float(nums[0]), float(nums[1])
        f = re.search(r'\[\[File:([^|\]]+)', cells[5]) if len(cells) > 5 else None
        yield {
            'series': '名所江戸百景', 'no': int(m.group(1)),
            'title_ja': nih.group(2) if nih else '', 'title_en': plain(nih.group(1)) if nih else plain(cells[0]),
            'depicted': plain(cells[1]), 'remarks': plain(cells[2]), 'date': plain(cells[3]),
            'place': plain(cells[4].split('{{coord')[0]), 'lat': lat, 'lng': lng,
            'file': f.group(1).strip().replace(' ', '_') if f else '',
        }


def modern_photos(lat, lng):
    d = fetch('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'list': 'geosearch', 'gscoord': f'{lat}|{lng}', 'gsradius': 200, 'gslimit': 50, 'gsnamespace': 6}))
    return [g['title'] for g in d.get('query', {}).get('geosearch', []) if not PRINT_WORDS.search(g['title'])]


def main():
    rows = [r for r in rows_edo100() if r['lat']]
    print(f'① 名所江戸百景のうち、場所がわかるもの：{len(rows)} 件', file=sys.stderr)
    for r in rows:
        ph = modern_photos(r['lat'], r['lng'])
        r['modern'] = ' | '.join(ph[:5])
        r['n_modern'] = len(ph)
        r['score'] = (2 if ph else 0) + (1 if len(ph) >= 10 else 0) + (1 if r['remarks'] else 0)
        pass  # 間は fetch の中で相手ごとに空ける
    rows.sort(key=lambda r: (-r['score'], r['no']))
    cols = ['score', 'series', 'no', 'title_ja', 'title_en', 'depicted', 'remarks', 'date', 'place', 'lat', 'lng', 'file', 'n_modern', 'modern']
    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print('② 点数ごとの数：', dict(sorted(Counter(r['score'] for r in rows).items(), reverse=True)), file=sys.stderr)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
