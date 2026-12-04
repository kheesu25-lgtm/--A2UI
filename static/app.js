/* A2UI v1.0 최소 렌더러 + 대화/음성(VUI) 로직
 * - 에이전트는 JSON 메시지(createSurface / updateComponents / updateDataModel)만 보낸다.
 * - 카탈로그에 등록된 컴포넌트만 그리고, 모르는 컴포넌트는 무시한다. 화면에는 textContent만 쓴다.
 */
const $ = id => document.getElementById(id);
const log = $('log'), txt = $('txt'), mic = $('mic'), hint = $('hint');
const won = n => Number(n || 0).toLocaleString('ko-KR') + '원';
const ICONS = {   // 단순한 선 아이콘(고정 문자열만 사용). 색은 글자색(currentColor)을 따른다
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  alert: '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.5v.01"/>',
  x: '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
};
function icon(name) { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'ico'); s.setAttribute('aria-hidden', 'true'); s.innerHTML = ICONS[name] || ''; return s; }
const NS_SVG = 'http://www.w3.org/2000/svg';
/* 반원 계기판: 눈금 호 + 채움 호 + 픽셀 바늘. pct는 0~100 */
function gaugeSvg(pct, hot) {
  const p = Math.max(0, Math.min(100, Number(pct) || 0)) / 100, s = document.createElementNS(NS_SVG, 'svg');
  s.setAttribute('viewBox', '0 0 80 50'); s.setAttribute('class', 'gauge-svg' + (hot ? ' hot' : '')); s.setAttribute('role', 'img'); s.setAttribute('aria-label', '계기판 ' + Math.round(p * 100) + '%');
  const R = 32, cx = 40, cy = 44, len = Math.PI * R, arc = 'M ' + (cx - R) + ' ' + cy + ' A ' + R + ' ' + R + ' 0 0 1 ' + (cx + R) + ' ' + cy;
  const mk = (tag, a) => { const e = document.createElementNS(NS_SVG, tag); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); s.append(e); return e; };
  mk('path', { class: 'trk', d: arc }); mk('path', { class: 'val', d: arc, 'stroke-dasharray': (len * p).toFixed(1) + ' ' + len.toFixed(1) });
  const th = Math.PI * (1 - p); mk('line', { class: 'needle', x1: cx, y1: cy, x2: (cx + 26 * Math.cos(th)).toFixed(1), y2: (cy - 26 * Math.sin(th)).toFixed(1) });
  mk('rect', { class: 'hub', x: cx - 2, y: cy - 2, width: 4, height: 4 });
  return s;
}
function withIcon(cls, name, text) { const e = el('span', cls); e.append(icon(name), document.createTextNode(text)); return e; }
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }

/* ================= A2UI 렌더러 ================= */
const surfaces = {};   // surfaceId -> {el, comps, data}
const MAX_DEPTH = 12;

function getPath(data, p) {
  if (p === '/' || p === '') return data;
  let cur = data;
  for (const k of p.split('/').slice(1)) { if (cur == null) return undefined; cur = cur[k]; }
  return cur;
}
function setPath(s, p, v) {
  if (p === '/' || p === '' || p === undefined) { s.data = (v && typeof v === 'object') ? v : {}; return; }
  const keys = p.split('/').slice(1); let cur = s.data;
  keys.slice(0, -1).forEach(k => { if (typeof cur[k] !== 'object' || cur[k] === null) cur[k] = {}; cur = cur[k]; });
  if (v === null) delete cur[keys.at(-1)]; else cur[keys.at(-1)] = v;
}
function surfaceValue(s, p) { let o = s.data; for (const k of String(p).split('/').filter(Boolean)) { if (o == null) return undefined; o = o[k]; } return o; }
function syncShowWhen(sid) {
  const s = surfaces[sid]; if (!s) return;
  document.querySelectorAll('details[data-show-path]').forEach(d => {
    if (d.dataset.sid !== sid) return;
    const cur = surfaceValue(s, d.dataset.showPath); const on = Array.isArray(cur) && cur.includes(d.dataset.showValue);
    d.hidden = !on; if (!on) d.open = false;
  });
}
function resolve(s, v) {                       // {"@path": "/x"} 바인딩 해석 (깊은 값 포함)
  if (Array.isArray(v)) return v.map(x => resolve(s, x));
  if (v && typeof v === 'object') {
    if ('@path' in v) return getPath(s.data, v['@path']);
    return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, resolve(s, x)]));
  }
  return v;
}

function handleMessage(m) {
  if (m.version !== '1.0') return console.warn('지원하지 않는 버전', m.version);
  if (m.createSurface) {
    const { surfaceId } = m.createSurface;
    if (surfaces[surfaceId]) return console.warn('중복 surfaceId', surfaceId);
    const box = el('section', 'surface'); (turnBox || log).append(box);   // 한 응답의 화면은 같은 묶음(.turn) 안에 둔다
    surfaces[surfaceId] = { el: box, comps: {}, data: {} };
  } else if (m.updateComponents) {
    const s = surfaces[m.updateComponents.surfaceId]; if (!s) return;
    (m.updateComponents.components || []).forEach(c => { if (c && c.id) s.comps[c.id] = c; });
    paint(m.updateComponents.surfaceId);
  } else if (m.updateDataModel) {
    const d = m.updateDataModel, s = surfaces[d.surfaceId]; if (!s) return;
    setPath(s, d.path ?? '/', d.value); paint(d.surfaceId);
  } else if (m.deleteSurface) {
    const s = surfaces[m.deleteSurface.surfaceId]; if (s) { s.el.remove(); delete surfaces[m.deleteSurface.surfaceId]; }
  }
}
function paint(sid) {
  const s = surfaces[sid]; if (!s || !s.comps.root) return;
  const node = build(sid, 'root', 0);
  if (node) s.el.replaceChildren(node);
}
function build(sid, id, depth) {
  const s = surfaces[sid], c = s.comps[id];
  if (!c || depth > MAX_DEPTH) return null;
  const fn = CATALOG[c.component];
  if (!fn) { console.warn('카탈로그에 없는 컴포넌트:', c.component); return null; }
  const kids = ids => (ids || []).map(i => build(sid, i, depth + 1)).filter(Boolean);
  return fn(c, { sid, s, kids, one: i => build(sid, i, depth + 1), v: x => resolve(s, x) });
}

function actionBtn(label, cls, c, X) {
  const b = el('button', 'btn ' + cls, label);
  b.onclick = () => dispatchAction(X.sid, c, label);
  return b;
}

/* 케이스 종류별 모양 그림. 서버는 케이스 id만 보내고, 알 수 없는 id는 그림 없이 그린다(서버가 보낸 마크업은 쓰지 않음). */
const CASE_KIND = {
  'case-itx': { w: 46, h: 56, win: false, fans: 1 }, 'case-compact': { w: 52, h: 70, win: false, fans: 1 },
  'case-matx': { w: 58, h: 82, win: true, fans: 2 }, 'case-atx': { w: 68, h: 94, win: true, fans: 3 },
};
/* 부품 가이드용 선화 그림(부품 사진이 아닌 개념 그림). 고정 SVG라 데이터가 섞이지 않는다. */
const PART_SVG = {
  cpu: '<rect x="55" y="25" width="50" height="50" rx="3"/><rect x="66" y="36" width="28" height="28"/><text x="80" y="55" text-anchor="middle" class="t">CPU</text>' +
    [0, 1, 2, 3, 4].map(i => `<path d="M${62 + i * 9} 25v-9M${62 + i * 9} 75v9M55 ${32 + i * 9}h-9M105 ${32 + i * 9}h9"/>`).join(''),
  gpu: '<rect x="22" y="22" width="116" height="46" rx="3"/><circle cx="62" cy="45" r="16"/><circle cx="62" cy="45" r="5"/><circle cx="108" cy="45" r="16"/><circle cx="108" cy="45" r="5"/><path d="M30 68v10h60v-10M14 26v38"/><text x="80" y="18" text-anchor="middle" class="t">GPU</text>',
  ram: '<rect x="14" y="30" width="132" height="34" rx="2"/>' + [0, 1, 2, 3].map(i => `<rect x="${24 + i * 30}" y="38" width="22" height="16"/>`).join('') + '<path d="M14 64v6M146 64v6"/>' + Array.from({ length: 14 }, (_, i) => `<path d="M${22 + i * 9} 64v6"/>`).join('') + '<path d="M78 64v-6h6v6" /><text x="80" y="22" text-anchor="middle" class="t">RAM</text>',
  ssd: '<rect x="18" y="32" width="124" height="30" rx="3"/><rect x="30" y="39" width="26" height="16"/><rect x="62" y="39" width="26" height="16"/><rect x="94" y="39" width="18" height="16"/><path d="M142 38v18"/><path d="M118 62v6M124 62v6M130 62v6"/><text x="80" y="24" text-anchor="middle" class="t">SSD</text>',
  display: '<rect x="30" y="14" width="100" height="58" rx="3"/><rect x="36" y="20" width="88" height="46"/><path d="M60 72l-6 12h52l-6-12"/><path d="M36 43h88M80 20v46" class="dim"/>',
  battery: '<rect x="22" y="28" width="104" height="38" rx="3"/><path d="M126 38h8v18h-8"/><rect x="29" y="35" width="20" height="24"/><rect x="53" y="35" width="20" height="24"/><rect x="77" y="35" width="20" height="24"/><path d="M104 36l-6 12h8l-6 12" class="dim"/>',
  os: '<rect x="28" y="16" width="104" height="62" rx="3"/><path d="M28 28h104"/><circle cx="37" cy="22" r="2"/><circle cx="45" cy="22" r="2"/><rect x="38" y="36" width="36" height="16"/><rect x="82" y="36" width="40" height="16"/><rect x="38" y="58" width="36" height="14"/><rect x="82" y="58" width="40" height="14"/>',
  overview: '<rect x="62" y="34" width="36" height="26" rx="2"/><text x="80" y="51" text-anchor="middle" class="t">CPU</text><rect x="8" y="10" width="38" height="22" rx="2"/><text x="27" y="25" text-anchor="middle" class="t">RAM</text><rect x="114" y="10" width="38" height="22" rx="2"/><text x="133" y="25" text-anchor="middle" class="t">GPU</text><rect x="8" y="64" width="38" height="22" rx="2"/><text x="27" y="79" text-anchor="middle" class="t">SSD</text><rect x="114" y="64" width="38" height="22" rx="2"/><text x="133" y="79" text-anchor="middle" class="t">화면</text><path d="M46 21h8l8 17M114 21h-8l-8 17M46 75h8l8-17M114 75h-8l-8-17" class="dim"/>',
};
function partArt(id) {
  const k = PART_SVG[id]; if (!k) return null;
  const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 160 90'); s.setAttribute('class', 'part-art'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', '부품 개념 그림(제품 사진이 아니에요)');
  s.innerHTML = k;                                    // 위에 적은 고정 문자열만 쓴다
  return s;
}

function caseArt(id) {
  const k = CASE_KIND[id]; if (!k) return null;
  const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 120 100'); s.setAttribute('class', 'case-art'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', '케이스 모양 예시 (제품 사진이 아니에요)');
  const mk = (tag, a) => { const e = document.createElementNS(NS, tag); for (const [n, v] of Object.entries(a)) e.setAttribute(n, v); s.append(e); return e; };
  const x = (120 - k.w) / 2, y = 94 - k.h;
  mk('rect', { class: 'body', x, y, width: k.w, height: k.h, rx: 6, 'stroke-width': 2 });
  mk('rect', { class: 'acc', x: x + 6, y: y + k.h, width: 9, height: 3, rx: 1 }); mk('rect', { class: 'acc', x: x + k.w - 15, y: y + k.h, width: 9, height: 3, rx: 1 });
  mk('circle', { class: 'acc', cx: x + k.w / 2, cy: y + 8, r: 2.5 });
  for (let i = 0; i < 3; i++) mk('line', { class: 'acc', x1: x + 10, x2: x + k.w - 10, y1: y + 16 + i * 4, y2: y + 16 + i * 4 });
  if (k.win) mk('rect', { class: 'glass', x: x + k.w * 0.5, y: y + k.h * 0.38, width: k.w * 0.4, height: k.h * 0.4, rx: 3 });
  for (let i = 0; i < k.fans; i++) mk('circle', { class: 'acc', cx: x + k.w / 2 - (k.fans - 1) * 7 + i * 14, cy: y + k.h - 9, r: 5 });
  return s;
}

const CATALOG = {
  /* ---- 기본 카탈로그 ---- */
  Column: (c, X) => { const d = el('div', 'a-col'); d.append(...X.kids(c.children)); return d; },
  Row: (c, X) => { const d = el('div', 'a-row'); d.append(...X.kids(c.children)); return d; },
  List: (c, X) => { const d = el('div', 'a-list ' + (c.direction || 'vertical')); d.append(...X.kids(c.children)); return d; },
  Card: (c, X) => { const d = el('div', 'a-card'); const k = X.one(c.child); if (k) d.append(k); return d; },
  Divider: () => el('hr', 'a-div'),
  Text: (c, X) => el('p', 'a-text ' + (c.variant || 'body'), String(X.v(c.text) ?? '')),
  Button: (c, X) => {
    const b = el('button', 'btn ' + (c.variant || 'default')); const k = X.one(c.child); if (k) b.append(k);
    b.onclick = () => dispatchAction(X.sid, c, b.textContent); return b;
  },
  Slider: (c, X) => {
    const w = el('div', 'a-card slider'), path = c.value && c.value['@path'];
    const min = c.min ?? 0, max = c.max, step = c.steps ? (max - min) / c.steps : 1;
    const lab = el('div'), val = el('span', 'val'); lab.append(String(X.v(c.label) ?? '') + ': ', val);
    const i = document.createElement('input'); i.type = 'range'; i.min = min; i.max = max; i.step = step;
    i.value = X.v(c.value) ?? min; val.textContent = i.value; i.setAttribute('aria-label', String(c.label || '슬라이더'));
    i.oninput = () => { val.textContent = i.value; if (path) setPath(X.s, path, Number(i.value)); };
    w.append(lab, i); return w;
  },
  /* 도메인 커스텀: 글자 입력(값은 데이터 경로에 문자열로) */
  TextInput: (c, X) => {
    const w = el('div', 'a-card textin'), path = c.value && c.value['@path'];
    const id = 'ti' + Math.random().toString(36).slice(2, 8);
    const lab = el('label', 'ti-label', String(X.v(c.label) ?? '')); lab.htmlFor = id;
    const i = document.createElement('input'); i.type = 'text'; i.id = id; i.maxLength = 60; i.autocomplete = 'off';
    i.placeholder = c.placeholder || ''; i.value = String(X.v(c.value) ?? '');
    i.oninput = () => { if (path) setPath(X.s, path, i.value); };
    w.append(lab, i); return w;
  },
  /* 도메인 커스텀: 이름을 하나씩 입력해 태그로 추가(값은 문자열 배열). Enter 또는 추가 버튼 */
  TagInput: (c, X) => {
    const w = el('div', 'a-card taginput'), path = c.value && c.value['@path'];
    const tags = Array.isArray(X.v(c.value)) ? X.v(c.value).slice() : [];
    const id = 'tg' + Math.random().toString(36).slice(2, 8);
    const lab = el('label', 'ti-label', String(X.v(c.label) ?? '')); lab.htmlFor = id;
    const row = el('div', 'a-row'), i = document.createElement('input');
    i.type = 'text'; i.id = id; i.maxLength = 40; i.autocomplete = 'off'; i.placeholder = c.placeholder || '';
    const add = el('button', 'btn', '추가'); add.type = 'button';
    const chips = el('div', 'chips');
    const paint = () => { chips.replaceChildren(...tags.map((t, k) => { const b = el('button', 'chip-btn', t + '  ×'); b.type = 'button'; b.setAttribute('aria-label', t + ' 삭제'); b.setAttribute('aria-pressed', 'true'); b.onclick = () => { tags.splice(k, 1); commit(); paint(); }; return b; })); };
    const commit = () => { if (path) setPath(X.s, path, tags.slice()); };
    const push = () => { const v = i.value.trim().slice(0, 40); if (!v || tags.includes(v) || tags.length >= 3) { i.value = ''; return; } tags.push(v); i.value = ''; commit(); paint(); };
    add.onclick = push; i.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); push(); } });
    row.append(i, add); w.append(lab, row, chips, el('div', 'a-text caption', '최대 3개까지 한 번에 찾아와요.')); paint(); return w;
  },
  /* 도메인 커스텀: 부품별 최저가 비교(쇼핑 검색 결과, 막대그래프 없이 목록만). 링크는 https만, 새 창으로 */
  PriceCompare: c => {
    const d = el('div', 'a-card pricecmp'), won2 = n => Number(n).toLocaleString('ko-KR') + '원';
    const head = el('div', 'a-text', c.found
      ? (c.example ? '예시 최저가 합계 ' : `조회된 ${c.found}/${c.count}개 부품 · 조회된 부품 합계 `)
      : '가격이 확인된 부품이 없어요.');
    if (c.found) head.append(el('b', 'price', won2(c.total)));
    d.append(head);
    (c.rows || []).forEach(r => {
      const row = el('div', 'pc-row'), top = el('div', 'top');
      const nm = el('div'); nm.append(el('div', 'cat', r.label), el('div', 'nm', r.name)); top.append(nm);
      if (r.best) top.append(el('span', 'price', won2(r.best)));
      row.append(top);
      if (r.trend && r.trend.diff) {                     // 직전 조회 대비 변동 (가격 하락 알람의 바탕)
        row.append(el('span', 'se-chip ' + (r.trend.diff < 0 ? 'enough' : 'short'), (r.trend.diff < 0 ? '▼ ' : '▲ ') + won2(Math.abs(r.trend.diff)) + (r.trend.diff < 0 ? ' 하락' : ' 상승') + ' (지난 조회 대비)'));
      }
      if (r.status === 'skipped') row.append(el('div', 'a-text caption', '제품마다 달라서 비교에서 제외했어요.'));
      else if (r.status === 'nomatch') row.append(el('div', 'a-text caption', '같은 사양의 상품을 찾지 못했어요.'));
      else if (r.status === 'error') row.append(el('div', 'a-text caption', '조회하지 못했어요.'));
      const more = document.createElement('details'); more.className = 'pc-more';     // 판매처 목록은 접어 둔다
      if ((r.offers || []).length) { more.append(el('summary', '', '판매처 ' + r.offers.length + '곳 보기')); row.append(more); }
      (r.offers || []).forEach((o, i) => {
        const line = el('div', 'pc-offer'); line.append(el('span', '', (i === 0 ? '최저 ' : '') + o.mall), el('span', 'price2', won2(o.price)));
        if (/^https:\/\//.test(o.link)) { const a = document.createElement('a'); a.href = o.link; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.textContent = '보기 ↗'; line.append(a); }
        more.append(line);
      });
      d.append(row);
    });
    d.append(el('div', 'a-text caption', c.example ? '판매처와 금액은 예시이며 구매 링크는 제공하지 않아요.'
      : `현재 견적 가격(가상 데이터) ${won2(c.reference)}와는 비교하지 않아요. 가격은 조회 시점 기준이며 쇼핑몰에서 달라질 수 있어요.`));
    return d;
  },
  /* 도메인 커스텀: 내 컴퓨터 사양 카드 */
  MyPcCard: c => {
    const d = el('div', 'a-card mypc');
    const h = el('div', 'top'); h.append(el('span', 'nm', c.name), el('span', 'se-chip enough', c.source || '')); d.append(h);
    const t = document.createElement('table'); t.className = 'g-tbl';
    (c.rows || []).forEach(r => { const tr = document.createElement('tr'); tr.append(el('th', '', r.label), el('td', '', r.value)); t.append(tr); });
    const w = el('div', 'tbl'); w.append(t); d.append(w);
    (c.notes || []).forEach(n => d.append(el('div', 'a-text caption', '※ ' + n))); return d;
  },
  /* 도메인 커스텀: 게임·AI가 이 PC로 어느 정도 돌아가는지(내 PC가 있으면 나란히 비교) */
  RunGuide: c => {
    const d = el('div', 'a-card rungu'); d.append(el('div', 'nm', c.title || '실행 가이드'));
    const rows = c.rows || [], okN = rows.filter(r => r.status === 'rec').length;
    if (rows.length) {                                   // 전체 게임 수와 쾌적하게 실행되는 게임 수를 반원 계기판 + 분수로
      const head = el('div', 'rg-head'), gw = el('div'); gw.style.width = '88px'; gw.append(gaugeSvg(okN / rows.length * 100, okN === rows.length));
      const sm = el('div', 'rg-sum'); sm.append(el('div', 'rg-frac', okN + ' / ' + rows.length)); if (c.summary) sm.append(el('div', 'a-text caption', c.summary));
      head.append(gw, sm); d.append(head);
    } else if (c.summary) d.append(el('div', 'a-text caption', c.summary));
    const ST = { rec: 'enough', min: 'almost', low: 'short' };
    const chip = (label, st) => el('span', 'se-chip ' + (ST[st] || 'almost'), label);
    (c.rows || []).forEach(r => {
      const row = el('div', 'rg-row ' + (ST[(r.mine || r).status] || 'almost'));
      const top = el('div', 'rg-top'); top.append(el('span', 'rg-name', r.name));
      const chips = el('span', 'rg-chips');
      if (r.mine) { chips.append(el('span', 'rg-tag', '내 PC'), chip(r.mine.label, r.mine.status), el('span', 'rg-tag', '→ 추천 PC'), chip(r.label, r.status)); }
      else chips.append(chip(r.label, r.status));
      top.append(chips); row.append(top);
      row.append(el('div', 'se-plain', r.mine ? r.mine.detail : r.detail));
      if (r.note) row.append(el('div', 'a-text caption', r.note));
      if (r.ai) {                                         // AI가 검색해서 찾은 사양: 추정임을 밝히고 원문·출처를 보여 준다
        const a = el('div', 'rg-ai'); a.append(el('b', '', r.ai.grounded ? 'AI가 검색해서 찾은 사양(추정)' : 'AI 지식 기반 추정(검색 못 함)'));
        if (r.ai.raw_min) a.append(el('div', '', '최소: ' + r.ai.raw_min)); if (r.ai.raw_rec) a.append(el('div', '', '권장: ' + r.ai.raw_rec));
        (r.ai.sources || []).forEach(s => { if (/^https:\/\//.test(s.url)) { const l = document.createElement('a'); l.href = s.url; l.target = '_blank'; l.rel = 'noopener noreferrer'; l.textContent = '출처: ' + s.title; a.append(l); } });
        a.append(el('div', '', '공식 사양과 다를 수 있어요. 구매 전에 확인하세요.')); row.append(a);
      }
      d.append(row);
    });
    return d;
  },
  /* 도메인 커스텀: 슬라이더 + 직접 입력(만원) + 양 끝 값 표시. 둘은 서로 연동 */
  BudgetInput: (c, X) => {
    const w = el('div', 'a-card budget'), path = c.value && c.value['@path'];
    const min = c.min ?? 0, max = c.max ?? 100, step = c.step || 1, unit = c.unit || '만원';
    const clamp = v => Math.max(min, Math.min(max, Math.round(v)));
    const cur = clamp(Number(X.v(c.value)) || min);
    const top = el('div', 'bd-top'); top.append(el('span', 'bd-label', String(X.v(c.label) ?? '')));
    const box = el('label', 'bd-box'), num = document.createElement('input');
    num.type = 'number'; num.inputMode = 'numeric'; num.min = min; num.max = max; num.step = 1; num.value = cur;
    num.setAttribute('aria-label', (c.label || '예산') + ' 직접 입력 (' + unit + ')');
    box.append(num, el('span', 'bd-unit', unit)); top.append(box);
    const rg = document.createElement('input'); rg.type = 'range'; rg.min = min; rg.max = max; rg.step = step; rg.value = cur;
    rg.setAttribute('aria-label', (c.label || '예산') + ' 슬라이더');
    const seg = el('div', 'bd-seg'), cells = Array.from({ length: 20 }, () => el('i')), cursor = el('div', 'bd-cursor');
    seg.append(...cells, cursor, rg);                  // 막대는 20개 사각 세그먼트, 커서는 (값-최솟값)/(최댓값-최솟값) 위치
    const paintSeg = v => { const p = max > min ? (v - min) / (max - min) : 0; cells.forEach((cl, i) => cl.classList.toggle('on', i < Math.round(p * 20))); cursor.style.left = (p * 100) + '%'; };
    paintSeg(cur);
    const ends = el('div', 'bd-ends'); ends.append(el('span', '', min + unit), el('span', '', max + unit));
    const hint = el('div', 'bd-hint', '숫자를 직접 입력해도 돼요 (' + min + '~' + max + unit + ')');
    const commit = v => { if (path) setPath(X.s, path, v); };
    rg.oninput = () => { num.value = rg.value; hint.classList.remove('warn'); commit(Number(rg.value)); paintSeg(Number(rg.value)); };
    num.oninput = () => {                         // 입력 중에는 숫자만 반영, 범위 밖이면 안내
      const raw = Number(num.value); if (num.value === '' || Number.isNaN(raw)) return;
      const v = clamp(raw); rg.value = v; commit(v); paintSeg(v);
      hint.classList.toggle('warn', raw < min || raw > max);
      hint.textContent = (raw < min || raw > max) ? min + '~' + max + unit + ' 사이로 맞춰 드렸어요' : '숫자를 직접 입력해도 돼요 (' + min + '~' + max + unit + ')';
    };
    num.onchange = () => { const v = clamp(Number(num.value) || min); num.value = v; rg.value = v; commit(v); paintSeg(v); };   // 포커스를 벗어나면 확정
    w.append(top, seg, ends, hint); return w;
  },
  ChoicePicker: (c, X) => {
    const w = el('div', 'a-card picker'), path = c.value && c.value['@path'];
    const multi = c.variant === 'multipleSelection';
    if (c.label) w.append(el('div', 'lab', String(X.v(c.label))));
    const box = el('div', 'chips'); const cur = () => (Array.isArray(X.v(c.value)) ? X.v(c.value) : []);
    (c.options || []).forEach(o => {
      const b = el('button', 'chip-btn', String(X.v(o.label))); b.type = 'button';
      b.setAttribute('aria-pressed', cur().includes(o.value));
      b.onclick = () => {
        let v = cur().slice();
        if (multi) v = v.includes(o.value) ? v.filter(x => x !== o.value) : [...v, o.value]; else v = [o.value];
        if (path) setPath(X.s, path, v);
        [...box.children].forEach((x, k) => x.setAttribute('aria-pressed', v.includes(c.options[k].value)));
      };
      box.append(b);
    });
    w.append(box); return w;
  },
  Tabs: (c, X) => {
    const w = el('div', 'a-card'), head = el('div', 'tabs-h'), body = el('div');
    const show = i => { body.replaceChildren(X.one(c.tabs[i].child) || el('span')); [...head.children].forEach((b, k) => b.setAttribute('aria-pressed', k === i)); };
    (c.tabs || []).forEach((t, i) => { const b = el('button', 'chip-btn', String(X.v(t.title))); b.onclick = () => show(i); head.append(b); });
    w.append(head, body); if ((c.tabs || []).length) show(0); return w;
  },

  /* ---- 도메인 커스텀 카탈로그 (catalog/laptop_catalog.json) ---- */
  /* 홈 메뉴 칩: 투명 배경 + 사각 도트, 역할별 색(laptop/pc/guide/mypc) */
  MenuChip: (c, X) => {
    const b = el('button', 'menu-chip ' + (['laptop', 'pc', 'guide', 'mypc'].includes(c.tone) ? c.tone : 'laptop'), c.label); b.type = 'button';
    b.onclick = () => dispatchAction(X.sid, c, c.label); return b;
  },
  /* 제품 사진: 사양 자료의 사진 주소(다나와 이미지 서버)만 허용. 불러오지 못하면 조용히 감춘다. */
  ProductPhoto: c => {
    const w = el('div', 'prod-photo'); let u;
    try { u = new URL(String(c.url)); } catch (e) { return w; }
    if (u.protocol !== 'https:' || u.hostname !== 'img.danuri.io') return w;
    const i = document.createElement('img'); i.src = u.href; i.alt = String(c.alt || '제품 사진'); i.loading = 'lazy'; i.referrerPolicy = 'no-referrer';
    i.onerror = () => w.remove(); w.append(i, el('div', 'case-art-cap', '제품 사진(다나와)')); return w;
  },
  /* 용도 선택: 넓은 외곽선 버튼 6개(2열). 누르면 선택을 저장하고 곧바로 용도별 세부 질문으로 넘어간다. */
  UsePicker: (c, X) => {
    const g = el('div', 'use-grid'), path = c.value && c.value['@path'];
    const cur = () => (Array.isArray(X.v(c.value)) ? X.v(c.value) : []);
    (c.options || []).forEach(o => {
      const b = el('button', 'use-btn', String(X.v(o.label))); b.type = 'button';
      b.setAttribute('aria-pressed', cur().includes(o.value));
      b.onclick = () => {
        if (!c.multi && busy) return;
        let v = cur().slice();
        if (c.multi) {                                   // 여러 개 선택: 눌러서 켜고 끄고, 고른 작업의 세부 설정만 보인다
          v = v.includes(o.value) ? v.filter(x => x !== o.value) : [...v, o.value];
          if (path) setPath(X.s, path, v);
          [...g.children].forEach((x, k) => x.setAttribute('aria-pressed', v.includes(c.options[k].value)));
          syncShowWhen(X.sid);
        } else {
          if (path) setPath(X.s, path, [o.value]);
          [...g.children].forEach(x => x.setAttribute('aria-pressed', String(x === b)));
          dispatchAction(X.sid, c, o.label);
        }
      };
      g.append(b);
    });
    return g;
  },
  /* 예상 성능 패널(예시 데이터): FPS 분절 막대 + CPU·GPU·RAM 반원 계기판. 예시임을 화면에 표시한다. */
  PerfPanel: c => {
    const d = el('div', 'perf'); const h = el('div', 'pf-head'); h.append(el('span', 'pf-title', c.title || '예상 성능'), el('span', 'pf-note', c.note || '예시 데이터')); d.append(h);
    const ch = el('div', 'pf-chart'); ch.setAttribute('role', 'img'); ch.setAttribute('aria-label', '예시 FPS 그래프, 평균 ' + c.avg + ' FPS');
    const vals = (c.fps || []).slice(0, 20), mx = Math.max(1, ...vals);
    vals.forEach((v, i) => { const col = el('div', 'pf-col'), n = Math.max(1, Math.round(v / mx * 18)); for (let k = 0; k < n; k++) col.append(el('i', i >= vals.length - 5 ? 'hi' : (k > n * 0.55 ? 'mid' : ''))); ch.append(col); });
    d.append(ch);
    const cap = el('div', 'pf-cap'); cap.append(el('span', '', 'FPS / ' + vals.length + ' SAMPLE POINTS')); const avg = el('span', '', 'AVG  '); avg.append(el('b', 'pf-avg', c.avg + ' FPS')); cap.append(avg); d.append(cap);
    const gg = el('div', 'pf-gauges');
    (c.gauges || []).forEach((g, i) => { const b = el('div', 'pf-g'); const gh = el('div', 'gh'); gh.append(el('span', '', g.label), el('b', '', g.pct + '%')); b.append(gh, gaugeSvg(g.pct, i === 1)); const gf = el('div', 'gf'); gf.append(el('span', '', '0'), el('span', '', '100')); b.append(gf); gg.append(b); });
    d.append(gg); return d;
  },
  Heading: c => {        // variant "section" = 한 묶음의 소제목(구분선 + 색 막대), 기본 = 화면 제목
    const d = el('div', 'a-heading' + (c.variant === 'section' ? ' section' : '') + (c.variant === 'question' ? ' q' : ''));
    d.append(el(c.variant === 'section' ? 'h4' : 'h3', '', c.text)); if (c.sub) d.append(el('p', '', c.sub)); return d;
  },
  LaptopCard: (c, X) => {
    const d = el('div', 'a-card item ' + (c.variant === 'featured' ? 'featured' : ''));
    const t = el('div', 'top'); t.append(el('span', 'nm', c.name), el('span', 'price', won(c.price))); d.append(t);
    if (c.fit) {                                   // 내 용도 적합도: 점수 + 막대 + 강점/약점 (한눈에 비교)
      const f = c.fit, band = f.score >= 78 ? 'good' : f.score >= 62 ? 'ok' : 'warn', m = el('div', 'fit');
      const head = el('div', 'fit-head'); head.append(el('span', 'fit-label', '내 용도 적합도'), el('span', 'fit-score ' + band, f.score + '점'));
      const bar = el('div', 'fit-bar'), fill = el('div', 'fit-fill ' + band); fill.style.width = Math.max(0, Math.min(100, f.score)) + '%'; bar.append(fill);
      m.append(head, bar, el('div', 'fit-verdict', f.verdict));
      const chips = el('div', 'specs');
      (f.strengths || []).forEach(x => chips.append(withIcon('spec good', 'check', x)));
      (f.weaknesses || []).forEach(x => chips.append(withIcon('spec warn', 'alert', x)));
      m.append(chips); d.append(m);
    }
    if (c.reason) d.append(el('div', 'reason', c.reason));
    const sp = el('div', 'specs'); (c.specs || []).forEach(x => sp.append(el('span', 'spec', x))); d.append(sp);
    const b = actionBtn(c.actionLabel || '선택', 'primary', c, X); b.classList.add('act'); d.append(b); return d;
  },
  PartCard: (c, X) => {      // tag(추천), notes(게임 영향·예산·호환 이유 배지), disabled(고를 수 없음)는 부품별 선택 화면에서 쓴다
    const d = el('div', 'a-card item' + (c.tag ? ' featured' : '') + (c.disabled ? ' off' : ''));
    const art = c.image ? caseArt(c.image) : null;          // 케이스 종류별 모양 그림(빈 케이스만, 조립된 완성 모습은 보여주지 않는다)
    if (art) { const w = el('div', 'case-art-wrap'); w.append(art, el('div', 'case-art-cap', '케이스 모양 예시 (제품 사진이 아니에요)')); d.append(w); }
    d.append(el('div', 'cat', c.category));
    const t = el('div', 'top'); t.append(el('span', 'nm', c.name), el('span', 'price', (c.price || c.free) ? won(c.price || 0) : '')); d.append(t);
    if (c.spec) d.append(el('div', 'a-text caption', c.spec));
    const bd = el('div', 'specs');
    if (c.tag) bd.append(withIcon('badge ok', 'check', c.tag));
    if (['warn', 'error'].includes(c.status) && !(c.disabled && c.notes?.length)) {
      bd.append(CATALOG.CompatBadge({ status: c.status, text: c.status === 'error' ? '호환 불가' : '확인 필요' }));
    }
    for (const note of c.notes || []) {
      bd.append(note.tone === 'ok'
        ? el('span', 'a-text caption', String(note.text))
        : withIcon('badge ' + (note.tone === 'error' ? 'error' : 'warn'), note.tone === 'error' ? 'x' : 'alert', String(note.text)));
    }
    if (bd.childElementCount) d.append(bd);
    const b = actionBtn(c.actionLabel || '선택', c.tag ? 'primary' : '', c, X); b.classList.add('act');
    if (c.disabled) { b.disabled = true; b.setAttribute('aria-disabled', 'true'); }
    d.append(b);
    const event = c.action?.event;
    if (['wizard_pick', 'pick_part'].includes(event?.name)) {
      const id = resolve(X.s, event.context || {}).id;
      if (typeof id === 'string' && id !== 'none') {
        d.dataset.partId = id;
        d.dataset.partLabel = b.textContent;
        paintPartSelection(d);
      }
    }
    return d;
  },
  /* 도메인 커스텀: 부품별 선택의 진행 단계 (✓ 지난 단계 / 현재 / 남은 단계) */
  Stepper: c => {
    const w = el('div', 'stepper'); w.setAttribute('aria-label', '진행 ' + c.index + '/' + c.count);
    (c.steps || []).forEach((s, i) => { const p = el('span', 'step ' + (['done', 'cur', 'todo'].includes(s.state) ? s.state : 'todo'));
      if (s.state === 'done') p.append(icon('check')); p.append(document.createTextNode((s.state === 'done' ? '' : (i + 1) + '  ') + s.label)); if (s.state === 'cur') p.setAttribute('aria-current', 'step'); w.append(p); });
    return w;
  },
  /* 도메인 커스텀: 지금까지 고른 부품 + 소계 + 남은 예산, 각 줄의 '바꾸기'로 그 단계부터 다시 */
  ChosenParts: (c, X) => {
    const d = el('div', 'a-card chosen'); d.append(el('div', 'a-text caption', '지금까지 고른 부품'));
    (c.rows || []).forEach((r, i) => {
      const row = el('div', 'ch-row'); row.append(el('span', 'ch-cat', r.category), el('span', 'ch-name', r.name), el('span', 'ch-price', r.price ? won(r.price) : '0원'));
      const b = el('button', 'btn', '바꾸기'); b.onclick = () => dispatchAction(X.sid, { id: (c.id || 'chosen') + '-' + i, action: r.action }, '바꾸기'); row.append(b); d.append(row);
    });
    const f = el('div', 'ch-total'); f.append(el('span', 'a-text caption', '소계' + (typeof c.remaining === 'number' ? ' · 남은 예산 약 ' + won(Math.max(0, c.remaining)) : '')), el('b', 'price', won(c.subtotal)));
    d.append(f); return d;
  },
  CompareTable: c => {
    const w = el('div', 'tbl'), t = document.createElement('table');
    const hr = document.createElement('tr'); hr.append(el('th', '', ''));
    (c.columns || []).forEach(n => hr.append(el('th', '', n))); t.append(hr);
    (c.rows || []).forEach(r => { const tr = document.createElement('tr'); tr.append(el('th', '', r.label)); (r.values || []).forEach(v => tr.append(el('td', '', v))); t.append(tr); });
    w.append(t); return w;
  },
  PriceSummary: c => {
    const d = el('div', 'a-card sum'); if (c.title) d.append(el('div', 'cat', c.title));
    const items = c.items || [];
    const isBuildQuote = items.length > 1 || /^(cpu|mb|ram|ssd|psu|case|gpu)\s*·/i.test(items[0]?.label || '');
    const exportTitle = c.exportTitle || (c.title === '항목'
      ? (isBuildQuote ? '조립 PC 견적서' : '노트북 견적서') : null);
    for (const item of items) {
      const row = el('div', exportTitle ? 'row quote-item-with-seller' : 'row');
      const product = el('span', '', item.label);
      row.append(product);
      if (exportTitle) row.append(QuoteExport.sellerLink(item, true));
      row.append(el('span', '', won(item.amount)));
      d.append(row);
    }
    const t = el('div', 'tot'); t.append(el('span', '', '합계'), el('span', 'price', won(c.total))); d.append(t);
    if (exportTitle && items.length) d.append(QuoteExport.controls(exportTitle, items, c.total));
    return d;
  },
  CompatBadge: c => withIcon('badge ' + (['ok', 'warn', 'error'].includes(c.status) ? c.status : 'warn'), { ok: 'check', warn: 'alert', error: 'x' }[c.status] || 'alert', c.text),
  EvidenceCard: c => {
    const d = el('div', 'ev'); d.append(el('div', 'src', c.sourceName), el('div', '', c.snippet));
    if (typeof c.score === 'number') d.append(el('div', 'sc', '관련도 ' + Math.round(c.score * 100) + '%')); return d;
  },
  GuideCard: c => {
    // 터미널 느낌의 간략 카드: 그림 + 한 줄 설명 + 핵심 3줄. 전체 설명은 '자세히'에 접어 둔다.
    const first = t => { const m = String(t || '').match(/^.*?[.!?요다](?=\s|$)/); return (m ? m[0] : String(t || '')).trim(); };
    const d = el('div', 'a-card guide term');
    d.append(el('div', 'term-bar', '$ guide --part ' + String(c.topic || 'part')));
    const art = partArt(c.topic); if (art) { const w = el('div', 'term-art'); w.append(art); d.append(w); }
    d.append(el('h3', 'term-title', '> ' + c.title));
    d.append(el('div', 'g-easy', c.oneLine));
    const rows = el('div', 'term-rows');
    const row = (k, v) => { const r = el('div', 'term-row'); r.append(el('span', 'k', k), el('span', 'v', v)); rows.append(r); };
    row('하는 일', first(c.role));
    (c.affects || []).slice(0, 2).forEach(a => row(a.with, first(a.effect)));
    row('살 때', first(c.buying));
    d.append(rows);
    const more = document.createElement('details'); more.className = 'sec term-more';
    more.append(el('summary', '', '자세히 보기'));
    const inner = el('div', 'a-col');
    inner.append(el('h4', 'g-h', '하는 일'), el('p', 'a-text', c.role));
    const ul = el('ul', 'g-list');
    (c.affects || []).forEach(a => { const li = el('li'); li.append(el('b', '', a.with + ' '), document.createTextNode(a.effect)); ul.append(li); });
    inner.append(el('h4', 'g-h', '서로 어떤 영향을 줘요?'), ul, el('h4', 'g-h', '살 때는 이렇게 판단하세요'), el('p', 'a-text g-buy', c.buying));
    if ((c.levels || []).length) {
      const t = document.createElement('table'); t.className = 'g-tbl';
      c.levels.forEach(l => { const tr = document.createElement('tr'); tr.append(el('th', '', l.usage), el('td', '', l.advice)); t.append(tr); });
      const w = el('div', 'tbl'); w.append(t); inner.append(el('h4', 'g-h', '용도별로 보면'), w);
    }
    more.append(inner); d.append(more);
    return d;
  },
  SpecExplain: c => {
    const d = el('div', 'spec-explain');
    const TXT = { enough: '충분해요', almost: '조금 아쉬워요', short: '부족해요', over: '필요 이상이에요' };
    if (typeof c.score === 'number') { const h = el('div', 'se-sum'); h.append(el('b', '', '내 용도 적합도 ' + c.score + '점'), document.createTextNode(' · ' + (c.verdict || ''))); d.append(h); }
    d.append(el('div', 'se-legend', '막대 = 이 노트북 수준 · ▲ = 내 용도에 필요한 수준'));
    (c.rows || []).forEach(r => {
      const st = TXT[r.status] ? r.status : 'enough', row = el('div', 'se-row ' + st);
      const top = el('div', 'se-top'); top.append(el('span', 'se-label', r.label), el('span', 'se-val', r.value), el('span', 'se-chip ' + st, TXT[st]));
      row.append(top);
      if (typeof r.level === 'number') {
        const g = el('div', 'gauge'), n = el('div', 'gauge-need');
        for (let i = 1; i <= 5; i++) { g.append(el('span', 'seg' + (i <= r.level ? ' on' : ''))); n.append(el('span', '', i === r.need ? '▲' : '')); }
        row.append(g, n);
      }
      row.append(el('div', 'se-plain', r.plain)); d.append(row);
    });
    return d;
  },
  Section: (c, X) => {
    const d = document.createElement('details'); d.className = 'sec'; if (!c.collapsed) d.open = true;
    if (c.showWhen) {                                     // 다른 값(예: 고른 작업)에 따라 나타나는 묶음
      d.dataset.sid = X.sid; d.dataset.showPath = c.showWhen.path; d.dataset.showValue = c.showWhen.value;
      const cur = X.s.data && surfaceValue(X.s, c.showWhen.path); d.hidden = !(Array.isArray(cur) && cur.includes(c.showWhen.value));
    }
    d.append(el('summary', '', c.title)); const b = el('div', 'a-col'); b.append(...X.kids(c.children)); d.append(b); return d;
  },
  InfoAlert: c => {
    const d = el('div', 'alert ' + (['warning', 'error'].includes(c.tone) ? c.tone : 'info'));
    if (c.title) d.append(el('b', '', c.title)); d.append(el('span', '', c.message)); return d;
  },
};

/* ================= 대화 / 서버 통신 ================= */
let state = null, busy = false, ctrl = null, gen = 0;
const history = [];

function toBottom() { requestAnimationFrame(() => log.scrollTo({ top: log.scrollHeight, behavior: 'smooth' })); }
let turnBox = null;      // 지금 응답의 묶음: 도우미 말 + 화면(카드들)이 한 패널 안에 들어간다
function newTurn() { turnBox = el('div', 'turn'); log.append(turnBox); return turnBox; }
function bubble(cls, t, parent) { const b = el('div', 'bubble ' + cls, t); (parent || log).append(b); if (!parent) toBottom(); return b; }

let pendingPartId = null;
function paintPartSelection(card) {
  const id = card.dataset.partId;
  const selected = Object.values(state?.build || {}).includes(id);
  const pending = pendingPartId === id;
  card.classList.toggle('is-selected', selected);
  card.classList.toggle('is-pending', pending);
  const button = card.querySelector('.act');
  if (button && !button.disabled) button.textContent = pending ? '선택 중…' : selected ? '현재 구성에 포함' : card.dataset.partLabel;
}
function syncPartSelection() {
  log.querySelectorAll('[data-part-id]').forEach(paintPartSelection);
}
function dispatchAction(sid, comp, label) {
  if (busy) return;
  const s = surfaces[sid], ev = comp.action && comp.action.event; if (!s || !ev) return;
  const ctxVals = resolve(s, ev.context || {});
  const tabOf = { restart: 'home', guide_menu: 'guide', show_guide: 'guide', show_my_pc: 'mypc', show_settings: 'mypc', settings_details: 'mypc', save_settings: 'mypc', clear_settings: 'mypc', ask_build_conditions: 'pc', pick_use: 'pc', use_submit: 'pc', use_generic: 'pc', set_build_conditions: 'pc', check_my_pc: 'pc', start_wizard: 'pc', wizard_pick: 'pc', wizard_back: 'pc', wizard_goto: 'pc', wizard_auto: 'pc', price_compare: 'pc', price_example: 'pc' };
  if (ev.name === 'set_mode') setTab(ctxVals.mode === 'build' ? 'pc' : 'laptop'); else if (tabOf[ev.name]) setTab(tabOf[ev.name]);
  const action = { name: ev.name, surfaceId: sid, sourceComponentId: comp.id, timestamp: new Date().toISOString(), context: ctxVals };
  if (ev.userMessage) action.userMessage = ev.userMessage;
  send({ action }, (label || '').replace(/^[^\w가-힣]+/, '').trim() || ev.name);
}

const quoteSubmitActions = new Set(['use_submit', 'set_build_conditions']);
let quoteStartedAt = null;

// GTM은 앞 이벤트의 값을 기억하므로, 매번 모든 매개변수를 비우고 이번 값만 넣는다
const ANALYTICS_PARAMS = ['use', 'format', 'detail', 'elapsed_ms', 'entry_point'];
function trackAnalytics(event, params = {}) {
  const empty = Object.fromEntries(ANALYTICS_PARAMS.map(key => [key, undefined]));
  (window.dataLayer ||= []).push({ event, ...empty, ...params });
}

function startQuote() {
  if (quoteStartedAt !== null) return;
  quoteStartedAt = performance.now();
  trackAnalytics('quote_start');
}

async function send(payload, userLabel) {
  if (busy) return; if (reveal) reveal.flush(); speechSynthesis.cancel();
  if (userLabel) bubble('user', userLabel);
  const action = payload.action;
  if (action?.name === 'restart') quoteStartedAt = null;
  if (['ask_build_conditions', 'pick_use'].includes(action?.name)) startQuote();
  if (quoteSubmitActions.has(action?.name)) {
    startQuote();
    trackAnalytics('quote_submit');
  }
  if (['pick_part', 'wizard_pick'].includes(action?.name) && action.context?.id !== 'none') {
    pendingPartId = action.context?.id || null;
    syncPartSelection();
  }
  busy = true; ctrl = new AbortController(); const g = gen;   // 새 채팅 이후엔 이전 요청의 결과를 버린다
  const wait = bubble('bot wait', ''); const dots = el('span', 'dots'); dots.innerHTML = '<span></span><span></span><span></span>';
  const cancel = el('button', 'link', '취소'); wait.append(dots, el('span', '', '찾아보는 중…'), cancel);
  cancel.onclick = () => ctrl.abort();
  const body = { ...payload, history: history.slice(-10), state };
  try {
    const r = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: ctrl.signal });
    if (!r.ok) throw new Error('서버 오류 ' + r.status);
    const d = await r.json(); wait.remove(); if (g !== gen) return; await render(d, payload, userLabel);
  } catch (e) {
    wait.remove(); if (g !== gen) return;
    const b = bubble('bot', e.name === 'AbortError' ? '요청을 취소했어요.' : '서버에 연결하지 못했어요. (' + e.message + ') ');
    if (e.name !== 'AbortError') { const rt = el('button', 'link', '다시 시도'); rt.onclick = () => { b.remove(); send(payload); }; b.append(rt); }
  } finally { if (g === gen) { busy = false; pendingPartId = null; syncPartSelection(); } }
}

/* ---- 내 컴퓨터: 이 브라우저(localStorage)에만 저장. 서버에는 저장하지 않는다 ---- */
const MYPC_KEY = 'myPc.v1';
function loadMyPc() { try { const v = JSON.parse(localStorage.getItem(MYPC_KEY) || 'null'); return v && typeof v === 'object' ? v : null; } catch (e) { return null; } }
function saveMyPc(v) { try { localStorage.setItem(MYPC_KEY, JSON.stringify(v)); } catch (e) { hint.textContent = '이 브라우저에는 저장할 수 없어요(저장 공간 차단).'; } }
function clearMyPc() { try { localStorage.removeItem(MYPC_KEY); } catch (e) { /* 무시 */ } }

/* ---- 내 설정(즐기는 게임, 쓰는 AI 서비스, 기본 예산·선호): 같은 방식으로 이 브라우저에만 저장 ---- */
const SETTINGS_KEY = 'mySettings.v1';
function loadSettings() { try { const v = JSON.parse(localStorage.getItem(SETTINGS_KEY) || 'null'); return v && typeof v === 'object' ? v : null; } catch (e) { return null; } }
function saveSettings(v) { try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(v)); } catch (e) { hint.textContent = '이 브라우저에는 저장할 수 없어요(저장 공간 차단).'; } }
function clearSettings() { try { localStorage.removeItem(SETTINGS_KEY); } catch (e) { /* 무시 */ } }

const buildSummary = $('buildSummary');
const BUILD_CAT_LABELS = { cpu:'CPU', mb:'메인보드', ram:'메모리', gpu:'그래픽카드', ssd:'저장장치', psu:'파워', case:'케이스' };
const buildPartCatalog = fetch('/static/pc_parts.json').then(r => r.ok ? r.json() : []).then(rows =>
  Object.fromEntries(rows.map(part => [part.id, part]))).catch(() => ({}));
function summaryFromBuildState(value, catalog) {
  const parts = Object.entries(value?.build || {}).flatMap(([category, id]) => {
    const part = catalog[id];
    return part ? [{ category: BUILD_CAT_LABELS[category] || category, name: part.name,
      spec: part.spec || '', price: part.price_krw || 0 }] : [];
  });
  return parts.length ? { parts, total: parts.reduce((sum, part) => sum + Number(part.price || 0), 0) } : null;
}
let currentBuildSummary = null;
let detailEntryPoint = 'pinned_button';
buildSummary.addEventListener('toggle', () => {
  if (buildSummary.open && !buildSummary.hidden) {
    trackAnalytics('parts_detail_open', { entry_point: detailEntryPoint });
  }
  detailEntryPoint = 'pinned_button';
});

function quoteOverview(data, use) {
  const card = el('section', 'quote-overview');
  card.append(el('h2', '', 'PC 견적 요약'), el('strong', 'quote-total', won(data.total)));
  const keyParts = data.parts.filter(part => /^(CPU|GPU|그래픽카드|그래픽 카드|메모리|RAM)$/i.test(part.category));
  for (const part of (keyParts.length ? keyParts : data.parts).slice(0, 3)) {
    const row = el('div', 'quote-part-row');
    row.append(el('span', 'quote-part-label', part.category), el('span', '', part.name));
    card.append(row);
  }
  const button = el('button', 'quote-details', '부품 ' + data.parts.length + '개 보기 ▾');
  button.type = 'button';
  button.addEventListener('click', () => {
    if (buildSummary.hidden) return;
    if (!buildSummary.open) detailEntryPoint = 'summary_card';
    buildSummary.open = true;
    buildSummary.querySelector('summary').focus({ preventScroll: true });
  });
  card.append(button);
  const copyButton = el('button', 'quote-details', '견적 복사');
  copyButton.type = 'button';
  const copyStatus = el('span', '', '');
  copyStatus.setAttribute('role', 'status');
  copyButton.addEventListener('click', async () => {
    copyButton.disabled = true;
    copyStatus.textContent = '';
    try {
      const lines = data.parts.map(part => `${part.category}: ${part.name} · ${won(part.price)}`);
      await navigator.clipboard.writeText(['PC 견적', ...lines, `총액: ${won(data.total)}`].join('\n'));
      trackAnalytics('copy_code', { use: use || 'unspecified', format: 'text' });
      copyStatus.textContent = '견적을 복사했어요.';
    } catch {
      copyStatus.textContent = '복사하지 못했어요. 브라우저의 클립보드 권한을 확인해 주세요.';
    } finally {
      copyButton.disabled = false;
    }
  });
  card.append(copyButton, copyStatus, QuoteExport.controls('조립 PC 견적서', data.parts.map(part => ({
    label: part.category + ' · ' + part.name, amount: part.price,
    seller: part.seller, sellerUrl: part.sellerUrl,
  })), data.total));
  return card;
}

function quoteChange(before, after) {
  const old = new Map(before.parts.map(part => [part.category, part]));
  const next = new Map(after.parts.map(part => [part.category, part]));
  const changed = [...new Set([...old.keys(), ...next.keys()])].filter(category => {
    const a = old.get(category), b = next.get(category);
    return a?.name !== b?.name || a?.spec !== b?.spec || a?.price !== b?.price;
  });
  const delta = after.total - before.total;
  if (!changed.length && !delta) return '';
  return (changed.length ? changed.join('·') + ' 변경 · ' : '') +
    '총액 ' + (delta ? (delta > 0 ? '+' : '−') + won(Math.abs(delta)) : '변동 없음');
}

function updateBuildSummary(data) {
  currentBuildSummary = data;
  buildSummary.hidden = !data;
  if (!data) { buildSummary.open = false; return; }
  $('buildPartCount').textContent = data.parts.length + '개';
  const rows = data.parts.map(part => {
    const row = el('div', 'build-summary-part');
    row.append(el('small', '', part.category), el('strong', '', part.name),
      el('span', '', part.spec), el('b', '', won(part.price)));
    return row;
  });
  $('buildParts').replaceChildren(...(rows.length ? rows : [el('p', '', '아직 선택한 부품이 없어요.')]));
  $('buildTotal').textContent = won(data.total);
}
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && buildSummary.open) {
    buildSummary.open = false;
    buildSummary.querySelector('summary').focus();
  }
});

async function render(d, payload, userLabel) {
  state = d.state;
  (d.track || []).forEach(({ event, ...params }) => trackAnalytics(event, params));
  const summary = d.build_summary || summaryFromBuildState(d.state, await buildPartCatalog);
  const previous = currentBuildSummary;
  updateBuildSummary(summary);
  const buildRequest = quoteSubmitActions.has(payload.action?.name);
  if (d.open_build_summary || buildRequest) buildSummary.open = false;
  if (d.save_my_pc) saveMyPc(d.save_my_pc);
  if (d.clear_my_pc) clearMyPc();
  if (d.save_settings) saveSettings(d.save_settings);
  if (d.clear_settings) clearSettings();
  const u = payload.message || (payload.action && (payload.action.userMessage || userLabel)) || '';
  if (u) history.push({ role: 'user', text: u });
  const turn = newTurn(), steps = [];
  if (summary?.parts.length) {
    const change = previous?.parts.length && !buildRequest ? quoteChange(previous, summary) : '';
    if (change) {
      const status = el('div', 'quote-change', change);
      status.setAttribute('role', 'status');
      steps.push(() => turn.append(status));
    }
    if (buildRequest || d.open_build_summary || !previous?.parts.length || change) {
      steps.push(() => {
        turn.append(quoteOverview(summary, d.state?.profile?.use));
        if (buildRequest && d.open_build_summary && quoteStartedAt !== null) {
          trackAnalytics('quote_result_view', { elapsed_ms: Math.round(performance.now() - quoteStartedAt) });
          quoteStartedAt = null;
        }
      });
    }
  }
  if (d.speech) {
    history.push({ role: 'model', text: d.speech });
    // 같은 문장이 화면(카드)에도 그대로 들어 있으면 말풍선은 한 번만 보여 준다(소리는 그대로 읽는다)
    const dup = JSON.stringify(d.messages || []).includes(JSON.stringify(d.speech).slice(1, -1));
    if (!dup) splitSpeech(d.speech).forEach(t => steps.push(() => bubble('bot', t, turn)));
    speak(d.speech);
  }
  if ((d.messages || []).length) steps.push(() => d.messages.forEach(handleMessage));
  playSteps(turn, steps);
}

/* 답변은 한꺼번에 쏟지 않고 짧게 끊어, 사이에 틈을 두고 보여 준다. 그동안에도 입력할 수 있고,
   새로 보내면 남은 부분은 바로 마저 보여 준다. */
const STEP_FIRST = 450, STEP_GAP = 1100;
let reveal = null;
function splitSpeech(t) {
  const s = String(t).split(/(?<=[.!?])\s+/).filter(Boolean);
  return s.length > 1 ? [s[0], s.slice(1).join(' ')] : s;
}
function showStart(turn) {      // 새 응답은 맨 아래가 아니라 '처음'부터 보이게 한다
  requestAnimationFrame(() => log.scrollTo({ top: Math.max(0, log.scrollTop + turn.getBoundingClientRect().top - log.getBoundingClientRect().top - 8), behavior: 'smooth' }));
}
function playSteps(turn, steps) {
  const typing = el('div', 'typing'); typing.setAttribute('aria-hidden', 'true'); typing.innerHTML = '<span class="dots"><span></span><span></span><span></span></span>';
  const job = { timer: 0, i: 0 };
  const one = () => { typing.remove(); steps[job.i++](); showStart(turn); };
  const next = delay => {
    if (job.i >= steps.length) { reveal = null; return; }
    turn.append(typing);
    job.timer = setTimeout(() => { one(); next(STEP_GAP); }, delay);
  };
  job.flush = () => { clearTimeout(job.timer); while (job.i < steps.length) one(); reveal = null; };
  job.cancel = () => { clearTimeout(job.timer); typing.remove(); reveal = null; };
  reveal = job; showStart(turn); next(STEP_FIRST);
}

function sendText(t) { t = (t || txt.value).trim(); if (!t) return; if (busy) { txt.value = t; return; } txt.value = ''; send({ message: t }, t); }   // 답을 기다리는 중이면 쓴 글을 지우지 않는다
$('go').onclick = () => sendText();
txt.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) sendText(); });

/* ================= 음성 (VUI) ================= */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition; let rec = null;
if (!SR) { mic.disabled = true; hint.textContent = '이 브라우저는 음성 인식을 지원하지 않아요. Chrome/Edge에서 열면 말로 할 수 있어요. 글로 입력해도 돼요.'; }
else {
  rec = new SR(); rec.lang = 'ko-KR'; rec.interimResults = true;
  rec.onresult = e => { let t = ''; for (const r of e.results) t += r[0].transcript; txt.value = t; if (e.results[e.results.length - 1].isFinal) { hint.textContent = ''; trackAnalytics('voice_result'); sendText(t); } };
  rec.onend = () => mic.classList.remove('rec');
  rec.onerror = e => { mic.classList.remove('rec'); if (e.error !== 'aborted') trackAnalytics('voice_error', { detail: e.error }); hint.textContent = e.error === 'not-allowed' ? '마이크 권한이 필요해요. 주소창의 마이크 허용을 눌러 주세요. (https 또는 localhost에서만 동작)' : '음성 인식에 실패했어요(' + e.error + '). 글로 입력해 주세요.'; };
}
mic.onclick = () => {
  speechSynthesis.cancel(); if (mic.classList.contains('rec')) { rec.stop(); return; }
  txt.value = ''; mic.classList.add('rec'); hint.textContent = ''; trackAnalytics('voice_start'); try { rec.start(); } catch (e) { mic.classList.remove('rec'); }
};
let ttsOn = true;
try { ttsOn = localStorage.getItem('tts.v1') !== 'off'; } catch (e) { /* 저장 못 해도 기본값(켜짐) */ }
function paintTts() { const b = $('ttsBtn'); b.setAttribute('aria-pressed', String(ttsOn)); b.textContent = ttsOn ? '음성 답변 켜짐' : '음성 답변 꺼짐'; }
$('ttsBtn').onclick = () => { ttsOn = !ttsOn; trackAnalytics('voice_reply_toggle', { detail: ttsOn ? 'on' : 'off' }); if (!ttsOn) speechSynthesis.cancel(); try { localStorage.setItem('tts.v1', ttsOn ? 'on' : 'off'); } catch (e) { /* 무시 */ } paintTts(); };
paintTts();
function speak(t) { if (!t || !ttsOn || !window.speechSynthesis) return; speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); u.lang = 'ko-KR'; speechSynthesis.speak(u); }

/* ================= 화면 비율 고정 (402x854) ================= */
function fitFrame() {
  const s = innerWidth >= 450 ? Math.min(1, (innerHeight - 32) / 854, (innerWidth - 32) / 402) : 1;
  document.documentElement.style.setProperty('--s', Math.max(0.3, s).toFixed(4));
}
addEventListener('resize', fitFrame); fitFrame();

/* ================= 시작 (Empty 상태 = 시작 화면) / 새 채팅 ================= */
function start() {
  return fetch('/api/welcome').then(r => r.json()).then(d => {
    state = d.state; state.profile.my_pc = loadMyPc(); state.profile.settings = loadSettings();   // 저장해 둔 내 컴퓨터·내 설정을 새 대화에도 이어서 쓴다
    const turn = newTurn(); bubble('bot', d.speech, turn); (d.messages || []).forEach(handleMessage);
  })
    .catch(() => bubble('bot', '서버에 연결하지 못했어요. 서버가 켜져 있는지 확인해 주세요.'));
}
function newChat() {
  if (reveal) reveal.cancel();
  gen++; if (ctrl) ctrl.abort();                   // 진행 중인 요청 취소
  speechSynthesis.cancel();                        // 읽는 중이던 음성 중지
  if (rec && mic.classList.contains('rec')) { try { rec.abort(); } catch (e) {} }
  Object.keys(surfaces).forEach(k => delete surfaces[k]);
  log.replaceChildren(); history.length = 0; state = null; busy = false; pendingPartId = null; turnBox = null; setTab('home');
  txt.value = ''; hint.textContent = ''; updateBuildSummary(null);
  quoteStartedAt = null;
  start().then(() => log.scrollTo({ top: 0 })); txt.focus();
}
$('newChat').onclick = () => { trackAnalytics('new_chat'); newChat(); };

/* ---- 하단 탭바 ---- */
const TABS = {
  home: { name: 'restart', label: '처음으로' },
  laptop: { name: 'set_mode', ctx: { mode: 'laptop' }, label: '노트북 추천' },
  pc: { name: 'set_mode', ctx: { mode: 'build' }, label: '내 용도에 맞는 PC' },
  guide: { name: 'guide_menu', label: '부품 쉽게 알아보기' },
  mypc: { name: 'show_my_pc', label: '내 컴퓨터' },
};
function setTab(k) { document.querySelectorAll('.tab').forEach(x => x.setAttribute('aria-current', String(x.dataset.tab === k))); }
document.querySelectorAll('.tab').forEach(b => b.onclick = () => {
  if (busy) return; const k = b.dataset.tab, t = TABS[k]; setTab(k);
  send({ action: { name: t.name, surfaceId: 'tabbar', sourceComponentId: 'tab-' + k, timestamp: new Date().toISOString(), context: t.ctx || {} } }, t.label);
});
start();
