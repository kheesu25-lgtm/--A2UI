import { choicePicker, section, tagInput, textInput, el } from './ui.js';

export default { title: '04 PC 맞추기 ② 상세 용도' };

export const 게임 = {
  name: '접힘 영역 · 게임 세부 설정',
  render: () => {
    const c = el('div', 'a-col');
    c.append(section({
      title: '게임 세부 설정',
      children: [
        el('p', 'a-text caption', '즐기는 게임을 고르거나 직접 적으세요. 없는 게임은 AI가 사양을 찾아와요.'),
        choicePicker({ label: '', selected: ['lol'], options: [{ label: '리그 오브 레전드', value: 'lol' }, { label: '배틀그라운드', value: 'pubg' }, { label: '로스트아크', value: 'lostark' }] }),
        tagInput({ label: '게임 이름 (예: 몬스터 헌터 와일즈)', placeholder: '게임 이름 (Enter로 추가)', tags: ['몬스터 헌터 와일즈'] }),
        choicePicker({ label: '목표 해상도', multi: false, selected: ['QHD'], options: [{ label: 'FHD (1080p)', value: 'FHD' }, { label: 'QHD (1440p)', value: 'QHD' }, { label: '4K', value: '4K' }] }),
        choicePicker({ label: '목표 FPS', multi: false, selected: ['144'], options: [{ label: '60', value: '60' }, { label: '144', value: '144' }, { label: '240 이상', value: '240' }] }),
      ],
    }));
    return c;
  },
};

export const 툴3D = {
  name: '접힘 영역 · 3D 툴 세부 설정',
  render: () => section({
    title: '3D 툴 세부 설정',
    children: [
      choicePicker({ label: '툴 이름', selected: ['Blender'], options: ['Blender', 'Maya', '3ds Max', 'Cinema 4D', 'Unreal Engine', 'ZBrush'].map((n) => ({ label: n, value: n })) }),
      choicePicker({ label: '모델링·렌더링', selected: ['렌더링'], options: [{ label: '모델링', value: '모델링' }, { label: '렌더링', value: '렌더링' }] }),
      choicePicker({ label: '씬 규모', multi: false, selected: ['큰 씬'], options: ['작은 씬', '보통', '큰 씬'].map((n) => ({ label: n, value: n })) }),
    ],
  }),
};

export const 접힌 = {
  name: '접힘 영역 · 접힌 상태',
  render: () => section({ title: '로컬 AI 세부 설정', collapsed: true, children: [choicePicker({ label: '모델 이름과 크기', options: [{ label: 'Stable Diffusion', value: 'sd' }, { label: 'Llama 8B', value: 'llama8' }] })] }),
};

export const 칩 = {
  name: '칩 목록',
  render: () => choicePicker({ label: '어떤 용도로 쓰실 건가요? (여러 개 선택 가능)', selected: ['대학 과제'], options: ['대학 과제', '영상 시청', '게임', '코딩'].map((n) => ({ label: n, value: n })) }),
};
export const 태그 = { name: '태그 입력', render: () => tagInput({ label: '게임 이름', placeholder: '게임 이름 (Enter로 추가)', tags: [] }) };
export const 글자 = { name: '글자 입력', render: () => textInput({ label: '내 컴퓨터 이름', placeholder: '예) 우리집 데스크탑' }) };
