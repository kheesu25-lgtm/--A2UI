import { quoteOverview } from './ui.js';

export default {
  title: '스펙터미널/PC 견적 요약',
  render: (args) => quoteOverview(args),
};

const parts = [
  { category: 'CPU', name: 'AMD 라이젠5 7600', price: 245000 },
  { category: '메인보드', name: 'B650M', price: 150000 },
  { category: '메모리', name: 'DDR5 16GB (8x2)', price: 70000 },
  { category: '그래픽카드', name: 'RTX 4060 8GB', price: 400000 },
  { category: '저장장치', name: 'NVMe 500GB', price: 70000 },
  { category: '파워', name: '650W 80+ Bronze', price: 80000 },
  { category: '케이스', name: '미들타워', price: 60000 },
];

export const 그래픽카드_있음 = { args: { parts, total: parts.reduce((s, p) => s + p.price, 0) } };

export const 그래픽카드_없음 = {
  args: { parts: parts.filter((p) => p.category !== '그래픽카드'), total: parts.filter((p) => p.category !== '그래픽카드').reduce((s, p) => s + p.price, 0) },
};
