export const english = localStorage.getItem('is5312-language') === 'en';

export const lang = english ? 'en' : 'zh';
export const t = (zh, en) => english ? en : zh;

const englishLabels = {
  '全部': 'All',
  '课后作业': 'Assignments',
  '必做': 'Core',
  '独立编写': 'Write code',
  '预测输出': 'Predict output',
  '调试': 'Debug',
  '补全': 'Complete code',
  '综合补练': 'Extra practice',
  '概念': 'Concept',
  '读代码': 'Walkthrough',
  '动手实验': 'Experiment',
  '练习': 'Practice',
  '通过': 'Passed',
  '已做': 'Attempted',
  '已交卷': 'Submitted',
  '思路': 'Approach',
  '解题步骤': 'Steps',
  '参考答案': 'Solution',
  '作业原题': 'Assignment handout',
  '样卷原题': 'Original sample paper',
  '参考解答': 'Reference solution',
  '作业反馈': 'Assignment feedback',
  '练习 Notebook': 'Practice notebook',
  '数据文件': 'Data file',
  '课程课件': 'Lecture slides',
  '课堂 Notebook': 'Lecture notebook',
  '待验证': 'Run or submit again',
  '运行中': 'Running',
  '等待输入': 'Waiting for input',
  '已停止': 'Stopped',
  '运行错误': 'Runtime error',
  '运行完成': 'Run complete',
  '运行失败': 'Run failed',
  '操作失败': 'Action failed',
  '全部通过': 'All tests passed',
  '部分测试失败': 'Some tests failed',
  '未通过': 'Failed',
};

export const label = (value) => english ? englishLabels[value] ?? value : value;
export const pageNumber = (current, total) => t(`第 ${current} / ${total} 页`, `Page ${current} / ${total}`);

export function applyLanguage() {
  document.documentElement.lang = t('zh-CN', 'en');
  document.title = t('IS5312 Python 学习工作台', 'IS5312 Python Learning Lab');
  const toggle = document.getElementById('language');
  toggle.textContent = t('English', '中文');
  toggle.lang = t('en', 'zh-CN');
  toggle.setAttribute('aria-label', t('Switch to English', '切换到中文'));
  toggle.addEventListener('click', () => {
    localStorage.setItem('is5312-language', t('en', 'zh'));
    location.reload();
  });
  if (!english) return;
  const staticText = {
    'button[data-view="study"]': 'Lessons',
    'button[data-view="practice"]:not([data-assignments])': 'Practice',
    'button[data-assignments]': 'Assignments',
    'button[data-view="exam"]': 'Tests',
    'button[data-view="errors"]': 'Review',
    '#backup': 'Back up',
    '#python': 'Connecting to local Python…',
    '#content > p': 'Loading lessons…',
    '#dialog form button': 'Close',
  };
  for (const [selector, value] of Object.entries(staticText)) {
    document.querySelector(selector).textContent = value;
  }
  const accessible = {
    '.brand': 'Back to lessons',
    '.top-nav': 'Workspace',
    '#sidebar': 'Course outline',
    '#content': 'Lessons and questions',
    '#workspace': 'Code workspace',
    '#dialog form button': 'Close dialog',
  };
  for (const [selector, value] of Object.entries(accessible)) {
    document.querySelector(selector).setAttribute('aria-label', value);
  }
}
