import { laptopCard, specExplain, compareTable, evidenceCard } from './ui2.js';
import { productPhoto } from './ui3.js';

export default { title: '10 노트북 추천' };

export const 카드_추천 = {
  name: '노트북 카드 · 추천',
  render: () => laptopCard({ variant: 'featured', name: '그램 14 (2025)', price: 1390000, actionLabel: '이걸로 정할게요',
    fit: { score: 86, verdict: '대학 과제와 영상 시청에 잘 맞아요', strengths: ['무게 1.0kg', '배터리 길어요'], weaknesses: ['게임은 어려워요'] },
    reason: '가볍고 오래가서 학교에 들고 다니기 좋아요.', specs: ['14인치', '16GB', 'SSD 512GB'] }),
};
export const 카드_낮음 = {
  name: '노트북 카드 · 적합도 낮음',
  render: () => laptopCard({ name: '입문 15형', price: 790000, fit: { score: 54, verdict: '용도에는 조금 부족해요', strengths: ['가격'], weaknesses: ['메모리 8GB', '화면 어두움'] }, specs: ['15.6인치', '8GB'] }),
};
export const 사양 = {
  name: '사양 쉽게 보기',
  render: () => specExplain({ score: 78, verdict: '대부분 충분해요', rows: [
    { label: '메모리', value: '16GB', status: 'enough', level: 4, need: 3, plain: '여러 창을 띄워도 여유 있어요.' },
    { label: '그래픽', value: '내장', status: 'short', level: 1, need: 3, plain: '게임을 하기엔 부족해요.' },
    { label: '저장공간', value: '512GB', status: 'almost', level: 2, need: 3, plain: '큰 파일이 많으면 금방 차요.' }] }),
};
export const 비교 = {
  name: '비교표',
  render: () => compareTable({ columns: ['내 PC', '추천 PC'], rows: [
    { label: 'CPU', values: ['i5-10400', '라이젠5 7600'] }, { label: '그래픽카드', values: ['GTX 1660', 'RTX 4060'] }, { label: '메모리', values: ['16GB', '32GB'] }] }),
};
export const 근거 = { name: '근거 카드', render: () => evidenceCard({ sourceName: '제조사 사양표', snippet: '무게 1.0kg, 배터리 최대 25시간(제조사 측정 기준).', score: 0.82 }) };
export const 사진 = { name: '제품 사진', render: () => productPhoto() };
