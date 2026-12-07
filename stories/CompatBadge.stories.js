import { compatBadge } from './ui.js';

export default {
  title: '스펙터미널/호환 배지 (CompatBadge)',
  render: (args) => compatBadge(args),
  argTypes: { status: { control: 'inline-radio', options: ['ok', 'warn', 'error'] }, text: { control: 'text' } },
};

export const 호환됨 = { args: { status: 'ok', text: '호환돼요' } };
export const 확인필요 = { args: { status: 'warn', text: '확인 필요' } };
export const 호환불가 = { args: { status: 'error', text: '호환 불가' } };
