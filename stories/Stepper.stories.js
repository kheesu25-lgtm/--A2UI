import { stepper } from './ui.js';

export default { title: '스펙터미널/진행 단계 (Stepper)', render: (args) => stepper(args) };

const labels = ['CPU', '메인보드', '메모리', '그래픽카드', '저장장치', '파워', '케이스'];
const at = (cur) => ({ steps: labels.map((label, i) => ({ label, state: i < cur ? 'done' : i === cur ? 'cur' : 'todo' })) });

export const 처음 = { args: at(0) };
export const 중간_그래픽카드 = { args: at(3) };
export const 마지막 = { args: at(6) };
