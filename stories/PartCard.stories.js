import { partCard } from './ui.js';

export default {
  title: '스펙터미널/부품 카드 (PartCard)',
  render: (args) => partCard(args),
  argTypes: {
    status: { control: 'inline-radio', options: ['ok', 'warn', 'error'] },
    disabled: { control: 'boolean' },
    free: { control: 'boolean' },
  },
};

const base = { category: '그래픽카드', name: 'RTX 4060 8GB', price: 400000, spec: '8GB · 전력 115W · 길이 240mm', status: 'ok', actionLabel: '선택' };

export const 기본 = { args: base };

export const 추천 = { args: { ...base, tag: '추천', actionLabel: '이걸로 정할게요' } };

export const 그래픽카드없이_고를수있음 = {
  name: '그래픽카드 없이 (고를 수 있음)',
  args: {
    category: '그래픽카드', name: '그래픽카드 없이 (내장그래픽)', price: 0, free: true, spec: 'CPU 내장그래픽 사용', status: 'ok',
    actionLabel: '선택',
    notes: [
      { tone: 'ok', text: '총액 645,000원 (-400,000원) · 예산 855,000원 남음' },
      { tone: 'warn', text: '▼ 그래픽 성능 단계 3 → 0 (추정, 최고 5)' },
      { tone: 'warn', text: '고른 게임·AI 1개: 쾌적해요 → 부족해요' },
    ],
  },
};

export const 그래픽카드없이_현재구성 = {
  name: '그래픽카드 없이 (현재 구성)',
  args: {
    category: '그래픽카드', name: '그래픽카드 없이 (내장그래픽)', price: 0, free: true, spec: 'CPU 내장그래픽 사용', status: 'ok',
    disabled: true, actionLabel: '현재 구성에 포함', notes: [{ tone: 'ok', text: '지금 구성이에요 (비교 기준)' }],
  },
};

export const 호환확인필요 = { args: { ...base, name: 'RTX 4070 12GB', price: 780000, status: 'warn', notes: [{ tone: 'warn', text: '케이스 길이 250mm 이상 필요' }] } };

export const 호환불가 = {
  args: { ...base, name: 'RTX 4090 24GB', price: 2400000, status: 'error', disabled: true, actionLabel: '고를 수 없어요', notes: [{ tone: 'error', text: '파워 750W 이상 필요' }] },
};
