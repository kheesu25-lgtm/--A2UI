import { chosenParts } from './ui.js';

export default { title: '스펙터미널/지금까지 고른 부품', render: (args) => chosenParts(args) };

export const 예산_남음 = {
  args: {
    rows: [
      { category: 'CPU', name: 'AMD 라이젠5 7600', price: 245000 },
      { category: '메인보드', name: 'B650M', price: 150000 },
      { category: '메모리', name: 'DDR5 16GB (8x2)', price: 70000 },
    ],
    subtotal: 465000,
    remaining: 1035000,
  },
};

export const 그래픽카드_없이 = {
  args: {
    rows: [
      { category: 'CPU', name: 'AMD 라이젠5 7600', price: 245000 },
      { category: '그래픽카드', name: '그래픽카드 없이 (내장그래픽)', price: 0 },
    ],
    subtotal: 245000,
    remaining: 1255000,
  },
};
