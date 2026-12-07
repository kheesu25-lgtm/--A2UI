import { budgetInput } from './ui.js';

export default { title: '05 PC 맞추기 ③ 예산' };

export const 기본 = { name: '예산 입력 · 기본 (50~600만원)', render: () => budgetInput({ label: '예산', value: 150 }) };
export const PC모드 = { name: '예산 입력 · PC 모드 (최대 500만원)', render: () => budgetInput({ label: '예산', max: 500, value: 150 }) };
export const 최소 = { name: '예산 입력 · 최소값', render: () => budgetInput({ label: '예산', value: 50 }) };
export const 최대 = { name: '예산 입력 · 최대값', render: () => budgetInput({ label: '예산', value: 600 }) };
