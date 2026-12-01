"""外へ問い合わせるときの名乗り（User-Agent）。

Wikimedia などは、連絡先のない道具を低い上限で扱う。連絡先は .env の CONTACT_EMAIL から読む
（リポジトリは公開なので、コードには書かない）。なければ連絡先なしで名乗る。
"""
import os
from pathlib import Path

ENV = Path(__file__).resolve().parent.parent / '.env'


def contact() -> str:
    if os.environ.get('CONTACT_EMAIL'):
        return os.environ['CONTACT_EMAIL']
    if ENV.exists():
        for line in ENV.read_text(encoding='utf-8', errors='ignore').splitlines():
            if line.startswith('CONTACT_EMAIL='):
                return line.split('=', 1)[1].strip()
    return ''


_c = contact()
USER_AGENT = 'tokyo-discovery/0.2 (https://github.com/Takuyuki-Hasegawa/tokyo_discovery' + (f'; {_c}' if _c else '') + ')'
UA = {'User-Agent': USER_AGENT}
