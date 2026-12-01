"""外への問い合わせを1回ごとに記録する。どこで時間を食っているかを docs/timing.md で見るため。

記録：data/logs/fetch_log.jsonl（1行1回）
  t       時刻
  script  どのスクリプトから
  host    問い合わせた相手（commons.wikimedia.org など）
  api     中身の種類（geosearch・sparql・package_show など、URL から決める）
  ok      成功したか
  status  HTTP の番号（429 は「多すぎる」、502・503 は相手の混雑、0 は時間切れ・つながらない）
  ms      その1回にかかった時間
  cache   手元の保存を使い回したか（そのときは ms はほぼ0）
  wait_ms 断られて待った時間（次のやり直しまで）
"""
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / 'data' / 'logs' / 'fetch_log.jsonl'
SCRIPT = Path(sys.argv[0]).stem if sys.argv and sys.argv[0] else ''


def api_kind(url: str) -> str:
    u = urllib.parse.urlparse(url)
    q = urllib.parse.parse_qs(u.query)
    for k in ('list', 'prop', 'action'):
        if k in q:
            return q[k][0]
    if 'sparql' in u.path:
        return 'sparql'
    m = re.search(r'/api/3/action/(\w+)', u.path)
    if m:
        return m.group(1)
    if 'interpreter' in u.path:
        return 'overpass'
    if '/api/0.6/' in u.path:
        return 'osm-api'
    return u.path.rsplit('.', 1)[-1] if '.' in u.path[-6:] else 'page'


def log(url, ok, status, ms, cache=False, wait_ms=0):
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        rec = {'t': time.strftime('%Y-%m-%dT%H:%M:%S'), 'script': SCRIPT, 'host': urllib.parse.urlparse(url).hostname,
               'api': api_kind(url), 'ok': ok, 'status': status, 'ms': int(ms), 'cache': cache, 'wait_ms': int(wait_ms)}
        with LOG.open('a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:
        pass
