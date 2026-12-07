import { menuChip } from './ui.js';

export default {
  title: '스펙터미널/홈 메뉴 버튼 (MenuChip)',
  render: (args) => menuChip(args),
  argTypes: { tone: { control: 'inline-radio', options: ['laptop', 'pc', 'guide', 'mypc'] }, label: { control: 'text' } },
};

export const 노트북 = { args: { label: '노트북 추천', tone: 'laptop' } };
export const PC = { args: { label: 'PC 맞춤 견적', tone: 'pc' } };
export const 가이드 = { args: { label: '부품 가이드', tone: 'guide' } };
export const 내_컴퓨터 = { args: { label: '내 컴퓨터', tone: 'mypc' } };
