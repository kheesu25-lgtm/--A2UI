import { myPcCard } from './ui2.js';

export default { title: '12 내 컴퓨터' };

export const 카드 = {
  name: '내 컴퓨터 카드',
  render: () => myPcCard({ name: '우리집 데스크탑', source: '직접 입력', rows: [{ label: 'CPU', value: 'Intel i5-10400' }, { label: '그래픽카드', value: 'GTX 1660' }, { label: '메모리', value: '16GB' }], notes: ['사양은 입력한 내용 기준이에요.'] }),
};
