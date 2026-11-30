# コンテンツの書き方

場所とストーリーを分けて、1件1ファイルで書きます。形は `src/content.config.ts` で決めていて、合わないとビルドが止まります。

## 場所 `content/places/<id>.json`

| 項目 | 内容 |
|---|---|
| name | 場所の名前 |
| area | エリア（例：明大前） |
| address | 住所 |
| lat, lng | 緯度・経度 |
| precision | `exact`（確定）／`approximate`（おおよそ。現地で確認する） |
| note | メモ（任意） |

## ストーリー `content/stories/<id>.md`

先頭（`---` の間）に情報を書き、その下に本文を Markdown で書きます。

| 項目 | 内容 |
|---|---|
| title | タイトル |
| hook | 導入文（120字まで） |
| genres | 歴史／建築／地形／文化／人物／出来事／街の変遷／隠れた名所 から1つ以上 |
| era | 年代。`label`（表示用）と、わかれば `from`・`to`（西暦） |
| places | 関係する場所の id（1つ以上） |
| visit_tips | 訪れるときのヒント |
| claims | 本文の要になる主張。`text`・`type`・`sources` |
| sources | 出典。`id`・`title`・`publisher`・`author`・`published`・`url`・`accessed`（確認日） |
| scenes | 場面（写真＋短い文）。下の「場面」を参照 |
| related | 関連するストーリーの id |
| status | `draft`（出さない）／`review`（「確認中」付きで出す）／`published` |
| author, created, updated | 作成者・作成日・更新日 |
| feature_date | 「今日の発見」に出したい日（任意） |

### 主張の type

| type | 意味 | 出典 |
|---|---|---|
| fact | 確認できた事実 | 必須 |
| interpretation | 資料から導ける解釈 | 必須 |
| legend | 地域の言い伝え | 任意 |
| unverified | 未確認 | 任意 |

出典が確認できない内容は、本文でも断定しないでください。

## 画像

外部の写真は、利用条件を確かめたものだけを使います。公開されているからといって転載しないでください。自分で撮った写真が基本です。

## 書き出し

ビルドすると、出ているストーリーと場所をまとめた `all.json` ができます。

## 場面 `scenes`

1つの発見を、写真と短い文の組み合わせで見せます。上から順に表示します。

| kind | 内容 |
|---|---|
| aerial | 国土地理院の空中写真。`layer`（`1945`／`1960s`／`1970s`／`now`）、`place`、`zoom`（14〜17）、`caption` |
| compare | 昔と今の空中写真をつまみで見比べる。`before`・`after`・`place`・`zoom`・`caption` |
| photo | 写真。`src`・`alt`・`credit`・`license`・`source_url`・`year`・`caption` |
| ai | AI による想像図。`src`・`alt`・`year`・`caption`・`model`・`based_on`（もとにしたものを短い文で、1つ以上）。`prompt` は任意（作り直す用、画面には出ない）。絵は `node scripts/gen-image.mjs <名前> "<指示文>"` で作る（Cloudflare Workers AI、無料枠） |
| timeline | 年表。`items`（`year`・`text`）、`caption` |

AI による想像図には、画面に「AI による想像図」と「実際の記録ではありません」を必ず出します。何をもとに描いたかも出します。

空中写真の説明文には、写真から見て取れることだけを書いてください。

## 比較の「言いたいこと」と輪郭

- 比較（compare）には `point`（この比較で言いたいこと、1文）を必ず書く。本文と合っているかを `docs/check.md` で確かめる
- 写真の上に場所の輪郭を描くときは `highlights` に場所の id・名前（label）・一言（note）を書く。輪郭そのものは場所のデータの `outline` に持たせる
  - `outline.kind`：`area`（公園・池など）か `line`（川の跡・通りなど）
  - `outline.parts`：[緯度, 経度] の並び。OpenStreetMap から取るか、空中写真から手で描く。どちらかを `outline.source` に書く

## 書くときに必ずやること（2026-11-30 の意見から）

見直しで毎回引っかかったので、最初からやる。見直しのきまり（`docs/check.md`）の M2・M3・M4 から移した。

### 1. 話に出てくるものは、比較の上に色付きの輪郭で描く（もと M2）

- 本文で話している川・池・海・建物・敷地は、比較の写真の上に輪郭（`highlights`）で描く。印（点）だけで済ませない
- 川・池・海だったところは青（`tone: water`）。建物・敷地などはそのまま（黄色）
- 白黒の昔の写真だけでは、何が写っているかわからない。輪郭の名前（`label`）は「何だったか」がわかる言い方にする（例：「渋谷川（穏田川）が流れていたところ」）
- 見せたいものを塗りつぶして隠してしまうときは、色を付けない（例：不忍池の中の田んぼ）
- 輪郭のデータがないときは、OpenStreetMap から取るか、空中写真から手で描く（`source` に書く）

### 2. 「〜だった」「由来」「今も残る」は、写真で見せる（もと M3）

- 昔の写真がなければ今の写真でよい
- Wikimedia Commons などで、CC ライセンスかパブリックドメインのものだけを使う。`public/images/commons/` に置き、`credit`・`license`・`source_url` を必ず書く
- 写真の説明文には、出典か写真のもとのページに書いてあることだけを書く

### 3. 写真のある記事・地図へのリンクを置く（もと M4）

- 出典や調べた中で写真が多く載っている記事は、`links` に置く。写真を載せられなかったものは、ここで代える
- 場所の「Google マップで開く」は自動で付く。碑・史跡など、場所とは別に見に行けるものがあれば、その Google マップのリンクも `links` に置く
- Google マップなどの写真そのものは載せない（利用条件があるため）
