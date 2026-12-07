import { priceCompare } from './ui2.js';

export default { title: '09 가격 비교' };

export const 조회 = {
  name: '가격 비교 · 조회 결과',
  render: () => priceCompare({
    found: 2, count: 3, total: 315000,
    rows: [
      { label: 'CPU', name: '라이젠5 7600', best: 245000, trend: { diff: -8000 }, offers: [{ mall: '쿠팡', price: 245000 }, { mall: '11번가', price: 251000 }] },
      { label: '메모리', name: 'DDR5 16GB', best: 70000, trend: { diff: 3000 }, offers: [{ mall: '다나와', price: 70000 }] },
      { label: '케이스', name: '미들타워', status: 'nomatch' },
    ],
  }),
};
export const 예시 = { name: '가격 비교 · 예시 화면', render: () => priceCompare({ example: true, found: 1, count: 1, total: 245000, rows: [{ label: 'CPU', name: '라이젠5 7600', best: 245000, offers: [{ mall: '예시몰', price: 245000 }] }] }) };
