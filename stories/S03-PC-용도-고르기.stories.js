import { usePicker } from './ui.js';

export default { title: '03 PC 맞추기 ① 용도 고르기' };

const USES = [
  { label: '게임', value: 'game' }, { label: '3D 툴', value: '3d' }, { label: '로컬 AI', value: 'ai' },
  { label: '디자인', value: 'design' }, { label: '영상 편집', value: 'video' }, { label: '기타', value: 'misc' },
];
export const 여러개 = { name: '용도 고르기 · 여러 개', render: () => usePicker({ options: USES, selected: ['game', 'ai'], multi: true }) };
export const 하나만 = { name: '용도 고르기 · 하나만', render: () => usePicker({ options: USES, selected: ['game'], multi: false }) };
