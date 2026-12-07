import { chat, heading, infoAlert, button, el } from './ui.js';

export default { title: '01 공통 틀' };

export const 말풍선_내_말 = { name: '대화 말풍선 · 내 말', render: () => chat({ user: '150만원으로 게임용 PC 맞춰줘' }) };
export const 말풍선_앱_답변 = { name: '대화 말풍선 · 앱 답변', render: () => chat({ bot: '예산 150만원에 맞춰서 게임용 PC를 구성했어요. 부품 옆 ‘바꾸기’로 다른 부품을 고를 수 있어요.' }) };
export const 말풍선_한번_주고받기 = { name: '대화 말풍선 · 한 번 주고받기', render: () => chat({ user: '그래픽카드 바꾸기', bot: '그래픽카드 후보예요. 호환되는 순서로 보여드려요.' }) };
export const 말풍선_기다리는_중 = { name: '대화 말풍선 · 답을 기다리는 중', render: () => chat({ user: '그래픽카드 바꾸기', wait: '생각하는 중…' }) };

export const 제목 = {
  name: '화면 제목 · 질문형 / 기본 / 소제목',
  render: () => {
    const c = el('div', 'a-col');
    c.append(
      heading({ variant: 'question', text: '어떤 걸 도와드릴까요?', sub: '말로 하거나 버튼을 눌러 시작하세요.' }),
      heading({ text: '내 설정 · 1단계', sub: '먼저 주로 하는 작업을 모두 골라 주세요.' }),
      heading({ variant: 'section', text: '바꾼 결과' }),
    );
    return c;
  },
};

export const 안내_기본 = { name: '안내 상자 · 안내', render: () => infoAlert({ tone: 'info', message: '부품 옆 ‘바꾸기’로 호환되는 다른 부품을 고를 수 있어요.' }) };
export const 안내_주의 = { name: '안내 상자 · 주의', render: () => infoAlert({ tone: 'warning', title: '호환되지 않는 부품이 있어요', message: 'CPU 소켓(AM5)과 메인보드 소켓(AM4)이 맞지 않아요.' }) };
export const 안내_오류 = { name: '안내 상자 · 오류', render: () => infoAlert({ tone: 'error', title: '견적을 확정할 수 없어요', message: '빠진 부품이 있어요: 메인보드' }) };

export const 버튼_종류 = {
  name: '버튼 · 기본 / 강조 / 비활성',
  render: () => {
    const r = el('div', 'a-row');
    r.append(button({ label: '선택 완료', variant: 'primary' }), button({ label: '초기화' }), button({ label: '비활성', disabled: true }));
    return r;
  },
};
