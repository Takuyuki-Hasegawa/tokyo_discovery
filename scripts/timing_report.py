"""外への問い合わせの記録（data/logs/fetch_log.jsonl）をまとめて、docs/timing.md の下半分を書き直す。

  python scripts/timing_report.py

docs/timing.md の「<!-- ここから下は scripts/timing_report.py が書き直す -->」より上は、手で書く部分（わかっている原因など）。
グラフは共通部品 charts_common/charts.py で docs/img/ に保存する。
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / 'data' / 'logs' / 'fetch_log.jsonl'
DOC = ROOT / 'docs' / 'timing.md'
IMG = ROOT / 'docs' / 'img'
MARK = '<!-- ここから下は scripts/timing_report.py が書き直す -->'
sys.path.insert(0, r'C:\Users\takuy\code\charts_common')


def pct(xs, p):
    if not xs:
        return 0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * p))]


def main():
    recs = [json.loads(l) for l in LOG.read_text(encoding='utf-8').splitlines() if l.strip()] if LOG.exists() else []
    by = defaultdict(list)
    for r in recs:
        by[r['host']].append(r)
    rows = []
    for host, xs in by.items():
        live = [x for x in xs if not x['cache']]
        okms = [x['ms'] for x in live if x['ok']]
        rows.append({
            'host': host, 'n': len(xs), 'cache': sum(1 for x in xs if x['cache']), 'live': len(live),
            'ms': sum(x['ms'] for x in live), 'wait': sum(x['wait_ms'] for x in xs),
            'p50': pct(okms, 0.5), 'p95': pct(okms, 0.95),
            'r429': sum(1 for x in live if x['status'] == 429), 'r5xx': sum(1 for x in live if 500 <= (x['status'] or 0) < 600),
            'r0': sum(1 for x in live if not x['ok'] and not x['status']),
            'scripts': ', '.join(sorted({x['script'] for x in xs})),
        })
    # 断られた（429）ときのペース：その直前の60秒に、同じ相手へ何回問い合わせていたか
    from datetime import datetime
    ts = lambda x: datetime.fromisoformat(x['t']).timestamp()
    for r in rows:
        live = sorted((x for x in by[r['host']] if not x['cache']), key=ts)
        paces = []
        for i, x in enumerate(live):
            if x['status'] == 429:
                t = ts(x)
                paces.append(sum(1 for y in live[:i] if t - 60 <= ts(y) < t))
        r['pace429'] = sorted(paces)[len(paces) // 2] if paces else None
        # ふだんのペース（1分あたり）：問い合わせた回数 ÷ 流していた分数
        span = (ts(live[-1]) - ts(live[0])) / 60 if len(live) > 1 else 0
        r['pace'] = len(live) / span if span > 0 else None
    rows.sort(key=lambda r: -(r['ms'] + r['wait']))
    total = sum(r['ms'] + r['wait'] for r in rows) or 1
    wait_all = sum(r['wait'] for r in rows)

    out = [MARK, '', f'## 記録から（{len(recs)} 回、{recs[0]["t"][:10] if recs else "―"} 〜 {recs[-1]["t"][:10] if recs else "―"}）', '']
    if rows:
        top = rows[0]
        out += [
            f'- 時間を食っているのは **{top["host"]}**：全体の {100 * (top["ms"] + top["wait"]) / total:.0f}%（問い合わせ {top["ms"] / 60000:.1f}分 ＋ 断られて待った時間 {top["wait"] / 60000:.1f}分）',
            f'- 全体のうち、**断られて待った時間が {100 * wait_all / total:.0f}%**（{wait_all / 60000:.1f}分）。問い合わせそのものより、待ちが重いかを見る',
            f'- 手元の保存を使い回した回数：{sum(r["cache"] for r in rows)} 回（その分は問い合わせていない）',
            '',
        ]
        try:
            import charts as C
            C.setup(out=IMG)
            labels = [r['host'] for r in rows]
            C.hbar('timing_total.png', f'時間を食っているのは {top["host"]}', '問い合わせの時間＋断られて待った時間（分）',
                   labels, [(r['ms'] + r['wait']) / 60000 for r in rows], unit='分', fmt='{:,.1f}', highlight=[top['host']])
            C.hbar('timing_wait.png', '断られて待った時間（分）', '429（多すぎる）や 502・503（相手の混雑）で、やり直しまで待った時間',
                   labels, [r['wait'] / 60000 for r in rows], unit='分', fmt='{:,.1f}',
                   highlight=[r['host'] for r in rows if r['wait'] == max(x['wait'] for x in rows)])
            out += ['![相手ごとの時間](img/timing_total.png)', '', '![断られて待った時間](img/timing_wait.png)', '']
        except Exception as e:
            out += [f'（グラフを作れなかった：{e}）', '']
        # 断られる相手について、安全なペースと、1000回問い合わせるのにかかる時間の見積もり
        lim = [r for r in rows if r['pace429']]
        if lim:
            out += ['### 断られる条件と、かかる時間の見積もり', '',
                    '| 相手 | 断られたときのペース（直前1分の回数、中央値） | 断られないペースの目安 | 1000回問い合わせるのに |', '|---|---|---|---|']
            for r in lim:
                safe = max(1, int(r['pace429'] * 0.7))  # 断られたペースの7割を目安にする
                out.append(f'| {r["host"]} | {r["pace429"]} 回/分 | {safe} 回/分 | 約{1000 / safe / 60:.1f}時間 |')
            out += ['', '1000回で数時間かかる相手は、**昼に待たずに、夜にまとめて流す**（取ったものは保存されるので、翌朝はすぐ使える）。', '']
        out += ['| 相手 | 回数 | 使い回し | 問い合わせ | 時間の合計 | 待った時間 | ふつう（中央値） | 遅いとき（95%） | 429 | 5xx | 時間切れ等 | どのスクリプト |',
                '|---|---|---|---|---|---|---|---|---|---|---|---|']
        for r in rows:
            out.append(f'| {r["host"]} | {r["n"]} | {r["cache"]} | {r["live"]} | {r["ms"] / 1000:.0f}秒 | {r["wait"] / 1000:.0f}秒 | {r["p50"] / 1000:.1f}秒 | {r["p95"] / 1000:.1f}秒 | {r["r429"]} | {r["r5xx"]} | {r["r0"]} | {r["scripts"]} |')
    else:
        out.append('まだ記録がない。')
    head = DOC.read_text(encoding='utf-8').split(MARK)[0] if DOC.exists() else ''
    DOC.write_text(head.rstrip('\n') + '\n\n' + '\n'.join(out) + '\n', encoding='utf-8')
    print('書いた：', DOC)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
