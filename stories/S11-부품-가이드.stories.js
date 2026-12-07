import { guideCard } from './ui3.js';

export default { title: '11 부품 가이드' };

const guide = {
  topic: 'gpu', title: '그래픽카드 (GPU)', oneLine: '화면에 그림을 그려 주는 부품이에요.',
  role: '게임과 영상처럼 그림을 많이 그리는 일을 대신 해요. 없으면 CPU 내장그래픽이 맡아요.',
  affects: [
    { with: 'CPU', effect: 'CPU가 너무 느리면 그래픽카드가 제 성능을 못 내요.' },
    { with: '파워', effect: '그래픽카드가 클수록 파워 용량이 더 필요해요.' },
    { with: '케이스', effect: '길이가 길면 케이스에 안 들어갈 수 있어요.' },
  ],
  buying: '게임이 목적이면 가장 먼저 예산을 쓰세요. 사무용이라면 없어도 괜찮아요.',
  levels: [{ usage: '사무·인터넷', advice: '내장그래픽으로 충분해요.' }, { usage: 'FHD 게임', advice: 'RTX 4060급이면 넉넉해요.' }, { usage: '4K·AI', advice: 'VRAM 16GB 이상을 보세요.' }],
};
export const GPU = { name: '부품 가이드 카드 · GPU', render: () => guideCard(guide) };
export const CPU = { name: '부품 가이드 카드 · CPU', render: () => guideCard({ ...guide, topic: 'cpu', title: '프로세서 (CPU)', oneLine: '컴퓨터의 두뇌예요.', role: '모든 계산과 명령을 처리해요.', levels: [] }) };
export const 메모리 = { name: '부품 가이드 카드 · 메모리', render: () => guideCard({ ...guide, topic: 'ram', title: '메모리 (RAM)', oneLine: '작업대 넓이예요.', role: '지금 쓰는 프로그램을 잠깐 올려 두는 곳이에요.', levels: [] }) };
