import { guideCard, caseArtBlock, productPhoto, tabs, slider, text, divider, column, row, list, card, priceSummaryWithExport } from './ui3.js';
import { partCard, quoteOverview, button } from './ui.js';
import { el } from './ui.js';

export default { title: '스펙터미널/그 밖의 컴포넌트' };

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

export const 부품_가이드_GPU = { name: '부품 가이드 카드 (GPU)', render: () => guideCard(guide) };
export const 부품_가이드_CPU = {
  name: '부품 가이드 카드 (CPU)',
  render: () => guideCard({ ...guide, topic: 'cpu', title: '프로세서 (CPU)', oneLine: '컴퓨터의 두뇌예요.', role: '모든 계산과 명령을 처리해요.', levels: [] }),
};
export const 부품_가이드_메모리 = {
  name: '부품 가이드 카드 (메모리)',
  render: () => guideCard({ ...guide, topic: 'ram', title: '메모리 (RAM)', oneLine: '작업대 넓이예요.', role: '지금 쓰는 프로그램을 잠깐 올려 두는 곳이에요.', levels: [] }),
};

export const 케이스_모양_그림 = {
  name: '케이스 모양 그림 4종',
  render: () => list('horizontal', ...['case-itx', 'case-compact', 'case-matx', 'case-atx'].map(caseArtBlock)),
};

export const 부품_카드_케이스_그림 = {
  name: '부품 카드 (케이스 그림 포함)',
  render: () => {
    const c = partCard({ category: '케이스', name: '미들타워 (mATX)', price: 60000, spec: 'mATX · 쿨링팬 2개', status: 'ok', actionLabel: '선택' });
    c.prepend(caseArtBlock('case-matx'));
    return c;
  },
};

export const 제품_사진 = { render: () => productPhoto() };

export const 탭 = {
  render: () => tabs({ tabs: [
    { title: '요약', content: () => text('총액 865,000원 · 부품 7개') },
    { title: '부품', content: () => text('CPU · 메인보드 · 메모리 · 그래픽카드 …') },
    { title: '가격', content: () => text('가격은 조회 시점 기준이에요.', 'caption') },
  ] }),
};

export const 슬라이더 = { render: () => slider({ label: '화면 크기(인치)', min: 13, max: 17, steps: 4, value: 15 }) };

export const 가격_합계_견적서_내보내기 = {
  name: '가격 합계 + 견적서 내보내기',
  render: () => priceSummaryWithExport({
    title: '항목', exportTitle: '조립 PC 견적서', total: 715000,
    items: [
      { label: 'CPU · 라이젠5 7600', amount: 245000, seller: '쿠팡', sellerUrl: 'https://www.coupang.com/' },
      { label: '그래픽카드 · RTX 4060', amount: 400000 },
      { label: '케이스 · 미들타워', amount: 70000 },
    ],
  }),
};

export const 견적_요약_내보내기_버튼 = {
  name: '견적 요약 (복사·내보내기 포함)',
  render: () => {
    const q = quoteOverview({ total: 715000, parts: [{ category: 'CPU', name: '라이젠5 7600', price: 245000 }, { category: '그래픽카드', name: 'RTX 4060', price: 400000 }, { category: '케이스', name: '미들타워', price: 70000 }] });
    return q;
  },
};

export const 레이아웃_Column_Row_Card_Divider = {
  name: '레이아웃 (Column · Row · Card · Divider · Text)',
  render: () => column(
    text('본문 글자예요.'), text('작은 설명 글자예요.', 'caption'), divider(),
    row(button({ label: '첫째' }), button({ label: '둘째', variant: 'primary' }), button({ label: '셋째', disabled: true })),
    card(column(text('카드 안의 내용'), text('카드 안의 작은 글자', 'caption'))),
    list('vertical', card(text('세로 목록 1')), card(text('세로 목록 2'))),
  ),
};

export const 가로_목록 = {
  name: '가로로 밀리는 목록 (List horizontal)',
  render: () => list('horizontal', ...[1, 2, 3, 4].map((n) => { const c = card(text('카드 ' + n)); c.style.minWidth = '160px'; return c; })),
};
