import { usePicker, choicePicker, section, tagInput, textInput, budgetInput, button, heading, el } from './ui.js';

export default { title: '스펙터미널/입력·선택' };

const USES = [
  { label: '게임', value: 'game' }, { label: '3D 툴', value: '3d' }, { label: '로컬 AI', value: 'ai' },
  { label: '디자인', value: 'design' }, { label: '영상 편집', value: 'video' }, { label: '기타', value: 'misc' },
];

export const 용도_고르기_여러개 = {
  name: '용도 고르기 (여러 개)',
  render: () => usePicker({ options: USES, selected: ['game', 'ai'], multi: true }),
};

export const 용도_고르기_하나 = {
  name: '용도 고르기 (하나만)',
  render: () => usePicker({ options: USES, selected: ['game'], multi: false }),
};

export const 상세용도_게임 = {
  name: '상세 용도 · 게임',
  render: () => {
    const c = el('div', 'a-col');
    c.append(
      section({
        title: '게임 세부 설정',
        children: [
          el('p', 'a-text caption', '즐기는 게임을 고르거나 직접 적으세요. 없는 게임은 AI가 사양을 찾아와요.'),
          choicePicker({ label: '', selected: ['lol'], options: [
            { label: '리그 오브 레전드', value: 'lol' }, { label: '배틀그라운드', value: 'pubg' }, { label: '로스트아크', value: 'lostark' }] }),
          tagInput({ label: '게임 이름 (예: 몬스터 헌터 와일즈)', placeholder: '게임 이름 (Enter로 추가)', tags: ['몬스터 헌터 와일즈'] }),
          choicePicker({ label: '목표 해상도', multi: false, selected: ['QHD'], options: [
            { label: 'FHD (1080p)', value: 'FHD' }, { label: 'QHD (1440p)', value: 'QHD' }, { label: '4K', value: '4K' }] }),
          choicePicker({ label: '목표 FPS', multi: false, selected: ['144'], options: [
            { label: '60', value: '60' }, { label: '144', value: '144' }, { label: '240 이상', value: '240' }] }),
        ],
      }),
    );
    return c;
  },
};

export const 상세용도_3D = {
  name: '상세 용도 · 3D 툴',
  render: () =>
    section({
      title: '3D 툴 세부 설정',
      children: [
        choicePicker({ label: '툴 이름', selected: ['Blender'], options: ['Blender', 'Maya', '3ds Max', 'Cinema 4D', 'Unreal Engine', 'ZBrush'].map((n) => ({ label: n, value: n })) }),
        choicePicker({ label: '모델링·렌더링', selected: ['렌더링'], options: [{ label: '모델링', value: '모델링' }, { label: '렌더링', value: '렌더링' }] }),
        choicePicker({ label: '씬 규모', multi: false, selected: ['큰 씬'], options: ['작은 씬', '보통', '큰 씬'].map((n) => ({ label: n, value: n })) }),
      ],
    }),
};

export const 상세용도_접힌_상태 = {
  name: '상세 용도 · 접힌 상태',
  render: () => section({ title: '로컬 AI 세부 설정', collapsed: true, children: [choicePicker({ label: '모델 이름과 크기', options: [{ label: 'Stable Diffusion', value: 'sd' }, { label: 'Llama 8B', value: 'llama8' }] })] }),
};

export const 칩_목록 = {
  name: '칩 목록 (ChoicePicker)',
  render: () => choicePicker({ label: '어떤 용도로 쓰실 건가요? (여러 개 선택 가능)', selected: ['대학 과제'], options: ['대학 과제', '영상 시청', '게임', '코딩'].map((n) => ({ label: n, value: n })) }),
};

export const 태그_입력 = { name: '태그 입력 (TagInput)', render: () => tagInput({ label: '게임 이름', placeholder: '게임 이름 (Enter로 추가)', tags: [] }) };

export const 글자_입력 = { name: '글자 입력 (TextInput)', render: () => textInput({ label: '내 컴퓨터 이름', placeholder: '예) 우리집 데스크탑' }) };

export const 예산_입력 = { name: '예산 입력 (BudgetInput)', render: () => budgetInput({ label: '예산', value: 150 }) };

export const 버튼 = {
  render: () => {
    const r = el('div', 'a-row');
    r.append(button({ label: '선택 완료', variant: 'primary' }), button({ label: '초기화' }), button({ label: '비활성', disabled: true }));
    return r;
  },
};

export const 화면_제목 = {
  name: '화면 제목 (Heading)',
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

const budgetArgs = { label: '예산' };
export const 예산_바_PC_모드 = { name: '예산 바 (PC 모드 · 최대 500만원)', render: () => budgetInput({ ...budgetArgs, max: 500, value: 150 }) };
export const 예산_바_최소 = { name: '예산 바 (최소값)', render: () => budgetInput({ ...budgetArgs, value: 50 }) };
export const 예산_바_최대 = { name: '예산 바 (최대값)', render: () => budgetInput({ ...budgetArgs, value: 600 }) };
