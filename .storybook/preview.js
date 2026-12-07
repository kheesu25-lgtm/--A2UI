import '../static/crt.css';

// crt.css는 앱 전체 화면(body 고정, 스크롤 없음)을 가정해서, Storybook에서는 스크롤되도록 풀어 준다.
/** @type { import('@storybook/html-vite').Preview } */
const preview = {
  parameters: {
    layout: 'fullscreen',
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
