import { menuChip } from './ui.js';

export default { title: '02 홈' };

const args = { argTypes: { tone: { control: 'inline-radio', options: ['laptop', 'pc', 'guide', 'mypc'] }, label: { control: 'text' } } };
export const 노트북 = { name: '홈 메뉴 버튼 · 노트북 추천', ...args, args: { label: '노트북 추천', tone: 'laptop' }, render: (a) => menuChip(a) };
export const PC = { name: '홈 메뉴 버튼 · PC 맞춤 견적', ...args, args: { label: 'PC 맞춤 견적', tone: 'pc' }, render: (a) => menuChip(a) };
export const 가이드 = { name: '홈 메뉴 버튼 · 부품 가이드', ...args, args: { label: '부품 가이드', tone: 'guide' }, render: (a) => menuChip(a) };
export const 내_컴퓨터 = { name: '홈 메뉴 버튼 · 내 컴퓨터', ...args, args: { label: '내 컴퓨터', tone: 'mypc' }, render: (a) => menuChip(a) };
