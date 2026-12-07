import { stepper, partCard, chosenParts, compatBadge } from './ui.js';
import { caseArtBlock } from './ui3.js';
import { list } from './ui3.js';

export default { title: '07 부품별로 직접 고르기' };

const labels = ['CPU', '메인보드', '메모리', '그래픽카드', '저장장치', '파워', '케이스'];
const at = (cur) => ({ steps: labels.map((label, i) => ({ label, state: i < cur ? 'done' : i === cur ? 'cur' : 'todo' })) });
export const 단계_처음 = { name: '진행 단계 · 처음', render: () => stepper(at(0)) };
export const 단계_중간 = { name: '진행 단계 · 중간 (그래픽카드 단계)', render: () => stepper(at(3)) };
export const 단계_마지막 = { name: '진행 단계 · 마지막', render: () => stepper(at(6)) };

const base = { category: '그래픽카드', name: 'RTX 4060 8GB', price: 400000, spec: '8GB · 전력 115W · 길이 240mm', status: 'ok', actionLabel: '선택' };
export const 카드_기본 = { name: '부품 카드 · 기본', render: () => partCard(base) };
export const 카드_추천 = { name: '부품 카드 · 추천', render: () => partCard({ ...base, tag: '추천', actionLabel: '이걸로 정할게요' }) };
export const 카드_확인필요 = { name: '부품 카드 · 호환 확인 필요', render: () => partCard({ ...base, name: 'RTX 4070 12GB', price: 780000, status: 'warn', notes: [{ tone: 'warn', text: '케이스 길이 250mm 이상 필요' }] }) };
export const 카드_불가 = { name: '부품 카드 · 호환 불가', render: () => partCard({ ...base, name: 'RTX 4090 24GB', price: 2400000, status: 'error', disabled: true, actionLabel: '고를 수 없어요', notes: [{ tone: 'error', text: '파워 750W 이상 필요' }] }) };
export const 카드_케이스 = {
  name: '부품 카드 · 케이스 그림 포함',
  render: () => { const c = partCard({ category: '케이스', name: '미들타워 (mATX)', price: 60000, spec: 'mATX · 쿨링팬 2개', status: 'ok', actionLabel: '선택' }); c.prepend(caseArtBlock('case-matx')); return c; },
};
export const 케이스_4종 = { name: '케이스 모양 그림 4종', render: () => list('horizontal', ...['case-itx', 'case-compact', 'case-matx', 'case-atx'].map(caseArtBlock)) };

export const 고른_예산 = {
  name: '지금까지 고른 부품 · 예산 남음',
  render: () => chosenParts({ rows: [{ category: 'CPU', name: 'AMD 라이젠5 7600', price: 245000 }, { category: '메인보드', name: 'B650M', price: 150000 }, { category: '메모리', name: 'DDR5 16GB (8x2)', price: 70000 }], subtotal: 465000, remaining: 1035000 }),
};
export const 고른_그래픽없이 = {
  name: '지금까지 고른 부품 · 그래픽카드 없이',
  render: () => chosenParts({ rows: [{ category: 'CPU', name: 'AMD 라이젠5 7600', price: 245000 }, { category: '그래픽카드', name: '그래픽카드 없이 (내장그래픽)', price: 0 }], subtotal: 245000, remaining: 1255000 }),
};

export const 배지_호환됨 = { name: '호환 배지 · 호환됨', render: () => compatBadge({ status: 'ok', text: '호환돼요' }) };
export const 배지_확인 = { name: '호환 배지 · 확인 필요', render: () => compatBadge({ status: 'warn', text: '확인 필요' }) };
export const 배지_불가 = { name: '호환 배지 · 호환 불가', render: () => compatBadge({ status: 'error', text: '호환 불가' }) };
