// static/app.js 의 결과 카드들을 같은 마크업으로 옮긴 것(ui.js 와 같은 방식). app.js 를 바꾸면 여기도 맞춰야 한다.
import { el, won } from './ui.js';

const NS = 'http://www.w3.org/2000/svg';
const ICON = {
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  alert: '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.5v.01"/>',
};
function withIcon(cls, name, text) {
  const e = el('span', cls);
  const s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('class', 'ico');
  s.innerHTML = ICON[name];
  e.append(s, document.createTextNode(text));
  return e;
}

// 반원 계기판 (app.js gaugeSvg)
function gaugeSvg(pct, hot) {
  const p = Math.max(0, Math.min(100, Number(pct) || 0)) / 100;
  const s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 80 50');
  s.setAttribute('class', 'gauge-svg' + (hot ? ' hot' : ''));
  const R = 32, cx = 40, cy = 44, len = Math.PI * R;
  const arc = `M ${cx - R} ${cy} A ${R} ${R} 0 0 1 ${cx + R} ${cy}`;
  const mk = (tag, a) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); s.append(e); };
  mk('path', { class: 'trk', d: arc });
  mk('path', { class: 'val', d: arc, 'stroke-dasharray': (len * p).toFixed(1) + ' ' + len.toFixed(1) });
  const th = Math.PI * (1 - p);
  mk('line', { class: 'needle', x1: cx, y1: cy, x2: (cx + 26 * Math.cos(th)).toFixed(1), y2: (cy - 26 * Math.sin(th)).toFixed(1) });
  mk('rect', { class: 'hub', x: cx - 2, y: cy - 2, width: 4, height: 4 });
  return s;
}

const table = (rows) => {
  const t = document.createElement('table');
  t.className = 'g-tbl';
  rows.forEach(([a, b]) => { const tr = document.createElement('tr'); tr.append(el('th', '', a), el('td', '', b)); t.append(tr); });
  const w = el('div', 'tbl');
  w.append(t);
  return w;
};

// 노트북 카드 (LaptopCard)
export function laptopCard(c) {
  const d = el('div', 'a-card item ' + (c.variant === 'featured' ? 'featured' : ''));
  const t = el('div', 'top');
  t.append(el('span', 'nm', c.name), el('span', 'price', won(c.price)));
  d.append(t);
  if (c.fit) {
    const f = c.fit;
    const band = f.score >= 78 ? 'good' : f.score >= 62 ? 'ok' : 'warn';
    const m = el('div', 'fit');
    const head = el('div', 'fit-head');
    head.append(el('span', 'fit-label', '내 용도 적합도'), el('span', 'fit-score ' + band, f.score + '점'));
    const bar = el('div', 'fit-bar');
    const fill = el('div', 'fit-fill ' + band);
    fill.style.width = Math.max(0, Math.min(100, f.score)) + '%';
    bar.append(fill);
    m.append(head, bar, el('div', 'fit-verdict', f.verdict));
    const chips = el('div', 'specs');
    (f.strengths || []).forEach((x) => chips.append(withIcon('spec good', 'check', x)));
    (f.weaknesses || []).forEach((x) => chips.append(withIcon('spec warn', 'alert', x)));
    m.append(chips);
    d.append(m);
  }
  if (c.reason) d.append(el('div', 'reason', c.reason));
  const sp = el('div', 'specs');
  (c.specs || []).forEach((x) => sp.append(el('span', 'spec', x)));
  d.append(sp);
  const b = el('button', 'btn primary act', c.actionLabel || '선택');
  b.type = 'button';
  d.append(b);
  return d;
}

// 가격 합계 (PriceSummary, 견적서 내보내기 버튼 묶음 제외)
export function priceSummary({ title, items, total }) {
  const d = el('div', 'a-card sum');
  if (title) d.append(el('div', 'cat', title));
  for (const item of items) {
    const row = el('div', 'row');
    row.append(el('span', '', item.label), el('span', '', won(item.amount)));
    d.append(row);
  }
  const t = el('div', 'tot');
  t.append(el('span', '', '합계'), el('span', 'price', won(total)));
  d.append(t);
  return d;
}

export function compareTable({ columns, rows }) {
  const w = el('div', 'tbl');
  const t = document.createElement('table');
  const hr = document.createElement('tr');
  hr.append(el('th', '', ''));
  columns.forEach((n) => hr.append(el('th', '', n)));
  t.append(hr);
  rows.forEach((r) => {
    const tr = document.createElement('tr');
    tr.append(el('th', '', r.label));
    r.values.forEach((v) => tr.append(el('td', '', v)));
    t.append(tr);
  });
  w.append(t);
  return w;
}

// 내 컴퓨터 사양 카드 (MyPcCard)
export function myPcCard({ name, source, rows, notes = [] }) {
  const d = el('div', 'a-card mypc');
  const h = el('div', 'top');
  h.append(el('span', 'nm', name), el('span', 'se-chip enough', source || ''));
  d.append(h, table(rows.map((r) => [r.label, r.value])));
  notes.forEach((n) => d.append(el('div', 'a-text caption', '※ ' + n)));
  return d;
}

// 실행 가이드: 게임·AI가 이 PC로 어느 정도 돌아가는지 (RunGuide, AI 검색 출처 영역 제외)
export function runGuide({ title, summary, rows }) {
  const d = el('div', 'a-card rungu');
  d.append(el('div', 'nm', title || '실행 가이드'));
  const okN = rows.filter((r) => r.status === 'rec').length;
  const head = el('div', 'rg-head');
  const gw = el('div');
  gw.style.width = '88px';
  gw.append(gaugeSvg((okN / rows.length) * 100, okN === rows.length));
  const sm = el('div', 'rg-sum');
  sm.append(el('div', 'rg-frac', okN + ' / ' + rows.length));
  if (summary) sm.append(el('div', 'a-text caption', summary));
  head.append(gw, sm);
  d.append(head);
  const ST = { rec: 'enough', min: 'almost', low: 'short' };
  const chip = (label, st) => el('span', 'se-chip ' + (ST[st] || 'almost'), label);
  rows.forEach((r) => {
    const row = el('div', 'rg-row ' + (ST[(r.mine || r).status] || 'almost'));
    const top = el('div', 'rg-top');
    top.append(el('span', 'rg-name', r.name));
    const chips = el('span', 'rg-chips');
    if (r.mine) chips.append(el('span', 'rg-tag', '내 PC'), chip(r.mine.label, r.mine.status), el('span', 'rg-tag', '→ 추천 PC'), chip(r.label, r.status));
    else chips.append(chip(r.label, r.status));
    top.append(chips);
    row.append(top, el('div', 'se-plain', r.mine ? r.mine.detail : r.detail));
    if (r.note) row.append(el('div', 'a-text caption', r.note));
    d.append(row);
  });
  return d;
}

// 부품별 최저가 비교 (PriceCompare)
export function priceCompare(c) {
  const d = el('div', 'a-card pricecmp');
  const head = el('div', 'a-text', c.example ? '예시 최저가 합계 ' : `조회된 ${c.found}/${c.count}개 부품 · 조회된 부품 합계 `);
  head.append(el('b', 'price', won(c.total)));
  d.append(head);
  c.rows.forEach((r) => {
    const row = el('div', 'pc-row');
    const top = el('div', 'top');
    const nm = el('div');
    nm.append(el('div', 'cat', r.label), el('div', 'nm', r.name));
    top.append(nm);
    if (r.best) top.append(el('span', 'price', won(r.best)));
    row.append(top);
    if (r.trend && r.trend.diff) {
      const down = r.trend.diff < 0;
      row.append(el('span', 'se-chip ' + (down ? 'enough' : 'short'), (down ? '▼ ' : '▲ ') + won(Math.abs(r.trend.diff)) + (down ? ' 하락' : ' 상승') + ' (지난 조회 대비)'));
    }
    if (r.status === 'nomatch') row.append(el('div', 'a-text caption', '같은 사양의 상품을 찾지 못했어요.'));
    const more = document.createElement('details');
    more.className = 'pc-more';
    if ((r.offers || []).length) { more.append(el('summary', '', '판매처 ' + r.offers.length + '곳 보기')); row.append(more); }
    (r.offers || []).forEach((o, i) => {
      const line = el('div', 'pc-offer');
      line.append(el('span', '', (i === 0 ? '최저 ' : '') + o.mall), el('span', 'price2', won(o.price)));
      more.append(line);
    });
    d.append(row);
  });
  d.append(el('div', 'a-text caption', c.example ? '판매처와 금액은 예시이며 구매 링크는 제공하지 않아요.' : '가격은 조회 시점 기준이며 쇼핑몰에서 달라질 수 있어요.'));
  return d;
}

// 예상 성능 패널 (PerfPanel)
export function perfPanel(c) {
  const d = el('div', 'perf');
  const h = el('div', 'pf-head');
  h.append(el('span', 'pf-title', c.title || '예상 성능'), el('span', 'pf-note', c.note || '예시 데이터'));
  d.append(h);
  const ch = el('div', 'pf-chart');
  const vals = c.fps.slice(0, 20);
  const mx = Math.max(1, ...vals);
  vals.forEach((v, i) => {
    const col = el('div', 'pf-col');
    const n = Math.max(1, Math.round((v / mx) * 18));
    for (let k = 0; k < n; k++) col.append(el('i', i >= vals.length - 5 ? 'hi' : k > n * 0.55 ? 'mid' : ''));
    ch.append(col);
  });
  d.append(ch);
  const cap = el('div', 'pf-cap');
  cap.append(el('span', '', 'FPS / ' + vals.length + ' SAMPLE POINTS'));
  const avg = el('span', '', 'AVG  ');
  avg.append(el('b', 'pf-avg', c.avg + ' FPS'));
  cap.append(avg);
  d.append(cap);
  const gg = el('div', 'pf-gauges');
  c.gauges.forEach((g, i) => {
    const b = el('div', 'pf-g');
    const gh = el('div', 'gh');
    gh.append(el('span', '', g.label), el('b', '', g.pct + '%'));
    b.append(gh, gaugeSvg(g.pct, i === 1));
    const gf = el('div', 'gf');
    gf.append(el('span', '', '0'), el('span', '', '100'));
    b.append(gf);
    gg.append(b);
  });
  d.append(gg);
  return d;
}

// 사양 쉽게 보기 (SpecExplain)
export function specExplain(c) {
  const d = el('div', 'spec-explain');
  const TXT = { enough: '충분해요', almost: '조금 아쉬워요', short: '부족해요', over: '필요 이상이에요' };
  const h = el('div', 'se-sum');
  h.append(el('b', '', '내 용도 적합도 ' + c.score + '점'), document.createTextNode(' · ' + c.verdict));
  d.append(h, el('div', 'se-legend', '막대 = 이 노트북 수준 · ▲ = 내 용도에 필요한 수준'));
  c.rows.forEach((r) => {
    const st = TXT[r.status] ? r.status : 'enough';
    const row = el('div', 'se-row ' + st);
    const top = el('div', 'se-top');
    top.append(el('span', 'se-label', r.label), el('span', 'se-val', r.value), el('span', 'se-chip ' + st, TXT[st]));
    row.append(top);
    const g = el('div', 'gauge');
    const n = el('div', 'gauge-need');
    for (let i = 1; i <= 5; i++) {
      g.append(el('span', 'seg' + (i <= r.level ? ' on' : '')));
      n.append(el('span', '', i === r.need ? '▲' : ''));
    }
    row.append(g, n, el('div', 'se-plain', r.plain));
    d.append(row);
  });
  return d;
}

// 근거 카드 (EvidenceCard)
export function evidenceCard({ sourceName, snippet, score }) {
  const d = el('div', 'ev');
  d.append(el('div', 'src', sourceName), el('div', '', snippet));
  if (typeof score === 'number') d.append(el('div', 'sc', '관련도 ' + Math.round(score * 100) + '%'));
  return d;
}
