// 試してもらうための評価（◎○△×）。押すと Google フォームに送り、結果はスプレッドシートにたまる。
// サーバーもアカウントも使わない。自分がつけた印は、その端末（localStorage）にも残して一覧に出す。
//
//   ◎ 直すところがなく、魅力的
//   ○ 直すところはあるが、中身は魅力的
//   △ あってもよいが、直す必要がある
//   × いらない
//
// 同じ人の押し直しは、集計のときに「端末」ごとの最後の1回だけを数える。

const FORM = 'https://docs.google.com/forms/d/e/1FAIpQLSfwsK-Omm-JoZF1Wd6qwekiIVU-gTo6FMt9WKeQCIDosjE4zA/formResponse';
const ENTRY = { story: 'entry.435633986', mark: 'entry.394976580', note: 'entry.524436217', device: 'entry.785966795' };
const KEY = 'tokyo-discovery:ratings';
const DEVICE = 'tokyo-discovery:device';

export const MARKS = [
  { mark: '◎', label: '直すところがなく、魅力的' },
  { mark: '○', label: '直すところはあるが、中身は魅力的' },
  { mark: '△', label: 'あってもよいが、直す必要がある' },
  { mark: '×', label: 'いらない' },
] as const;

export function getRatings(): Record<string, string> {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}');
  } catch {
    return {};
  }
}

// 端末ごとの番号（だれかはわからない。同じ人の押し直しを見分けるだけ）
function deviceId(): string {
  let id = localStorage.getItem(DEVICE);
  if (!id) {
    id = Math.random().toString(36).slice(2, 10);
    localStorage.setItem(DEVICE, id);
  }
  return id;
}

export async function sendRating(story: string, mark: string, note = ''): Promise<void> {
  const r = getRatings();
  r[story] = mark;
  localStorage.setItem(KEY, JSON.stringify(r));
  window.dispatchEvent(new CustomEvent('ratings-change'));
  const body = new URLSearchParams({ [ENTRY.story]: story, [ENTRY.mark]: mark, [ENTRY.note]: note, [ENTRY.device]: deviceId() });
  // Google フォームは別のサイトからの送信に返事を見せない（no-cors）。送れたかは確かめられないので、送ったことだけ伝える
  await fetch(FORM, { method: 'POST', mode: 'no-cors', body });
}
