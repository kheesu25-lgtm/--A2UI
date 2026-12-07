// 앱의 나머지 화면 조각. 그림(부품·케이스)과 견적서 내보내기는 앱의 실제 코드를 그대로 불러와서 쓴다.
import '../static/quote-export.css';
import appSource from '../static/app.js?raw';
import quoteExportSource from '../static/quote-export.js?raw';
import { el, won } from './ui.js';

// app.js 의 'CASE_KIND ~ caseArt' 구간(그림 그리는 순수 함수들)만 잘라서 실행한다.
const artCode = appSource.slice(appSource.indexOf('const CASE_KIND'), appSource.indexOf('const CATALOG = {'));
const { partArt, caseArt } = new Function(artCode + '; return { partArt, caseArt };')();
export { partArt, caseArt };

// quote-export.js 전체를 실행해 QuoteExport 를 얻는다(공유 링크·PDF·PNG 버튼을 실제와 똑같이 만든다).
export const QuoteExport = new Function(quoteExportSource + '; return QuoteExport;')();

// ---- 부품 가이드 카드 (GuideCard) ----
export function guideCard(c) {
  const first = (t) => { const m = String(t || '').match(/^.*?[.!?요다](?=\s|$)/); return (m ? m[0] : String(t || '')).trim(); };
  const d = el('div', 'a-card guide term');
  d.append(el('div', 'term-bar', '$ guide --part ' + String(c.topic || 'part')));
  const art = partArt(c.topic);
  if (art) { const w = el('div', 'term-art'); w.append(art); d.append(w); }
  d.append(el('h3', 'term-title', '> ' + c.title), el('div', 'g-easy', c.oneLine));
  const rows = el('div', 'term-rows');
  const row = (k, v) => { const r = el('div', 'term-row'); r.append(el('span', 'k', k), el('span', 'v', v)); rows.append(r); };
  row('하는 일', first(c.role));
  (c.affects || []).slice(0, 2).forEach((a) => row(a.with, first(a.effect)));
  row('살 때', first(c.buying));
  d.append(rows);
  const more = document.createElement('details');
  more.className = 'sec term-more';
  more.append(el('summary', '', '자세히 보기'));
  const inner = el('div', 'a-col');
  inner.append(el('h4', 'g-h', '하는 일'), el('p', 'a-text', c.role));
  const ul = el('ul', 'g-list');
  (c.affects || []).forEach((a) => { const li = el('li'); li.append(el('b', '', a.with + ' '), document.createTextNode(a.effect)); ul.append(li); });
  inner.append(el('h4', 'g-h', '서로 어떤 영향을 줘요?'), ul, el('h4', 'g-h', '살 때는 이렇게 판단하세요'), el('p', 'a-text g-buy', c.buying));
  if ((c.levels || []).length) {
    const t = document.createElement('table');
    t.className = 'g-tbl';
    c.levels.forEach((l) => { const tr = document.createElement('tr'); tr.append(el('th', '', l.usage), el('td', '', l.advice)); t.append(tr); });
    const w = el('div', 'tbl');
    w.append(t);
    inner.append(el('h4', 'g-h', '용도별로 보면'), w);
  }
  more.append(inner);
  d.append(more);
  return d;
}

// ---- 케이스 모양 그림이 붙은 부품 카드 ----
export function caseArtBlock(id) {
  const art = caseArt(id);
  const w = el('div', 'case-art-wrap');
  if (art) w.append(art);
  w.append(el('div', 'case-art-cap', '케이스 모양 예시 (제품 사진이 아니에요)'));
  return w;
}

// ---- 제품 사진 (ProductPhoto). 앱은 다나와 이미지 서버 주소만 허용해서, 여기서는 자리표시 그림을 쓴다 ----
export function productPhoto() {
  const w = el('div', 'prod-photo');
  const svg = 'data:image/svg+xml;utf8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="220" height="140"><rect width="220" height="140" fill="#dfe3de"/><text x="110" y="76" text-anchor="middle" font-size="16" fill="#5a615e">제품 사진 자리</text></svg>');
  const i = document.createElement('img');
  i.src = svg;
  i.alt = '제품 사진';
  w.append(i, el('div', 'case-art-cap', '제품 사진(다나와)'));
  return w;
}

// ---- 탭 (Tabs) ----
export function tabs({ tabs: list }) {
  const w = el('div', 'a-card');
  const head = el('div', 'tabs-h');
  const body = el('div');
  const show = (i) => {
    body.replaceChildren(list[i].content());
    [...head.children].forEach((b, k) => b.setAttribute('aria-pressed', k === i));
  };
  list.forEach((t, i) => {
    const b = el('button', 'chip-btn', t.title);
    b.type = 'button';
    b.onclick = () => show(i);
    head.append(b);
  });
  w.append(head, body);
  show(0);
  return w;
}

// ---- 슬라이더 (Slider) ----
export function slider({ label, min = 0, max = 10, steps = 10, value = 5 }) {
  const w = el('div', 'a-card slider');
  const lab = el('div');
  const val = el('span', 'val');
  lab.append(label + ': ', val);
  const i = document.createElement('input');
  Object.assign(i, { type: 'range', min, max, step: (max - min) / steps, value });
  val.textContent = i.value;
  i.oninput = () => { val.textContent = i.value; };
  w.append(lab, i);
  return w;
}

export const text = (t, variant = 'body') => el('p', 'a-text ' + variant, t);
export const divider = () => el('hr', 'a-div');
export const column = (...k) => { const d = el('div', 'a-col'); d.append(...k); return d; };
export const row = (...k) => { const d = el('div', 'a-row'); d.append(...k); return d; };
export const list = (direction, ...k) => { const d = el('div', 'a-list ' + direction); d.append(...k); return d; };
export const card = (child) => { const d = el('div', 'a-card'); d.append(child); return d; };

// 가격 합계 + 견적서 내보내기 버튼 묶음 + 판매처 링크 (PriceSummary, 실제 QuoteExport 사용)
export function priceSummaryWithExport({ title, exportTitle, items, total }) {
  const d = el('div', 'a-card sum');
  if (title) d.append(el('div', 'cat', title));
  for (const item of items) {
    const r = el('div', 'row quote-item-with-seller');
    r.append(el('span', '', item.label), QuoteExport.sellerLink(item, true), el('span', '', won(item.amount)));
    d.append(r);
  }
  const t = el('div', 'tot');
  t.append(el('span', '', '합계'), el('span', 'price', won(total)));
  d.append(t, QuoteExport.controls(exportTitle, items, total));
  return d;
}
