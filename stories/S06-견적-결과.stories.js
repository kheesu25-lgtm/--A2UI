import { quoteOverview } from './ui.js';
import { priceSummary, runGuide, perfPanel } from './ui2.js';
import { priceSummaryWithExport } from './ui3.js';

export default { title: '06 견적 결과' };

const parts = [
  { category: 'CPU', name: 'AMD 라이젠5 7600', price: 245000 }, { category: '메인보드', name: 'B650M', price: 150000 },
  { category: '메모리', name: 'DDR5 16GB (8x2)', price: 70000 }, { category: '그래픽카드', name: 'RTX 4060 8GB', price: 400000 },
  { category: '저장장치', name: 'NVMe 500GB', price: 70000 }, { category: '파워', name: '650W 80+ Bronze', price: 80000 },
  { category: '케이스', name: '미들타워', price: 60000 },
];
const sum = (l) => l.reduce((s, p) => s + p.price, 0);
const noGpu = parts.filter((p) => p.category !== '그래픽카드');

export const 요약_있음 = { name: 'PC 견적 요약 · 그래픽카드 있음', render: () => quoteOverview({ parts, total: sum(parts) }) };
export const 요약_없음 = { name: 'PC 견적 요약 · 그래픽카드 없음', render: () => quoteOverview({ parts: noGpu, total: sum(noGpu) }) };

const items = [
  { label: 'CPU · 라이젠5 7600', amount: 245000 }, { label: '메인보드 · B650M', amount: 150000 },
  { label: '메모리 · DDR5 16GB', amount: 70000 }, { label: '그래픽카드 · RTX 4060', amount: 400000 },
];
export const 합계 = { name: '가격 합계', render: () => priceSummary({ title: '항목', items, total: 865000 }) };
export const 합계_내보내기 = {
  name: '가격 합계 · 견적서 내보내기 포함',
  render: () => priceSummaryWithExport({
    title: '항목', exportTitle: '조립 PC 견적서', total: 715000,
    items: [
      { label: 'CPU · 라이젠5 7600', amount: 245000, seller: '쿠팡', sellerUrl: 'https://www.coupang.com/' },
      { label: '그래픽카드 · RTX 4060', amount: 400000 }, { label: '케이스 · 미들타워', amount: 70000 },
    ],
  }),
};

export const 실행가이드 = {
  name: '실행 가이드',
  render: () => runGuide({
    title: '내 게임·AI, 이 PC로는?', summary: '2개 중 1개를 쾌적하게 즐길 수 있어요',
    rows: [
      { name: '리그 오브 레전드', status: 'rec', label: '쾌적해요', detail: '최고 옵션도 144fps 이상 나와요.' },
      { name: '로스트아크', status: 'min', label: '보통이에요', detail: '중간 옵션에서 60fps 안팎이에요.', note: '옵션을 낮추면 더 부드러워요.' },
    ],
  }),
};
export const 실행가이드_비교 = {
  name: '실행 가이드 · 내 PC와 비교',
  render: () => runGuide({
    title: '내 PC와 비교', rows: [
      { name: '배틀그라운드', status: 'rec', label: '쾌적해요', detail: '추천 PC에서는 144fps가 나와요.', mine: { status: 'low', label: '부족해요', detail: '내 PC에서는 40fps대예요.' } },
    ],
  }),
};

export const 성능 = {
  name: '예상 성능 패널',
  render: () => perfPanel({
    title: '예상 성능', note: '예시 데이터', avg: 118,
    fps: [92, 101, 110, 98, 120, 130, 115, 108, 126, 140, 122, 117, 105, 112, 128, 135, 124, 119, 133, 138],
    gauges: [{ label: 'CPU', pct: 55 }, { label: 'GPU', pct: 88 }, { label: 'RAM', pct: 40 }],
  }),
};
