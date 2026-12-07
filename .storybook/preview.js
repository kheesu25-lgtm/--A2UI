import '../static/crt.css';

// crt.css는 앱 전체 화면(body 고정, 스크롤 없음)을 가정해서, Storybook에서는 스크롤되도록 풀어 준다.
/** @type { import('@storybook/html-vite').Preview } */
const preview = {
  parameters: {
    layout: 'fullscreen',
    options: {
      // 화면 흐름 순서: 홈 → PC 맞추기 → 견적 결과 → 부품 고르기·바꾸기 → 가격 → 노트북 → 가이드 → 내 컴퓨터
      storySort: {
        order: ['01 공통 틀', '02 홈', '03 PC 맞추기 ① 용도 고르기', '04 PC 맞추기 ② 상세 용도', '05 PC 맞추기 ③ 예산', '06 견적 결과',
          '07 부품별로 직접 고르기', '08 견적에서 부품 바꾸기', '09 가격 비교', '10 노트북 추천', '11 부품 가이드', '12 내 컴퓨터', '13 그 밖의 레이아웃'],
      },
    },
    backgrounds: { disabled: true },
    controls: { matchers: { color: /(background|color)$/i, date: /Date$/i } },
  },
  decorators: [
    (story) => {
      const frame = document.createElement('div');
      frame.style.cssText = 'min-height:100vh;padding:20px;background:var(--crt-screen-bg);display:flex;justify-content:center;align-items:flex-start';
      const screen = document.createElement('div');
      screen.style.cssText = 'width:100%;max-width:360px;display:flex;flex-direction:column;gap:12px'; // 앱의 폰 화면 폭
      const out = story();
      screen.append(typeof out === 'string' ? Object.assign(document.createElement('div'), { innerHTML: out }) : out);
      frame.append(screen);
      return frame;
    },
  ],
};

export default preview;
