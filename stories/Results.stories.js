import { laptopCard, priceSummary, compareTable, myPcCard, runGuide, priceCompare, perfPanel, specExplain, evidenceCard } from './ui2.js';

export default { title: '스펙터미널/결과 카드' };

export const 노트북_카드_추천 = {
  name: '노트북 카드 (추천)',
  render: () => laptopCard({
    variant: 'featured', name: '그램 14 (2025)', price: 1390000, actionLabel: '이걸로 정할게요',
    fit: { score: 86, verdict: '대학 과제와 영상 시청에 잘 맞아요', strengths: ['무게 1.0kg', '배터리 길어요'], weaknesses: ['게임은 어려워요'] },
    reason: '가볍고 오래가서 학교에 들고 다니기 좋아요.', specs: ['14인치', '16GB', 'SSD 512GB'],
  }),
};
export const 노트북_카드_적합도_낮음 = {
  name: '노트북 카드 (적합도 낮음)',
  render: () => laptopCard({ name: '입문 15형', price: 790000, fit: { score: 54, verdict: '용도에는 조금 부족해요', strengths: ['가격'], weaknesses: ['메모리 8GB', '화면 어두움'] }, specs: ['15.6인치', '8GB'] }),
};

const items = [
  { label: 'CPU · 라이젠5 7600', amount: 245000 }, { label: '메인보드 · B650M', amount: 150000 },
  { label: '메모리 · DDR5 16GB', amount: 70000 }, { label: '그래픽카드 · RTX 4060', amount: 400000 },
];
export const 가격_합계 = { render: () => priceSummary({ title: '항목', items, total: 865000 }) };

export const 비교표 = {
  render: () => compareTable({
    columns: ['내 PC', '추천 PC'],
    rows: [{ label: 'CPU', values: ['i5-10400', '라이젠5 7600'] }, { label: '그래픽카드', values: ['GTX 1660', 'RTX 4060'] }, { label: '메모리', values: ['16GB', '32GB'] }],
  }),
};

export const 내_컴퓨터 = {
  render: () => myPcCard({
    name: '우리집 데스크탑', source: '직접 입력',
    rows: [{ label: 'CPU', value: 'Intel i5-10400' }, { label: '그래픽카드', value: 'GTX 1660' }, { label: '메모리', value: '16GB' }],
    notes: ['사양은 입력한 내용 기준이에요.'],
  }),
};

export const 실행_가이드 = {
  render: () => runGuide({
    title: '내 게임·AI, 이 PC로는?', summary: '2개 중 1개를 쾌적하게 즐길 수 있어요',
    rows: [
      { name: '리그 오브 레전드', status: 'rec', label: '쾌적해요', detail: '최고 옵션도 144fps 이상 나와요.' },
      { name: '로스트아크', status: 'min', label: '보통이에요', detail: '중간 옵션에서 60fps 안팎이에요.', note: '옵션을 낮추면 더 부드러워요.' },
    ],
  }),
};

export const 실행_가이드_내PC와_비교 = {
  name: '실행 가이드 (내 PC와 비교)',
  render: () => runGuide({
    title: '내 PC와 비교', rows: [
      { name: '배틀그라운드', status: 'rec', label: '쾌적해요', detail: '추천 PC에서는 144fps가 나와요.', mine: { status: 'low', label: '부족해요', detail: '내 PC에서는 40fps대예요.' } },
    ],
  }),
};

export const 가격_비교 = {
  render: () => priceCompare({
    found: 2, count: 3, total: 315000,
    rows: [
      { label: 'CPU', name: '라이젠5 7600', best: 245000, trend: { diff: -8000 }, offers: [{ mall: '쿠팡', price: 245000 }, { mall: '11번가', price: 251000 }] },
      { label: '메모리', name: 'DDR5 16GB', best: 70000, trend: { diff: 3000 }, offers: [{ mall: '다나와', price: 70000 }] },
      { label: '케이스', name: '미들타워', status: 'nomatch' },
    ],
  }),
};
export const 가격_비교_예시 = { name: '가격 비교 (예시)', render: () => priceCompare({ example: true, found: 1, count: 1, total: 245000, rows: [{ label: 'CPU', name: '라이젠5 7600', best: 245000, offers: [{ mall: '예시몰', price: 245000 }] }] }) };

export const 예상_성능_패널 = {
  render: () => perfPanel({
    title: '예상 성능', note: '예시 데이터', avg: 118,
    fps: [92, 101, 110, 98, 120, 130, 115, 108, 126, 140, 122, 117, 105, 112, 128, 135, 124, 119, 133, 138],
    gauges: [{ label: 'CPU', pct: 55 }, { label: 'GPU', pct: 88 }, { label: 'RAM', pct: 40 }],
  }),
};

export const 사양_쉽게_보기 = {
  render: () => specExplain({
    score: 78, verdict: '대부분 충분해요',
    rows: [
      { label: '메모리', value: '16GB', status: 'enough', level: 4, need: 3, plain: '여러 창을 띄워도 여유 있어요.' },
      { label: '그래픽', value: '내장', status: 'short', level: 1, need: 3, plain: '게임을 하기엔 부족해요.' },
      { label: '저장공간', value: '512GB', status: 'almost', level: 2, need: 3, plain: '큰 파일이 많으면 금방 차요.' },
    ],
  }),
};

export const 근거_카드 = { render: () => evidenceCard({ sourceName: '제조사 사양표', snippet: '무게 1.0kg, 배터리 최대 25시간(제조사 측정 기준).', score: 0.82 }) };
