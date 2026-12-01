"""Wikimedia のダンプ（位置付きのページの一覧 geo_tags）を落として、地域の中のものだけを手元に残す。

  python scripts/geo_dump.py regions/tokyo.json [commonswiki jawiki]

API で1か所ずつ「近くの写真・記事」を問い合わせると、何百回も問い合わせて断られる（docs/timing.md）。
ダンプを1回落とせば、何回でも手元で調べられる。ほかの国・地域でも同じやり方で使える。

落とすもの（dumps.wikimedia.org、毎月更新）
  commonswiki-latest-geo_tags.sql.gz  … Commons の位置付きのファイル（約790MB、2026-11 時点）
  jawiki-latest-geo_tags.sql.gz       … 日本語版 Wikipedia の位置付きの記事（約6MB）
落としたファイルは data/dumps/（git に入れない）。地域の中のものだけを data/geo/<wiki>_<地域>.csv に残す。
ページの名前はダンプに入っていない（page のダンプは 7GB を超える）ので、使うときに API でまとめて引く（50件ずつ）。
"""
import csv
import gzip
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ua import UA  # noqa: E402
import fetchlog  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DUMPS = ROOT / 'data' / 'dumps'
GEO = ROOT / 'data' / 'geo'
BASE = 'https://dumps.wikimedia.org/{w}/latest/{w}-latest-geo_tags.sql.gz'
# geo_tags の列：gt_id, gt_page_id, gt_globe, gt_primary, gt_lat, gt_lon, gt_dim, gt_type, gt_name, gt_country, gt_region
# （2026-11 のダンプでは、うしろに gt_lat_int, gt_lon_int が付く。あってもなくても読めるようにする）
ROW = re.compile(r"\((\d+),(\d+),'([^']*)',(\d),([-\d.]+),([-\d.]+),(NULL|-?\d+),(NULL|'[^']*'),(NULL|'(?:[^'\\]|\\.)*'),(NULL|'[^']*'),(NULL|'[^']*')(?:,(?:NULL|-?\d+)){0,2}\)")


def download(wiki):
    url = BASE.format(w=wiki)
    DUMPS.mkdir(parents=True, exist_ok=True)
    dest = DUMPS / url.rsplit('/', 1)[1]
    req = urllib.request.Request(url, headers=UA)
    if dest.exists():
        # 手元のほうが新しければ落とし直さない
        req.add_header('If-Modified-Since', time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime(dest.stat().st_mtime)))
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=600) as r, open(str(dest) + '.part', 'wb') as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        Path(str(dest) + '.part').replace(dest)
        fetchlog.log(url, True, 200, (time.time() - t0) * 1000)
        print('落とした：', dest, dest.stat().st_size // (1 << 20), 'MB', file=sys.stderr)
    except urllib.error.HTTPError as e:
        if e.code == 304:
            fetchlog.log(url, True, 304, (time.time() - t0) * 1000, cache=True)
            print('新しくなっていない：', dest, file=sys.stderr)
        else:
            raise
    return dest


def extract(dump, wiki, cfg):
    s, w, n, e = cfg['bbox']  # 南・西・北・東
    GEO.mkdir(parents=True, exist_ok=True)
    out = GEO / f"{wiki}_{cfg['id']}.csv"
    kept = total = 0
    with gzip.open(dump, 'rt', encoding='utf-8', errors='ignore') as f, out.open('w', encoding='utf-8', newline='') as o:
        wr = csv.writer(o)
        wr.writerow(['page_id', 'lat', 'lng', 'primary', 'type', 'name'])
        started = False
        for line in f:
            # 行は「INSERT INTO ... VALUES」の同じ行にも、次の行からにも並ぶことがある
            if line.startswith('INSERT INTO'):
                started = True
            if not started:
                continue
            for m in ROW.finditer(line):
                total += 1
                if m.group(3) != 'earth':
                    continue
                lat, lng = float(m.group(5)), float(m.group(6))
                if s <= lat <= n and w <= lng <= e:
                    kept += 1
                    strip = lambda v: '' if v == 'NULL' else v.strip("'")
                    wr.writerow([m.group(2), lat, lng, m.group(4), strip(m.group(8)), strip(m.group(9))])
    print(f'{wiki}: 全 {total:,} 件のうち、地域の中 {kept:,} 件 → {out}', file=sys.stderr)
    if total == 0:
        # 読み方がダンプの書き方と合っていない。空のファイルを残すと「近くに何もない」と誤るので消す
        out.unlink()
        raise SystemExit(f'{wiki}: 1件も読めなかった。ダンプの列の書き方が変わっていないか確かめる')


def main():
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    wikis = sys.argv[2:] or ['jawiki', 'commonswiki']
    for wiki in wikis:
        extract(download(wiki), wiki, cfg)


if __name__ == '__main__':
    main()
