import { chat } from './ui.js';

export default { title: '스펙터미널/대화 말풍선', render: (args) => chat(args) };

export const 내_말 = { args: { user: '150만원으로 게임용 PC 맞춰줘' } };
export const 앱_답변 = { args: { bot: '예산 150만원에 맞춰서 게임용 PC를 구성했어요. 부품 옆 ‘바꾸기’로 다른 부품을 고를 수 있어요.' } };
export const 대화_한_번 = {
  args: { user: '그래픽카드 바꾸기', bot: '그래픽카드 후보예요. 호환되는 순서로 보여드려요.' },
};
export const 답을_기다리는_중 = { args: { user: '그래픽카드 바꾸기', wait: '생각하는 중…' } };
