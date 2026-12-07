import { tabs, slider, text, divider, column, row, list, card } from './ui3.js';
import { button, quoteOverview } from './ui.js';

export default { title: '13 그 밖의 레이아웃' };

export const 탭 = {
  name: '탭',
  render: () => tabs({ tabs: [
    { title: '요약', content: () => text('총액 865,000원 · 부품 7개') },
    { title: '부품', content: () => text('CPU · 메인보드 · 메모리 · 그래픽카드 …') },
    { title: '가격', content: () => text('가격은 조회 시점 기준이에요.', 'caption') }] }),
};
export const 슬라이더 = { name: '슬라이더', render: () => slider({ label: '화면 크기(인치)', min: 13, max: 17, steps: 4, value: 15 }) };
export const 레이아웃 = {
  name: '레이아웃 · Column / Row / Card / Divider / Text',
  render: () => column(
    text('본문 글자예요.'), text('작은 설명 글자예요.', 'caption'), divider(),
    row(button({ label: '첫째' }), button({ label: '둘째', variant: 'primary' }), button({ label: '셋째', disabled: true })),
    card(column(text('카드 안의 내용'), text('카드 안의 작은 글자', 'caption'))),
    list('vertical', card(text('세로 목록 1')), card(text('세로 목록 2')))),
};
export const 가로목록 = { name: '가로로 밀리는 목록', render: () => list('horizontal', ...[1, 2, 3, 4].map((n) => { const c = card(text('카드 ' + n)); c.style.minWidth = '160px'; return c; })) };
