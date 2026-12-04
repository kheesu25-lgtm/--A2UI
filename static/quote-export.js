const QuoteExport = (() => {
  const note = '견적 작성 시점의 참고 가격입니다. 실제 판매가와 다를 수 있습니다.';
  const money = amount => amount.toLocaleString('ko-KR') + '원';
  const date = timestamp => new Date(timestamp).toLocaleString('ko-KR', { dateStyle: 'medium', timeStyle: 'short' });
  const partNames = { cpu: 'CPU', mb: '메인보드', ram: '메모리', ssd: '저장장치', psu: '파워', case: '케이스', gpu: '그래픽카드' };
  const partLabel = label => label.replace(/^(cpu|mb|ram|ssd|psu|case|gpu)(?=\s*·)/i, key => partNames[key.toLowerCase()]);
  function element(tag, value, className) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (value != null) node.textContent = value;
    return node;
  }

  function sellerFor(item) {
    if (typeof item.sellerUrl === 'string' && item.sellerUrl.length <= 1200) {
      try {
        const url = new URL(item.sellerUrl);
        if (url.protocol === 'https:' && !url.username && !url.password) {
          const seller = typeof item.seller === 'string' ? item.seller.trim().slice(0, 80) : '';
          return { url, label: seller || '판매처 열기', direct: true };
        }
      } catch {
        // 주소를 읽을 수 없으면 상품명으로 검색한다.
      }
    }
    const url = new URL('https://search.danawa.com/');
    url.searchParams.set('query', item.label.replace(/^[^·]+·\s*/, ''));
    return { url, label: '다나와에서 판매처 찾기' };
  }

  function sellerLink(item, compact = false) {
    const seller = sellerFor(item);
    const label = compact ? (seller.direct ? '판매처' : '다나와') : seller.label;
    const link = element('a', label + ' ↗', 'quote-seller-link');
    link.setAttribute('aria-label', seller.label + ' · ' + partLabel(item.label));
    if (compact) link.title = seller.label;
    link.href = seller.url.href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    return link;
  }

  function validate(data) {
    const amount = value => Number.isSafeInteger(value) && value >= 0;
    if (!data || !['노트북 견적서', '조립 PC 견적서'].includes(data.title)
        || !Array.isArray(data.items) || data.items.length < 1 || data.items.length > 30
        || !data.items.every(item => item && typeof item.label === 'string' && item.label.trim()
          && item.label.length <= 300 && amount(item.amount))
        || !amount(data.total) || data.items.reduce((sum, item) => sum + item.amount, 0) !== data.total
        || !Number.isFinite(new Date(data.created).getTime()) || !Number.isSafeInteger(data.created)) {
      throw new Error('Invalid quote');
    }
    return data;
  }

  function shareURL(data) {
    const url = new URL('/static/shared-quote.html', location.origin);
    const bytes = new TextEncoder().encode(JSON.stringify(data));
    url.hash = 'v1.' + btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    return url;
  }

  function readQuote(hash) {
    if (hash.length > 100000 || !/^#v1\.[A-Za-z0-9_-]+$/.test(hash)) throw new Error('Invalid link');
    const bytes = Uint8Array.from(atob(hash.slice(4).replace(/-/g, '+').replace(/_/g, '/')), char => char.charCodeAt(0));
    return validate(JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)));
  }

  function wrap(ctx, value, width) {
    const lines = [];
    let line = '';
    for (const char of value.replace(/\s+/g, ' ')) {
      if (line && ctx.measureText(line + char).width > width) {
        lines.push(line.trimEnd());
        line = '';
      }
      line += char;
    }
    lines.push(line.trim());
    return lines;
  }

  async function downloadImage(data) {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    const font = 'system-ui, "Malgun Gothic", sans-serif';
    ctx.font = '24px ' + font;
    const rows = data.items.map(item => wrap(ctx, partLabel(item.label), 485));
    const height = 280 + rows.reduce((sum, lines) => sum + lines.length * 34 + 28, 0);
    canvas.width = 1600;
    canvas.height = height * 2;
    ctx.scale(2, 2);
    ctx.fillStyle = '#101a16';
    ctx.fillRect(0, 0, 800, height);
    const draw = (value, x, y, size, color, align = 'left', weight = 400) => {
      ctx.fillStyle = color;
      ctx.font = weight + ' ' + size + 'px ' + font;
      ctx.textAlign = align;
      ctx.fillText(value, x, y);
    };
    draw('SPEC TERMINAL', 40, 42, 18, '#aaf576', 'left', 700);
    draw(data.title, 40, 92, 36, '#edf6ee', 'left', 700);
    draw(date(data.created), 40, 126, 19, '#b0c5b6');
    let y = 160;
    rows.forEach((lines, index) => {
      ctx.fillStyle = '#314b3b';
      ctx.fillRect(40, y, 720, 1);
      lines.forEach((line, lineIndex) => draw(line, 40, y + 35 + lineIndex * 34, 24, '#edf6ee'));
      draw(money(data.items[index].amount), 760, y + 35, 22, '#edf6ee', 'right');
      y += lines.length * 34 + 28;
    });
    ctx.fillStyle = '#23382a';
    ctx.fillRect(32, y, 736, 52);
    draw('합계', 48, y + 34, 23, '#edf6ee', 'left', 700);
    draw(money(data.total), 752, y + 34, 27, '#aaf576', 'right', 700);
    draw(note, 40, y + 86, 17, '#b0c5b6');
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
    if (!blob) throw new Error('Image export failed');
    const url = URL.createObjectURL(blob);
    const anchor = element('a');
    anchor.href = url;
    anchor.download = data.title + '.png';
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }

  function controls(title, items, total, shared = false, created = Date.now()) {
    const group = element('div', null, 'quote-export');
    const status = element('p', '', 'quote-export-status');
    status.setAttribute('role', 'status');
    const data = validate({ title, items: items.map(item => {
      const seller = sellerFor(item);
      const row = { label: item.label, amount: item.amount };
      if (seller.direct) {
        row.seller = seller.label;
        row.sellerUrl = seller.url.href;
      }
      return row;
    }), total, created });
    const url = shareURL(data);
    const button = (label, action) => {
      const node = element('button', label);
      node.type = 'button';
      node.addEventListener('click', action);
      return node;
    };
    const copy = button('공유 링크 복사', async () => {
      const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
      const localNote = local ? ' 이 주소는 다른 기기에서 열 수 없어요.' : '';
      try {
        await navigator.clipboard.writeText(url.href);
        status.textContent = '견적 링크를 복사했어요.' + localNote;
      } catch {
        status.replaceChildren(element('span', '아래 링크를 복사해 주세요.' + localNote));
        const input = element('input');
        input.type = 'url';
        input.value = url.href;
        input.readOnly = true;
        input.setAttribute('aria-label', '견적 공유 링크');
        status.append(input);
        input.select();
        input.focus();
      }
    });
    const pdf = shared ? button('인쇄 / PDF 저장', () => window.print()) : element('a', 'PDF / 인쇄');
    if (!shared) {
      pdf.href = url.href;
      pdf.target = '_blank';
      pdf.rel = 'noopener';
    }
    const png = button('PNG 저장', async () => {
      png.disabled = true;
      try {
        await downloadImage(data);
        status.textContent = '견적 이미지를 만들었어요.';
      } catch {
        status.textContent = '이미지를 저장하지 못했어요. 다시 시도해 주세요.';
      } finally {
        png.disabled = false;
      }
    });
    group.append(element('div', '견적서 내보내기', 'quote-export-label'), copy, pdf, png, status);
    return group;
  }

  const sharedPage = document.getElementById('shared-quote');
  if (sharedPage) {
    try {
      const data = readQuote(location.hash);
      document.title = data.title;
      const heading = element('div', null, 'shared-quote-heading');
      heading.append(element('p', 'SPEC TERMINAL', 'shared-quote-brand'), element('h1', data.title),
        element('p', date(data.created), 'shared-quote-date'));
      sharedPage.append(heading);
      const table = element('table');
      const header = table.createTHead().insertRow();
      for (const label of ['항목', '판매처', '가격']) {
        const th = element('th', label);
        th.scope = 'col';
        if (label === '판매처') th.className = 'quote-seller-column';
        header.append(th);
      }
      const body = table.createTBody();
      for (const item of data.items) {
        const seller = element('td', null, 'quote-seller-column');
        seller.append(sellerLink(item));
        body.insertRow().append(element('td', partLabel(item.label)), seller, element('td', money(item.amount)));
      }
      const total = element('div', null, 'shared-quote-total');
      total.append(element('span', '합계'), element('strong', money(data.total)));
      sharedPage.append(table, total, element('p', note, 'shared-quote-note'),
        controls(data.title, data.items, data.total, true, data.created));
    } catch {
      sharedPage.append(element('h1', '견적을 열 수 없어요'), element('p', '공유받은 링크 전체를 다시 열어 주세요.'));
    }
  }
  return { controls, sellerLink };
})();
