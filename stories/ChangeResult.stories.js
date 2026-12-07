import { changeResult } from './ui.js';

export default { title: '스펙터미널/바꾼 결과', render: (args) => changeResult(args) };

export const 그래픽카드를_없앴을때 = {
  args: {
    swaps: ['그래픽카드: RTX 4060 8GB → 없음'],
    notes: [
      { tone: 'ok', text: '총액 645,000원 (-400,000원) · 예산 855,000원 남음' },
      { tone: 'warn', text: '▼ 그래픽 성능 단계 3 → 0 (추정, 최고 5)' },
      { tone: 'warn', text: '고른 게임·AI 1개: 쾌적해요 → 부족해요' },
    ],
  },
};

export const 그래픽카드를_다시_넣었을때 = {
  args: {
    swaps: ['그래픽카드: 없음 → RTX 3050 6GB'],
    notes: [
      { tone: 'ok', text: '총액 945,000원 (+300,000원) · 예산 555,000원 남음' },
      { tone: 'ok', text: '▲ 그래픽 성능 단계 0 → 1 (추정, 최고 5)' },
      { tone: 'ok', text: '▲ 그래픽 메모리 0GB → 6GB' },
    ],
  },
};
