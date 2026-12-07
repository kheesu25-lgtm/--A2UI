// static/app.js 의 화면 조각을 같은 마크업으로 옮긴 것. 스타일은 실제 static/crt.css 를 그대로 쓴다.
// app.js 는 페이지 전체 코드라 그대로 가져올 수 없어서 복사본이다. app.js 의 해당 함수를 바꾸면 여기도 맞춰야 한다.
const ICONS = {
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  alert: '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.5v.01"/>',
  x: '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
};

export const won = (n) => Number(n || 0).toLocaleString('ko-KR') + '원';

export function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function icon(name) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('class', 'ico');
  s.setAttribute('aria-hidden', 'true');
  s.innerHTML = ICONS[name] || '';
  return s;
}

function withIcon(cls, name, text) {
  const e = el('span', cls);
  e.append(icon(name), document.createTextNode(text));
  return e;
}

export function compatBadge({ status, text }) {
  const s = ['ok', 'warn', 'error'].includes(status) ? status : 'warn';
  return withIcon('badge ' + s, { ok: 'check', warn: 'alert', error: 'x' }[s], text);
}

// app.js CATALOG.PartCard
export function partCard(c) {
  const d = el('div', 'a-card item' + (c.tag ? ' featured' : '') + (c.disabled ? ' off' : ''));
  d.append(el('div', 'cat', c.category));
  const t = el('div', 'top');
  t.append(el('span', 'nm', c.name), el('span', 'price', c.price || c.free ? won(c.price || 0) : ''));
  d.append(t);
  if (c.spec) d.append(el('div', 'a-text caption', c.spec));
  const bd = el('div', 'specs');
  if (c.tag) bd.append(withIcon('badge ok', 'check', c.tag));
  if (['warn', 'error'].includes(c.status) && !(c.disabled && c.notes?.length)) {
    bd.append(compatBadge({ status: c.status, text: c.status === 'error' ? '호환 불가' : '확인 필요' }));
  }
  for (const note of c.notes || []) {
    bd.append(
      note.tone === 'ok'
        ? el('span', 'a-text caption', String(note.text))
        : withIcon('badge ' + (note.tone === 'error' ? 'error' : 'warn'), note.tone === 'error' ? 'x' : 'alert', String(note.text)),
    );
  }
  if (bd.childElementCount) d.append(bd);
  const b = el('button', 'btn ' + (c.tag ? 'primary' : '') + ' act', c.actionLabel || '선택');
  b.type = 'button';
  if (c.disabled) {
    b.disabled = true;
    b.setAttribute('aria-disabled', 'true');
  }
  d.append(b);
  return d;
}

// app.js quoteOverview (견적서 내보내기 버튼 묶음은 제외)
export function quoteOverview(data) {
  const card = el('section', 'quote-overview');
  card.append(el('h2', '', 'PC 견적 요약'), el('strong', 'quote-total', won(data.total)));
  const keyParts = data.parts.filter((p) => /^(CPU|GPU|그래픽카드|그래픽 카드|메모리|RAM)$/i.test(p.category));
  for (const part of (keyParts.length ? keyParts : data.parts).slice(0, 3)) {
    const row = el('div', 'quote-part-row');
    row.append(el('span', 'quote-part-label', part.category), el('span', '', part.name));
    card.append(row);
  }
  for (const label of ['부품 ' + data.parts.length + '개 보기 ▾', '견적 복사']) {
    const b = el('button', 'quote-details', label);
    b.type = 'button';
    card.append(b);
  }
  return card;
}

// ---- 아래는 app.js 의 나머지 화면 조각 ----

export function heading({ text, sub, variant }) {
  const d = el('div', 'a-heading' + (variant === 'section' ? ' section' : '') + (variant === 'question' ? ' q' : ''));
  d.append(el(variant === 'section' ? 'h4' : 'h3', '', text));
  if (sub) d.append(el('p', '', sub));
  return d;
}

export function infoAlert({ title, message, tone }) {
  const d = el('div', 'alert ' + (['warning', 'error'].includes(tone) ? tone : 'info'));
  if (title) d.append(el('b', '', title));
  d.append(el('span', '', message));
  return d;
}

// app/screens.py change_result 가 만드는 '바꾼 결과' 묶음
export function changeResult({ swaps, notes }) {
  const col = el('div', 'a-col');
  col.append(heading({ variant: 'section', text: '바꾼 결과' }));
  for (const s of swaps) col.append(el('p', 'a-text body', s));
  for (const n of notes) col.append(n.tone === 'warn' ? infoAlert({ message: n.text, tone: 'warning' }) : el('p', 'a-text caption', n.text));
  return col;
}

// 대화 말풍선. 사용자 말풍선 스타일은 #log 안에서만 적용된다.
export function chat({ user, bot, wait }) {
  const log = el('div');
  log.id = 'log';
  log.style.cssText = 'height:auto;overflow:visible;padding:0;display:flex;flex-direction:column';
  if (user) log.append(el('div', 'bubble user', user));
  if (bot) {
    const turn = el('div', 'turn');
    turn.append(el('div', 'bubble bot', bot));
    log.append(turn);
  }
  if (wait) log.append(el('div', 'bubble bot wait', wait));
  return log;
}

export function stepper({ steps }) {
  const w = el('div', 'stepper');
  w.setAttribute('aria-label', '진행 ' + (steps.findIndex((s) => s.state === 'cur') + 1) + '/' + steps.length);
  steps.forEach((s, i) => {
    const p = el('span', 'step ' + (['done', 'cur', 'todo'].includes(s.state) ? s.state : 'todo'));
    if (s.state === 'done') p.append(icon('check'));
    p.append(document.createTextNode((s.state === 'done' ? '' : i + 1 + '  ') + s.label));
    if (s.state === 'cur') p.setAttribute('aria-current', 'step');
    w.append(p);
  });
  return w;
}

export function chosenParts({ rows, subtotal, remaining }) {
  const d = el('div', 'a-card chosen');
  d.append(el('div', 'a-text caption', '지금까지 고른 부품'));
  for (const r of rows) {
    const row = el('div', 'ch-row');
    row.append(el('span', 'ch-cat', r.category), el('span', 'ch-name', r.name), el('span', 'ch-price', r.price ? won(r.price) : '0원'));
    const b = el('button', 'btn', '바꾸기');
    b.type = 'button';
    row.append(b);
    d.append(row);
  }
  const f = el('div', 'ch-total');
  f.append(
    el('span', 'a-text caption', '소계' + (typeof remaining === 'number' ? ' · 남은 예산 약 ' + won(Math.max(0, remaining)) : '')),
    el('b', 'price', won(subtotal)),
  );
  d.append(f);
  return d;
}

export function menuChip({ label, tone }) {
  const b = el('button', 'menu-chip ' + (['laptop', 'pc', 'guide', 'mypc'].includes(tone) ? tone : 'laptop'), label);
  b.type = 'button';
  return b;
}

// ================= 입력·선택 화면 (눌러 보면 켜지고 꺼져요. 값은 저장하지 않아요) =================

// 용도 고르기 (app.js UsePicker)
export function usePicker({ options, selected = [], multi = true }) {
  const g = el('div', 'use-grid');
  let cur = selected.slice();
  options.forEach((o) => {
    const b = el('button', 'use-btn', o.label);
    b.type = 'button';
    b.setAttribute('aria-pressed', cur.includes(o.value));
    b.onclick = () => {
      cur = multi ? (cur.includes(o.value) ? cur.filter((x) => x !== o.value) : [...cur, o.value]) : [o.value];
      [...g.children].forEach((x, k) => x.setAttribute('aria-pressed', cur.includes(options[k].value)));
    };
    g.append(b);
  });
  return g;
}

// 칩으로 고르는 목록: 상세 용도의 해상도·FPS·게임 이름 등 (app.js ChoicePicker)
export function choicePicker({ label, options, selected = [], multi = true }) {
  const w = el('div', 'a-card picker');
  if (label) w.append(el('div', 'lab', label));
  const box = el('div', 'chips');
  let cur = selected.slice();
  options.forEach((o) => {
    const b = el('button', 'chip-btn', o.label);
    b.type = 'button';
    b.setAttribute('aria-pressed', cur.includes(o.value));
    b.onclick = () => {
      cur = multi ? (cur.includes(o.value) ? cur.filter((x) => x !== o.value) : [...cur, o.value]) : [o.value];
      [...box.children].forEach((x, k) => x.setAttribute('aria-pressed', cur.includes(options[k].value)));
    };
    box.append(b);
  });
  w.append(box);
  return w;
}

// 접었다 펴는 묶음: '게임 세부 설정' 같은 상세 용도 영역 (app.js Section)
export function section({ title, children, collapsed = false }) {
  const d = document.createElement('details');
  d.className = 'sec';
  if (!collapsed) d.open = true;
  d.append(el('summary', '', title));
  const b = el('div', 'a-col');
  b.append(...children);
  d.append(b);
  return d;
}

export function textInput({ label, placeholder = '', value = '' }) {
  const w = el('div', 'a-card textin');
  const id = 'ti' + Math.random().toString(36).slice(2, 8);
  const lab = el('label', 'ti-label', label);
  lab.htmlFor = id;
  const i = document.createElement('input');
  Object.assign(i, { type: 'text', id, maxLength: 60, autocomplete: 'off', placeholder, value });
  w.append(lab, i);
  return w;
}

// 이름을 하나씩 적어 태그로 추가 (app.js TagInput)
export function tagInput({ label, placeholder = '', tags = [] }) {
  const w = el('div', 'a-card taginput');
  tags = tags.slice();
  const id = 'tg' + Math.random().toString(36).slice(2, 8);
  const lab = el('label', 'ti-label', label);
  lab.htmlFor = id;
  const row = el('div', 'a-row');
  const i = document.createElement('input');
  Object.assign(i, { type: 'text', id, maxLength: 40, autocomplete: 'off', placeholder });
  const add = el('button', 'btn', '추가');
  add.type = 'button';
  const chips = el('div', 'chips');
  const paint = () =>
    chips.replaceChildren(
      ...tags.map((t, k) => {
        const b = el('button', 'chip-btn', t + '  ×');
        b.type = 'button';
        b.setAttribute('aria-pressed', 'true');
        b.onclick = () => { tags.splice(k, 1); paint(); };
        return b;
      }),
    );
  const push = () => {
    const v = i.value.trim().slice(0, 40);
    if (v && !tags.includes(v) && tags.length < 3) tags.push(v);
    i.value = '';
    paint();
  };
  add.onclick = push;
  i.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); push(); } });
  row.append(i, add);
  w.append(lab, row, chips, el('div', 'a-text caption', '최대 3개까지 한 번에 찾아와요.'));
  paint();
  return w;
}

// 예산: 슬라이더 + 직접 입력 (app.js BudgetInput)
export function budgetInput({ label, min = 50, max = 600, step = 10, unit = '만원', value = 150 }) {
  const w = el('div', 'a-card budget');
  const clamp = (v) => Math.max(min, Math.min(max, Math.round(v)));
  const cur = clamp(Number(value) || min);
  const top = el('div', 'bd-top');
  top.append(el('span', 'bd-label', label));
  const box = el('label', 'bd-box');
  const num = document.createElement('input');
  Object.assign(num, { type: 'number', inputMode: 'numeric', min, max, step: 1, value: cur });
  box.append(num, el('span', 'bd-unit', unit));
  top.append(box);
  const rg = document.createElement('input');
  Object.assign(rg, { type: 'range', min, max, step, value: cur });
  const seg = el('div', 'bd-seg');
  const cells = Array.from({ length: 20 }, () => el('i'));
  const cursor = el('div', 'bd-cursor');
  seg.append(...cells, cursor, rg);
  const paintSeg = (v) => {
    const p = max > min ? (v - min) / (max - min) : 0;
    cells.forEach((cl, i) => cl.classList.toggle('on', i < Math.round(p * 20)));
    cursor.style.left = p * 100 + '%';
  };
  paintSeg(cur);
  const ends = el('div', 'bd-ends');
  ends.append(el('span', '', min + unit), el('span', '', max + unit));
  const hint = el('div', 'bd-hint', '숫자를 직접 입력해도 돼요 (' + min + '~' + max + unit + ')');
  rg.oninput = () => { num.value = rg.value; hint.classList.remove('warn'); paintSeg(Number(rg.value)); };
  num.oninput = () => {
    const raw = Number(num.value);
    if (num.value === '' || Number.isNaN(raw)) return;
    const v = clamp(raw);
    rg.value = v;
    paintSeg(v);
    hint.classList.toggle('warn', raw < min || raw > max);
    hint.textContent = raw < min || raw > max ? min + '~' + max + unit + ' 사이로 맞춰 드렸어요' : '숫자를 직접 입력해도 돼요 (' + min + '~' + max + unit + ')';
  };
  num.onchange = () => { const v = clamp(Number(num.value) || min); num.value = v; rg.value = v; paintSeg(v); };
  w.append(top, seg, ends, hint);
  return w;
}

export function button({ label, variant = 'default', disabled = false }) {
  const b = el('button', 'btn ' + variant, label);
  b.type = 'button';
  b.disabled = disabled;
  return b;
}
