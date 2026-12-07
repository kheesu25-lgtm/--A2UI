import { partCard } from './ui.js';
import { changeResult } from './ui.js';

export default { title: '08 견적에서 부품 바꾸기' };

export const 없이_선택가능 = {
  name: '부품 카드 · 그래픽카드 없이 (고를 수 있음)',
  render: () => partCard({
    category: '그래픽카드', name: '그래픽카드 없이 (내장그래픽)', price: 0, free: true, spec: 'CPU 내장그래픽 사용', status: 'ok', actionLabel: '선택',
    notes: [
      { tone: 'ok', text: '총액 645,000원 (-400,000원) · 예산 855,000원 남음' },
      { tone: 'warn', text: '▼ 그래픽 성능 단계 3 → 0 (추정, 최고 5)' },
      { tone: 'warn', text: '고른 게임·AI 1개: 쾌적해요 → 부족해요' },
    ],
  }),
};
export const 없이_현재구성 = {
  name: '부품 카드 · 그래픽카드 없이 (현재 구성)',
  render: () => partCard({ category: '그래픽카드', name: '그래픽카드 없이 (내장그래픽)', price: 0, free: true, spec: 'CPU 내장그래픽 사용', status: 'ok', disabled: true, actionLabel: '현재 구성에 포함', notes: [{ tone: 'ok', text: '지금 구성이에요 (비교 기준)' }] }),
};
export const 결과_없앴을때 = {
  name: '바꾼 결과 · 그래픽카드를 없앴을 때',
  render: () => changeResult({ swaps: ['그래픽카드: RTX 4060 8GB → 없음'], notes: [
    { tone: 'ok', text: '총액 645,000원 (-400,000원) · 예산 855,000원 남음' },
    { tone: 'warn', text: '▼ 그래픽 성능 단계 3 → 0 (추정, 최고 5)' },
    { tone: 'warn', text: '고른 게임·AI 1개: 쾌적해요 → 부족해요' }] }),
};
export const 결과_다시넣었을때 = {
  name: '바꾼 결과 · 그래픽카드를 다시 넣었을 때',
  render: () => changeResult({ swaps: ['그래픽카드: 없음 → RTX 3050 6GB'], notes: [
    { tone: 'ok', text: '총액 945,000원 (+300,000원) · 예산 555,000원 남음' },
    { tone: 'ok', text: '▲ 그래픽 성능 단계 0 → 1 (추정, 최고 5)' },
    { tone: 'ok', text: '▲ 그래픽 메모리 0GB → 6GB' }] }),
};
