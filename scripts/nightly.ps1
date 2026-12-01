# 夜にまとめて流す（① 集める・② 絞る）。待ち時間の長い問い合わせを、昼に待たずに済ませる。
# 結果は手元に保存されるので、翌朝から ③ 選ぶ・④ 書くをすぐ進められる。
#
#   powershell -ExecutionPolicy Bypass -File scripts\nightly.ps1 [-Region regions\tokyo.json]
#
# 同じ相手（Commons など）に問い合わせるスクリプトは、同時に流さず順番に流す（docs/timing.md）。
param([string]$Region = "regions\tokyo.json")

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force "data\logs" | Out-Null
$log = "data\logs\nightly_$(Get-Date -Format yyyyMMdd).log"

function Run-Step($name, $cmd) {
    $t0 = Get-Date
    "[$((Get-Date).ToString('HH:mm:ss'))] はじめ：$name" | Out-File -Append -Encoding utf8 $log
    & cmd /c "$cmd >> `"$log`" 2>&1"
    $min = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
    "[$((Get-Date).ToString('HH:mm:ss'))] おわり：$name（$min 分、終了コード $LASTEXITCODE）" | Out-File -Append -Encoding utf8 $log
}

# ダンプは月に1回更新される。新しくなっていなければ落とし直さない
Run-Step "ダンプ（位置付きのページ）" "python -X utf8 scripts\geo_dump.py $Region"
Run-Step "出典の元の一覧" "python -X utf8 scripts\collect_sources.py $Region"
Run-Step "D の候補" "python -X utf8 scripts\candidates_d.py"
Run-Step "C の候補" "python -X utf8 scripts\candidates_c.py"
Run-Step "時間の分析ページ" "python -X utf8 scripts\timing_report.py"
