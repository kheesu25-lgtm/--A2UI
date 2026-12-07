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
