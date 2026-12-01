# 発見の確認項目

発見を書いたら、AI（または人）がこの項目で見直す。指摘がなくなるまで「指摘 → 直す → もう一度見る」を回し、結果を `docs/reviews/` に残す。

細かい間違いをすべて潰すことは目指さない。読む人が「おかしい」と思える形（出典・確かさ・コメント）にしておき、あとからみんなで直していく。

## 記録のしかた

- きまりごとに番号を振る。見直しで引っかかった発見は、その番号の「引っかかった発見」に足していく
- 件数が多いきまり：書くときに最初から気をつける（書き方の手引き `docs/content.md` に移す）
- 長いあいだ0件のきまり：やりすぎかもしれない。見直すか消す
- 1回の見直しの細かい中身は `docs/reviews/日付.md` に書く
- きまりが増えすぎたら、件数で見直しの段階を分ける。たとえば、件数の多いきまりだけを見る「さっと見る」と、全部を見る「しっかり見る」。どこで区切るかは、そのとき件数を見て決める

## 1. ビルドで自動的に止まるもの

| 番号 | きまり |
|---|---|
| B1 | 比較（compare）に、「言いたいこと」（`point`）が書いてある |
| B2 | 輪郭（`highlights`）で指した場所に、輪郭のデータ（`outline`）がある |
| B3 | 「確認できた事実」と「資料からの解釈」には、出典がある |
| B4 | 場所・関連する発見・出典の id が存在する |

## 2. 見て判断するもの

| 番号 | きまり | 引っかかった発見（件数） |
|---|---|---|
| A1 | 本文の「昔 → 今」の変化に、それを見せる比較（または写真・年表）がある | （0） |
| A2 | 比較の「言いたいこと」が、本文と「何がどこまで確かか」の中身と合っている | kayakuko-mae-station（1） |
| A3 | 説明文で「ここ」「真ん中」「右」と言っているものが、写真の上で実際にそう見える | takanawa-chikutei、sanjukkenbori、tokyo-forum-tocho、toshimaen（4） |
| A4 | 印や輪郭が、見せたいものを隠していない | shinobazu-tanbo（1） |
| A5 | 見せたいものが写真の中に入っている（寄せ方・中心の位置） | kayakuko-mae-station、daini-yamanote（2） |
| A6 | 見出し・導入文・本文で言い切っていることが、「解釈」や「未確認」の主張になっていない。なっていれば「といわれます」「考えられます」にする | shinobazu-tanbo、cat-street（2） |
| A7 | 年・数字・名前が、見出し・本文・年表・説明文で食い違っていない | （0） |
| A8 | 出典に書いていないことを足していない（足すなら「未確認」の主張にする） | nihonbashi-sky、sugamo-prison、yumenoshima、tokyo-forum-tocho、ryogoku-kokugikan、edo100-mannenbashi、edo100-takanawa、edo100-senzokuike、edo100-nihonbashi、idenosawa、shakujii-jo、noge-otsuka、setagaya-daikan、keiido-genten（14） |
| A9 | 本文は短い段落で3〜5つ。最初の一文で「えっ」と思わせる | （0） |
| A10 | 一般的な言葉を使う（作った言い回しをしない） | （0） |

## 3. みんなで決めたきまり

意見から決めたきまり。もとになった意見と、引っかかった発見を残す。

| 番号 | きまり | もとになった意見 | 引っかかった発見（件数） |
|---|---|---|---|
| M1 | 比較は、つまみをつかんで左右に動かせる。PC はマウスのホイール、スマホは2本指で拡大でき（ボタンは使わない）、元の大きさに戻せる | 「つまみを持って動かしても、動かないか少ししか動かない」「拡大して元に戻せればいい」「＋ボタンでなく、マウスや手で拡大したい」（意見メモ #1・#2・#8・#9・#12） | 全件。比較の部品を直したので、全部まとめて解決（20） |
| M2 | 【手引きに移した：書くときに必ずやる】白黒の昔の写真で見分けにくいもの（川・池・海・家並み）は、色の線や塗りで示す。水だったところは青（`tone: water`） | 「白黒なのでどこが川かわからない」「家があるのかわからない」（#3・#8） | cat-street、yodobashi-josuijo、haneda-otorii、sanjukkenbori（4） |
| M3 | 【手引きに移した：書くときに必ずやる】本文で「〜だった」「名前の由来は〜」「今も残る」と言うものには、それを見せる写真を付ける。昔の写真がなければ今の写真でよい | 「砲台の写真がほしい」「4本分の幅が写真からわからない」「ビール工場だった証拠がほしい」「当時の建物の写真」「昔の駅の写真」（#4・#5・#6・#9・#11） | daiba、daini-yamanote、ebisu-beer、hikarigaoka、shiodome、haneda-otorii、washington-heights、sugamo-prison、komazawa-golf、yodobashi-josuijo、takanawa-chikutei、nihonbashi-sky、tachikawa-airfield、enshogura、tsukishima、yumenoshima、shinobazu-tanbo、cat-street、sanjukkenbori（19） |
| M4 | 【手引きに移した：書くときに必ずやる】写真を載せられないときは、写真のある記事や Google マップへのリンクで代える（`links`）。場所には Google マップのリンクを自動で付ける | 「Google マップのリンクでいい」「史跡の写真がある記事につなげてもいい」（#7・#10） | haneda-otorii、hikarigaoka（2） |
| M5 | 【手引きに移した：書くときに必ずやる】今も残っているもの（鳥居・碑・史跡）は、そのものの名前で探す Google マップのリンクを置く。自動の座標のリンクでは代えない | 「今も大鳥居あるの？その情報が抜けてますよ」（#7、羽田）。これを、残っているもの全般に広げた。「座標のリンクで、残っている鳥居がリンクになっていない」（#13） | haneda-otorii、hikarigaoka、takanawa-chikutei、yodobashi-josuijo、washington-heights、daiba、enshogura、shiodome、sugamo-prison、ebisu-beer、sanjukkenbori、komazawa-golf、nihonbashi-sky、yumenoshima（14） |

手引きに移したきまりも、見直しでは引き続き見て件数を数える（守れているかの確認）。

写真を使うときの注意：

- 使ってよい条件の写真（CC ライセンス・パブリックドメイン）だけを使い、撮った人・条件・もとのページを書く。Google マップなどの写真は載せず、リンクにする
- 写真の説明文には、出典か写真のもとのページに書いてあることだけを書く（A8 と同じ）
