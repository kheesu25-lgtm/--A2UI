import { infoAlert } from './ui.js';

export default {
  title: '스펙터미널/안내 상자 (InfoAlert)',
  render: (args) => infoAlert(args),
  argTypes: { tone: { control: 'inline-radio', options: ['info', 'warning', 'error'] } },
};

export const 안내 = { args: { tone: 'info', message: '부품 옆 ‘바꾸기’로 호환되는 다른 부품을 고를 수 있어요.' } };
export const 주의 = { args: { tone: 'warning', title: '호환되지 않는 부품이 있어요', message: 'CPU 소켓(AM5)과 메인보드 소켓(AM4)이 맞지 않아요.' } };
export const 오류 = { args: { tone: 'error', title: '견적을 확정할 수 없어요', message: '빠진 부품이 있어요: 메인보드' } };
