import {applyLanguage, label, lang, pageNumber, t} from './i18n.js';

applyLanguage();

const $ = (id) => document.getElementById(id);
const escape = (value = '') => String(value).replace(/[&<>"']/g, (character) =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[character]);
const storageKey = 'is5312-learning-lab-v1';
const initialState = () => ({version: 1, week: 1, lesson: {}, visited: {}, drafts: {}, records: {}, exams: {}});
let state;
try { state = JSON.parse(localStorage.getItem(storageKey)) || initialState(); }
catch { state = initialState(); }
const save = () => localStorage.setItem(storageKey, JSON.stringify(state));
const browserRuntime = document.querySelector('meta[name="python-runtime"]')?.content === 'browser';

async function api(action, data, options = {}) {
  if (browserRuntime) {
    const {browserApi} = await import('./browser-api.js');
    return browserApi(action, data, lang, options);
  }
  if (action === 'run' && options.onInput) {
    const {runLocal} = await import('./local-execution.js');
    return runLocal(data, options, lang);
  }
  const response = await fetch('/api/' + action + '?lang=' + lang, data === undefined ? {} : {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(data),
    signal: options.signal,
  });
  if (!response.ok) {
    const failure = await response.json().catch(() => ({}));
    throw new Error(failure.error || t('本地 Python 服务暂不可用。', 'The local Python service is unavailable.'));
  }
  return response.json();
}

let course;
try { course = await api('course'); }
catch (error) {
  $('content').textContent = error.message;
  throw error;
}

const questions = Object.fromEntries(
  [...course.weeks.flatMap((week) => [...week.practice, ...week.exam, ...week.assignments]), ...course.mock, ...course.lab_sample].map((question) => [question.id, question])
);
const filters = ['全部', '课后作业', '必做', '独立编写', '预测输出', '调试', '补全', '综合补练'];
let view = state.resume?.view || 'study';
let activeQuestion = state.resume?.question || '';
let activeExam = state.resume?.exam || '';
let practiceFilter = state.resume?.filter || '全部';
let errorReviewIds = state.resume?.errorReviewIds || [];
let panel = null;
let feedback = new Map();
let hints = new Map();
let hintLevels = new Map();
const week = () => course.weeks[state.week - 1];
const allLessons = course.weeks.flatMap((item) => item.lessons);
const lesson = () => week().lessons.find((item) => item.id === state.lesson[state.week]) || week().lessons[0];
const pad = (number) => String(number).padStart(2, '0');
const examName = (id) => {
  if (id === 'mock') return t('第 1–9 周综合上机模拟', 'Mock exam · Weeks 1–9');
  if (id === 'lab-sample') return t('期末上机样卷', 'Final Lab Test Sample');
  const number = Number(id.slice(5));
  return t(`第 ${number} 周测`, `Week ${number} quiz`);
};
const examQuestions = (id) => {
  if (id === 'mock') return course.mock;
  if (id === 'lab-sample') return course.lab_sample;
  return course.weeks[Number(id.slice(5)) - 1].exam;
};
const record = (id) => state.records[id] || {attempts: 0};
const related = (first, second) => first.id !== second.id && (
  first.topic ? first.topic === second.topic && !(
    (['独立编写', '补全'].includes(first.mode) && ['独立编写', '补全'].includes(second.mode) && !first.exam && !second.exam) ||
    (['预测输出', '调试'].includes(first.mode) && ['预测输出', '调试'].includes(second.mode))
  ) : first.week === second.week
);
const currentExam = () => state.exams[activeExam];

function mode(next) {
  view = next;
  activeQuestion = '';
  activeExam = '';
  render();
}

function selectWeek(number) {
  state.week = number;
  activeQuestion = '';
  activeExam = '';
  if (practiceFilter !== '课后作业') practiceFilter = '全部';
  if (view === 'errors') view = 'study';
  save();
  render();
}

function openQuestion(id, fromErrors = false) {
  const question = questions[id];
  if (fromErrors && (view !== 'errors' || !activeQuestion)) {
    errorReviewIds = unresolvedErrors().map(([key]) => key).filter(canReviewError);
  }
  state.week = question.week;
  activeQuestion = id;
  activeExam = question.exam;
  view = fromErrors ? 'errors' : question.exam ? 'exam' : 'practice';
  if (view === 'practice' && !filteredPracticeItems().includes(question)) {
    practiceFilter = question.mode === '课后作业' ? '课后作业' : '全部';
  }
  const entries = fromErrors ? unresolvedErrors().map(([key]) => questions[key])
    : question.exam ? examQuestions(question.exam) : filteredPracticeItems();
  const index = entries.indexOf(question);
  if (index >= 0) (state.listPages ??= {})[listKey()] = Math.floor(index / listPageSize);
  render();
}

function sidebar() {
  const completed = allLessons.filter((item) => state.visited[item.id]).length;
  $('sidebar').innerHTML = `
    <div class="sidebar-head"><strong>${t('课程目录', 'Course outline')}</strong><span class="caption">${t(`已运行 ${completed} / ${allLessons.length} 节示例`, `Examples run: ${completed} / ${allLessons.length}`)}</span>
      <div class="progress" role="progressbar" aria-label="${t('示例完成度', 'Example progress')}" aria-valuemin="0" aria-valuemax="${allLessons.length}" aria-valuenow="${completed}"><i style="--p:${completed / allLessons.length}"></i></div></div>
    <div class="week-list">${course.weeks.map((item, order) => {
      const selected = item.week === state.week;
      const count = item.lessons.filter((entry) => state.visited[entry.id]).length;
      return `<button class="week" data-week="${item.week}" aria-expanded="${selected}" data-done="${count === 6}" style="--i:${order}"><span class="index">${pad(item.week)}</span><span>${item.title}</span><small>${count}/6</small><i class="meter" style="--p:${count / 6}" aria-hidden="true"></i></button>
      ${selected && view === 'study' ? `<div class="lesson-nav">${item.lessons.map((entry, position) =>
        `<button class="lesson-link" data-lesson="${entry.id}" style="--i:${position}" ${entry.id === lesson().id ? 'aria-current="step"' : ''}>${escape(entry.title)}${state.visited[entry.id] ? `<span class="tick" aria-label="${t('已运行', 'Run')}"> ✓</span>` : ''}</button>`).join('')}</div>` : ''}
      `;
    }).join('')}</div>
    ${view === 'study' ? `<label class="mobile-lessons">${t('知识点', 'Topic')}
      <select id="mobile-lesson">${week().lessons.map((entry) =>
        `<option value="${entry.id}" ${entry.id === lesson().id ? 'selected' : ''}>${escape(entry.title)}</option>`).join('')}
      </select></label>` : ''}
    <div class="sidebar-footer caption">Analytical Programming<br>with Python</div>`;
}

const lessonPages = ['概念', '读代码', '动手实验', '练习'];

function updateLessonPage(index) {
  (state.lessonPages ??= {})[lesson().id] = index;
  save();
  $('lesson-page-content').scrollTop = 0;
  $('content').querySelectorAll('[data-lesson-panel]').forEach((section, page) => {
    section.hidden = page !== index;
  });
  $('content').querySelectorAll('[data-lesson-page]').forEach((button, page) => {
    if (page === index) button.setAttribute('aria-current', 'step');
    else button.removeAttribute('aria-current');
  });
  $('lesson-page-count').textContent = pageNumber(index + 1, lessonPages.length);
  $('lesson-page-previous').disabled = index === 0;
  $('lesson-page-next').hidden = index === lessonPages.length - 1;
  if ($('lesson-page-next-unit')) $('lesson-page-next-unit').hidden = index !== lessonPages.length - 1;
}

function study() {
  const item = lesson();
  const number = week().lessons.indexOf(item) + 1;
  const hasNext = number < week().lessons.length || state.week < course.weeks.length;
  const source = week().ppt
    ? t(`按 ${escape(week().ppt)} 编写的可运行示例`, `Examples based on ${escape(week().ppt)}`)
    : `${t('基于原课程示例', 'Based on course examples')} · week${state.week}.py <button data-source="${state.week}">${t('原代码', 'Original code')}</button><button data-notes="${state.week}">${t('详细讲义', 'Original notes')}</button>`;
  const experiment = item.experiment;
  const courseFiles = week().assignment_files.filter((file) => ['课程课件', '课堂 Notebook', '数据文件'].includes(file.label));
  $('content').innerHTML = `
    <div class="lesson-heading">
      <div class="eyebrow">WEEK ${pad(state.week)} / LESSON ${pad(number)}</div>
      <h1>${escape(item.title)}</h1>
      <nav class="lesson-page-nav" aria-label="${t('本节分页', 'Lesson pages')}">
        ${lessonPages.map((pageLabel, index) => `<button data-lesson-page="${index}">${label(pageLabel)}</button>`).join('')}
      </nav>
    </div>
    <div class="lesson-page-content" id="lesson-page-content">
    <section data-lesson-panel>
      <p class="caption">${escape(week().title)} · ${escape(week().description)}</p>
      <p class="lead">${escape(item.goal)}</p>
      <h2>${t('先理解', 'Concept')}</h2>
      <p>${escape(item.concept)}</p>
      <div class="source">${source}</div>
      ${courseFiles.some((file) => file.label === '课程课件') ? `<details><summary>${t('本周课件、Notebook 和数据', 'Slides, notebook and data')}</summary>${resourceList(courseFiles)}</details>` : ''}
    </section>
    <section data-lesson-panel hidden>
      <h2>${t('逐行读示例', 'Code walkthrough')}</h2>
      <ol class="lesson-trace">${item.trace.map((step) => `
        <li>
          <span class="caption">${t(`第 ${step.lines} 行`, `Line ${step.lines}`)}</span>
          <pre><code>${escape(step.code)}</code></pre>
          <p>${escape(step.explanation)}</p>
        </li>`).join('')}</ol>
      <div class="actions"><button data-example="original">${t('打开原示例', 'Load original example')}</button></div>
      <details><summary>${t('核对原示例输出', 'Check original output')}</summary><pre class="sample">${escape(item.output)}</pre></details>
    </section>
    <section data-lesson-panel hidden>
      <h2>${t('改一处，看看会发生什么', 'Change one thing and see what happens')}</h2>
      <p>${escape(experiment.question)}</p>
      <div class="actions"><button data-example="variation">${t('载入改动后的示例', 'Load experiment')}</button></div>
      <details><summary>${t('查看改动与结果', 'See the change and result')}</summary>
        <div class="lesson-diff"><span class="caption">${t('改动前', 'Before')}</span><pre><code>${escape(experiment.before)}</code></pre>
          <span class="caption">${t('改动后', 'After')}</span><pre><code>${escape(experiment.after)}</code></pre></div>
        <pre class="sample">${escape(experiment.output)}</pre>
        <p class="lesson-result-note">${escape(experiment.why)}</p>
      </details>
      <div class="lesson-section">
        <h2>${t('常见错误', 'Common mistakes')}</h2>
        <p>${escape(item.pitfall)}</p>
      </div>
    </section>
    <section data-lesson-panel hidden>
      <h2>${t('轮到你', 'Your turn')}</h2>
      <p>${t('可以先做补全熟悉写法，再试独立题。两种模式使用同一任务，想先检验自己时直接选独立编程。', 'Complete the starter code first, or write your own solution to the same task.')}</p>
      <div class="actions"><button data-question="${item.id}-fill">${t('先补全一行', 'Complete one line')}</button><button class="primary" data-question="${item.id}-write">${t('独立编程', 'Write code')}</button></div>
      <div class="lesson-section">
        <h2>${t('本周复习', 'Review this week')}</h2>
        <div class="actions"><button data-view="practice">${t('本周题库', 'Weekly practice')}</button><button data-assignments>${t('本周作业', 'Weekly assignments')}</button><button data-exam="week-${state.week}">${t('本周上机测验', 'Weekly quiz')}</button><button data-exam="mock">${t('综合模拟', 'Mock exam')}</button></div>
      </div>
    </section>
    </div>
    <nav class="lesson-pagination" aria-label="${t('翻页', 'Pagination')}">
      <button id="lesson-page-previous" data-page-step="-1">${t('← 上一页', '← Previous')}</button>
      <span id="lesson-page-count" class="caption" role="status"></span>
      <span>
        <button class="primary" id="lesson-page-next" data-page-step="1">${t('下一页 →', 'Next →')}</button>
        ${hasNext ? `<button class="primary" id="lesson-page-next-unit" data-next hidden>${t('下一小节 →', 'Next lesson →')}</button>` : ''}
      </span>
    </nav>`;
  updateLessonPage(state.lessonPages?.[item.id] ?? 0);
  showLessonEditor(item);
}

function showLessonEditor(item, variation = false) {
  workspace({
    key: variation ? item.id + ':variation' : item.id,
    lessonId: item.id,
    code: variation ? item.experiment.code : item.code,
    readOnly: false,
    title: variation ? 'experiment.py' : 'lesson.py',
  });
}

const listPageSize = 6;

function listKey() {
  if (view === 'practice') return `practice-${state.week}-${practiceFilter}`;
  if (view === 'exam') return `exam-${activeExam || 'home'}`;
  return 'errors';
}

function pagedList(heading, items, format) {
  const total = Math.max(1, Math.ceil(items.length / listPageSize));
  const page = Math.min(state.listPages?.[listKey()] ?? 0, total - 1);
  const start = page * listPageSize;
  $('content').innerHTML = `
    <div class="lesson-heading">${heading}</div>
    <div class="lesson-page-content">${format(items.slice(start, start + listPageSize), start)}</div>
    ${items.length ? `<nav class="lesson-pagination" aria-label="${t('列表翻页', 'List pages')}">
      <button data-list-page="${page - 1}" ${page === 0 ? 'disabled' : ''}>${t('← 上一页', '← Previous')}</button>
      <span class="caption" role="status">${pageNumber(page + 1, total)}</span>
      <button data-list-page="${page + 1}" ${page === total - 1 ? 'disabled' : ''}>${t('下一页 →', 'Next →')}</button>
    </nav>` : ''}`;
}

function rows(items, showMode = true, start = 0) {
  return `<div class="question-list" id="question-list">${items.map((question, index) => {
    const entry = question.exam ? state.exams[question.exam]?.results[question.id] : state.records[question.id];
    const status = entry?.total && entry.passed === entry.total ? '通过' : entry?.attempts ? '已做' : question.core && !question.exam ? '必做' : '';
    return `<button class="qrow" data-question="${question.id}" data-status="${status}" style="--i:${index}" ${question.id === activeQuestion ? 'aria-current="step"' : ''}>
      <span class="qindex">${pad(start + index + 1)}</span><span><b>${escape(question.title)}</b>${showMode ? `<br><small>${label(question.mode)} · W${pad(question.week)}</small>` : ''}</span><small>${label(status)}</small>
    </button>`;
  }).join('')}</div>`;
}

function filteredPracticeItems() {
  if (practiceFilter === '课后作业') return week().assignments;
  return week().practice.filter((item) => practiceFilter === '全部' || (practiceFilter === '必做' ? item.core : item.mode === practiceFilter));
}

function resourceList(files) {
  return `<ul>${files.map((file) => `<li>${label(file.label)} · <a href="${file.url}" download="${escape(file.name)}">${escape(file.name)}</a></li>`).join('')}</ul>`;
}

function datasetPanel(files) {
  if (!files.length) return '';
  const title = t('数据文件', 'Data files');
  return `<section class="data-files" aria-label="${title}">
    <h2>${title}</h2>
    <p class="caption">${t('网页已提供同名文件。在 Notebook 中运行时，把下载的文件放到当前工作目录。', 'The website provides these files. To run the code in a notebook, download them to its working directory.')}</p>
    ${files.map((file) => `<div class="data-file">
      <div class="actions">
        <a href="${escape(file.url)}" download="${escape(file.name)}">${t('下载', 'Download')} ${escape(file.name)}</a>
        <span class="caption">${file.original ? t('课程原文件', 'Original course file') : t('练习样例', 'Practice sample')}</span>
      </div>
      <details>
        <summary>${file.truncated ? t('预览前 6 行', 'Preview first 6 lines') : t('预览内容', 'Preview contents')}</summary>
        <pre class="sample">${escape(file.preview || t('（空文件）', '(Empty file)'))}</pre>
      </details>
    </div>`).join('')}
  </section>`;
}

function assignmentResources() {
  const {assignment_files: files, assignment_self_check: checks} = week();
  const teacherSolutions = files.filter((file) => file.label === '参考解答');
  const teacherFeedback = files.filter((file) => file.label === '作业反馈');
  return `
    ${teacherSolutions.length || teacherFeedback.length ? `<section class="teacher-solutions">
      <h2>${t('老师原答案', 'Teacher’s original solutions')}</h2>
      <div class="actions">
        ${teacherSolutions.map((file) => `<button data-teacher-solution="${file.url}" class="primary">${t('查看老师原答案', 'Read the teacher’s solution')}</button>`).join('')}
        ${teacherFeedback.map((file) => `<a href="${file.url}" download="${escape(file.name)}">${t('下载老师反馈课件', 'Download teacher feedback slides')}</a>`).join('')}
      </div>
    </section>` : ''}
    <h2>${t('原题与附件', 'Original files and attachments')}</h2>
    ${files.length ? resourceList(files)
      : `<p class="caption">${t('本周尚未收录原始作业文件。', 'No original assignment files have been added for this week.')}</p>`}
    ${checks.map((item) => `<section class="work-section"><h3>${escape(item.title)}</h3><p>${escape(item.text)}</p></section>`).join('')}`;
}

function practice() {
  if (activeQuestion) return showQuestion(questions[activeQuestion]);
  const assignments = practiceFilter === '课后作业';
  const count = week().assignments.length;
  const firstAssignmentWeek = course.weeks.find((item) => item.assignments.length);
  pagedList(`
    <div class="eyebrow">PRACTICE / WEEK ${pad(state.week)}</div>
    <h1>${assignments ? t('本周作业', 'Weekly assignments') : t('本周题库', 'Weekly practice')}</h1>
      <p class="lead">${assignments ? (count ? t(`${count} 道可判题练习，改编自本周作业。`, `${count} graded exercises adapted from this week’s assignment.`) : t('本周暂无已核实的作业题。', 'No verified assignment questions for this week.')) :
      `${escape(week().title)} · ${t(`${week().practice.length} 道随堂及扩展题，另有 ${week().exam.length} 道周测题。`, `${week().practice.length} practice questions and a separate ${week().exam.length}-question quiz.`)}`}</p>
    ${assignments && !count && firstAssignmentWeek ? `<div class="actions"><button data-week="${firstAssignmentWeek.week}">${t(`查看第 ${firstAssignmentWeek.week} 周作业 →`, `Open Week ${firstAssignmentWeek.week} assignments →`)}</button></div>` : ''}
    <div class="filters">${filters.map((filter) => `<button data-filter="${filter}" aria-pressed="${filter === practiceFilter}">${label(filter)}</button>`).join('')}</div>
  `, filteredPracticeItems(), (items, start) => rows(items, true, start));
  $('workspace').innerHTML = assignments ? assignmentResources()
    : `<div class="eyebrow">PYTHON WORKBENCH</div><h2>${t('从题库选一道题', 'Select a practice question')}</h2><p class="caption">${t('先跑公开样例，再提交多组测试。', 'Run the public example, then submit against multiple cases.')}</p>`;
}

function examHome() {
  if (activeQuestion) return showQuestion(questions[activeQuestion]);
  if (activeExam) {
    const session = currentExam();
    const items = examQuestions(activeExam);
    const score = items.filter((question) => {
      const result = session?.results[question.id];
      return result?.total && result.passed === result.total;
    }).length;
    const started = !!session;
    const finished = session?.finished;
    pagedList(`
      <button class="quiet" data-view="exam">${t('← 测试首页', '← All tests')}</button>
      <div class="eyebrow">COMPUTER LAB / ${items.length} QUESTIONS</div>
      <h1>${examName(activeExam)}</h1>
      ${activeExam === 'lab-sample' ? `<p class="caption">${t('按原 PDF 的 4 大题拆为 20 道网页小题。网站按通过题数计分，原卷分值与输出要求见 PDF。', 'The four PDF questions are adapted into 20 web exercises. The website counts passed exercises. See the PDF for original marks and output requirements.')}</p>` : ''}
      <p class="lead">${finished ? t(`本次通过 ${score} / ${items.length} 道。点题目回看失败用例和解析。`, `Passed ${score} of ${items.length} questions. Open a question to review the solution and failed cases.`) :
        t('题目可跳过和返回。答题期间显示运行错误和通过情况，交卷后开放解析。', 'Skip questions and return later. See errors and pass counts while working. Solutions are available after submission.')}</p>
      <div class="actions">
        ${!started ? `<button class="primary" data-start>${t('开始答题', 'Start quiz')}</button>` :
          finished ? `<button data-restart>${t('重新开始一轮', 'Start a new attempt')}</button>` : `<button class="primary" data-finish>${t('交卷并查看解析', 'Finish and review')}</button>`}
      </div>`, started ? items : [], (visible, start) => rows(visible, false, start));
  } else {
    pagedList(`
      <div class="eyebrow">COMPUTER LAB</div><h1>${t('上机测试', 'Coding tests')}</h1>
      <p class="lead">${t('练习期末上机样卷、站内综合模拟，或按周复习。', 'Practice the final lab sample, the site’s mock exam, or a weekly quiz.')}</p>
      <div class="actions"><button class="primary" data-exam="lab-sample">${t('打开期末上机样卷', 'Open Final Lab Test Sample')}</button><button data-exam="mock">${t('打开综合模拟', 'Open mock exam')}</button><button data-exam="week-${state.week}">${t(`打开第 ${state.week} 周测`, `Open Week ${state.week} quiz`)}</button></div>`,
      course.weeks, (items) => `<h2>${t('每周测验', 'Weekly quizzes')}</h2>
      ${items.map((item, order) => {
        const done = state.exams['week-' + item.week]?.finished;
        return `<button class="qrow" data-exam="week-${item.week}" data-status="${done ? '已交卷' : ''}" style="--i:${order}"><span class="qindex">${pad(item.week)}</span><span>${escape(item.title)}</span><small>${done ? label('已交卷') : t('6 题', '6 questions')}</small></button>`;
      }).join('')}`);
  }
  $('workspace').innerHTML = `<div class="eyebrow">EXAM MODE</div><h2>${t('独立完成代码', 'Work independently')}</h2><p class="caption">${t('交卷之后可查看参考解法。测试成绩和草稿保存在当前浏览器。', 'Review solutions after submitting. Scores and drafts are saved in this browser.')}</p>
    ${(!activeExam || activeExam === 'lab-sample') && course.lab_sample_files.length ? `<h3>${t('样卷与配套数据', 'Sample paper and datasets')}</h3>${resourceList(course.lab_sample_files)}` : ''}`;
}

function showQuestion(question) {
  const session = question.exam ? currentExam() : null;
  const finished = !!session?.finished;
  const reviewing = view === 'errors';
  const entries = reviewing ? errorReviewIds.map((id) => questions[id])
    : question.exam ? examQuestions(question.exam) : filteredPracticeItems();
  const index = entries.findIndex((item) => item.id === question.id);
  const result = session ? session.results[question.id] : record(question.id);
  const activeHintLevel = hintLevels.get(question.id);
  const assignment = question.mode === '课后作业';
  const hintButtons = [
    {level: 0, text: label('思路')},
    {level: 1, text: label('解题步骤')},
    {level: 2, text: assignment
      ? (question.teacher_reference_kind === 'code' ? t('老师原解', 'Teacher solution') : t('老师反馈', 'Teacher feedback'))
      : label('参考答案')},
  ];
  if (assignment) hintButtons.push({level: 3, text: t('网页判题版', 'Web grading version')});
  const navigation = reviewing ? 'data-error-question' : 'data-question';
  $('content').innerHTML = `
    <div class="lesson-heading">
      <div class="actions">
        <button class="quiet" data-back-question>← ${reviewing ? t('错题本', 'Review mistakes') : question.exam ? examName(question.exam) : question.mode === '课后作业' ? t('本周作业', 'Weekly assignments') : t('本周题库', 'Weekly practice')}</button>
        <button class="lesson-return" data-to-workspace>${t('去代码区', 'Go to editor')}</button>
        ${question.exam && !finished ? `<button data-finish>${t('交卷', 'Finish quiz')}</button>` : ''}
      </div>
      <div class="eyebrow">${question.exam === 'lab-sample' ? examName(question.exam) : `WEEK ${pad(question.week)} / ${label(question.mode)}`}${question.core && !question.exam ? ' · ' + label('必做') : ''}</div>
      <h1>${escape(question.title)}</h1>
    </div>
    <div class="lesson-page-content">
      <p class="lead">${escape(question.prompt)}</p>
      ${datasetPanel(question.data_files)}
      ${question.mode === '课后作业' ? `<p class="caption">${question.kind === 'program'
        ? t(`来源为第 ${question.week} 周作业。使用给定变量完成脚本，并用 print() 输出。老师原题中的交互格式可在 Word 和「老师原解」查看。`, `Adapted from the Week ${question.week} assignment. Write a script using the given variables and print the result. See the Word handout and teacher solution for the original interaction format.`)
        : question.kind === 'script' ? t('使用 input() 读取数据，按题目要求打印。右侧「标准输入」的每一行供一次 input() 读取。', 'Use input() and print the required output. Each line in Standard input supplies one input() call.')
        : t(`来源为第 ${question.week} 周作业。网页以函数返回值判题，原题的打印格式见 Word。`, `Adapted from the Week ${question.week} assignment. Grading uses function return values. See the Word handout for the original print format.`)}</p>
        <details><summary>${t('查看原题与附件', 'Original files and attachments')}</summary>${assignmentResources()}</details>` : ''}
      ${question.kind === 'program' ? `<p class="caption">${t('使用题目给定的变量计算，并用 print() 输出结果。提交时会用多组变量值检查同一段脚本。', 'Use the given variables and print the result. Submission tests the same script with multiple sets of values.')}</p>` : ''}
      ${question.signature ? `<pre class="sample">${escape(question.signature)}</pre>` : ''}
      ${question.samples.length ? `<section class="work-section">
        <h2>${t('公开样例', 'Public example')}</h2>
        ${!finished ? `<p class="caption">${t('「运行」只检查当前输入。「提交判题」会用题库里的各组输入运行同一段代码，可能包含额外用例。', 'Run checks the current input. Submit uses all grading cases, including any extra inputs.')}</p>` : ''}
        ${question.samples.map((sample, index) => `<div class="public-example">
          ${question.samples.length > 1 ? `<div class="row"><span class="caption">${t(`样例 ${index + 1}`, `Example ${index + 1}`)}</span>
            ${!finished && sample.stdin !== null ? `<button data-sample-input="${index}">${t(`载入样例 ${index + 1}`, `Load example ${index + 1}`)}</button>` : ''}</div>` : ''}
          <pre class="sample">${t('输入', 'Input')}\n${escape(sample.input)}\n\n${t('预期结果', 'Expected result')}\n${escape(sample.expected)}</pre>
        </div>`).join('')}
      </section>` : ''}
      ${!question.exam ? `<section class="work-section" id="hint-panel"><h2>${t('卡住了？', 'Need a hint?')}</h2>
        <div class="actions">${hintButtons.map((hint) =>
          `<button data-hint="${hint.level}" aria-pressed="${activeHintLevel === hint.level}">${hint.text}</button>`
        ).join('')}</div><div id="hint-content" hidden></div></section>` : ''}
      ${finished ? `<section class="work-section"><h2>${t('交卷解析', 'Review after submission')}</h2>
        <p class="caption">${result?.total ? t(`本题通过 ${result.passed} / ${result.total} 组`, `Passed ${result.passed} / ${result.total} cases`) : t('本题未提交', 'No submission')}</p>
        <p>${escape(session.review[question.id]?.explanation)}</p>
        <pre class="sample">${escape(session.review[question.id]?.solution)}</pre>
        ${result?.total && result.passed < result.total ? `<button data-review>${t('查看失败用例', 'Show failed case')}</button>` : ''}
        <button data-remediate="${question.id}">${t('补练相关知识点', 'Practice a related question')}</button></section>` : ''}
    </div>
    <nav class="lesson-pagination" aria-label="${t('题目翻页', 'Question pages')}">
      <button ${index > 0 ? `${navigation}="${entries[index - 1].id}"` : 'disabled'}>${t('← 上一题', '← Previous question')}</button>
      <span class="caption" role="status">${index >= 0 ? t(`第 ${index + 1} / ${entries.length} 题`, `Question ${index + 1} / ${entries.length}`) : ''}</span>
      <button ${index >= 0 && index < entries.length - 1 ? `${navigation}="${entries[index + 1].id}"` : 'disabled'}>${t('下一题 →', 'Next question →')}</button>
    </nav>`;
  workspace({key: question.id, code: question.starter, question, readOnly: finished || question.mode === '预测输出', title: 'exercise.py'});
  if (hints.has(question.id) && !question.exam) {
    showHint(hints.get(question.id));
  }
}

function showHint(response) {
  const content = $('hint-content');
  content.hidden = false;
  if (response.source) {
    content.innerHTML = `
      <p class="caption hint-source">${t('来源', 'Source')} · <a href="${escape(response.source_url)}" download="${escape(response.source)}">${escape(response.source)}</a></p>
      ${response.locator ? `<p class="caption">${escape(response.locator)}</p>` : ''}
      ${response.note ? `<p>${escape(response.note)}</p>` : ''}
      ${response.sections.map((section, index) => `
        ${section.heading ? `<h3>${escape(section.heading)}</h3>` : ''}
        <pre ${index === 0 ? 'id="hint-text"' : ''} class="hint-text">${escape(section.text)}</pre>`).join('')}
      ${response.images.map((src) => `<a href="${src}" target="_blank" rel="noopener"><img class="teacher-reference-image" src="${src}" alt="${t('老师反馈 PPT 中的原始图片', 'Original image from the teacher feedback slides')}"></a>`).join('')}
      <p class="caption">${questions[activeQuestion].kind === 'program'
        ? t('网页提交使用题目给定变量，直接写脚本并 print()。可切换「网页判题版」查看对应写法。', 'For web submissions, write a script using the given variables and print the result. Open the Web grading version for an example.')
        : questions[activeQuestion].kind === 'script' ? t('这题可以按老师的 input() 和 print() 写法作答。', 'This exercise accepts the teacher’s input() and print() approach.')
        : t('网页提交使用 solve() 返回值，可切换「网页判题版」查看对应写法。', 'Web submissions use a solve() return value. Open the Web grading version to see the matching interface.')}</p>`;
  } else {
    content.innerHTML = `<pre id="hint-text" class="hint-text">${escape(response.text)}</pre>`;
  }
}

function unresolvedErrors() {
  return Object.entries(state.records).filter(([id, entry]) => {
    const needsReview = Math.max(entry.failedAt || 0, entry.solutionAt || 0);
    if (!needsReview || !questions[id]) return false;
    return !Object.entries(state.records).some(([other, item]) => questions[other] && item.passingAt > needsReview && related(questions[id], questions[other]));
  }).sort(([, a], [, b]) => Math.max(b.failedAt || 0, b.solutionAt || 0) - Math.max(a.failedAt || 0, a.solutionAt || 0));
}

function canReviewError(id) {
  const exam = questions[id].exam;
  return !exam || state.exams[exam]?.finished;
}

function errors() {
  if (activeQuestion) return showQuestion(questions[activeQuestion]);
  const unresolved = unresolvedErrors();
  pagedList(`<div class="eyebrow">REVIEW LOG</div><h1>${t('错题本', 'Review mistakes')}</h1>
    <p class="lead">${unresolved.length ? t(`${unresolved.length} 道题待复测。完成一道相关新题后，原错题会从待复测清单移除。`, `${unresolved.length} question(s) to review. Solve a related question to clear the entry.`) : t('暂时没有待复测的题。提交失败或查看练习参考答案后，题目会出现在这里。', 'No questions to review. Failed submissions and questions whose solutions you view appear here.')}</p>`,
    unresolved, (items) => items.map(([id, entry]) => `<div class="row review-row"><span><strong>${escape(questions[id].title)}</strong><br><span class="caption">W${pad(questions[id].week)} · ${label(questions[id].mode)} · ${t(`提交 ${entry.attempts} 次`, `${entry.attempts} attempt(s)`)}</span></span>
      <span class="actions">${canReviewError(id) ? `<button data-error-question="${id}">${t('回看', 'Review')}</button>` : ''}
      <button data-remediate="${id}">${t('做变式题', 'Try a variant')}</button></span></div>`).join(''));
  $('workspace').innerHTML = `<div class="eyebrow">RETRY / RECALL</div><h2>${t('用新题确认掌握', 'Check your understanding')}</h2><p class="caption">${t('补练会选择同知识点的不同任务，找不到时转到同一周的综合补练。', 'Try another question on the same topic or from the same week.')}</p>`;
}

function workspace(configuration) {
  const {key, code, question, readOnly, title, lessonId} = configuration;
  const session = question?.exam ? currentExam() : null;
  const drafts = session?.drafts || state.drafts;
  let draft = drafts[key] || {};
  const archive = session || state;
  const oldFormat = !!question?.answer_format && draft.code !== undefined &&
    draft.answerFormat !== question.answer_format;
  if (oldFormat && !session?.finished) {
    (archive.previousDrafts ??= {})[key] ??= draft;
    delete drafts[key];
    draft = {};
    save();
  }
  const oldDraft = archive.previousDrafts?.[key];
  const prediction = question?.mode === '预测输出';
  const canEdit = !readOnly;
  const canSubmit = question && !session?.finished;
  const hasInput = !question || (question.kind === 'script' && !prediction);
  panel = configuration;
  $('workspace').innerHTML = `
    <div class="editor-head"><strong>${title} <span class="caption">/ Python</span></strong><div class="editor-actions">
      ${lessonId || question ? `<button class="lesson-return" data-return-to-lesson>${lessonId ? t('回到讲解', 'Back to lesson') : t('回到题面', 'Back to question')}</button>` : ''}
      ${canEdit ? `<button data-reset>${t('还原', 'Reset')}</button><button data-run>${t('▶ 运行', '▶ Run')}</button>` : ''}
      <button id="stop-run" data-stop hidden>${t('停止', 'Stop')}</button>
      ${canSubmit ? `<button data-grade class="primary">${t('提交判题', 'Submit')}</button>` : ''}
    </div></div>
    ${oldFormat || oldDraft ? `<p class="caption">${t('本题已改为脚本作答，旧函数草稿已保留。', 'This question now uses a script. Your earlier function draft has been preserved.')}
      ${oldDraft ? `<button data-previous-draft>${t('查看旧草稿', 'View previous draft')}</button>` : ''}</p>` : ''}
    ${question?.kind === 'program' ? `<details open class="program-input"><summary>${t('题目给定变量', 'Given variables')}</summary><pre id="program-variables">${escape(question.sample.input)}</pre></details>` : ''}
    <div class="editor-frame"><pre class="line-numbers" id="numbers" aria-hidden="true"></pre><textarea id="editor" aria-label="${t('Python 代码', 'Python code')}" spellcheck="false" autocapitalize="off" autocomplete="off" wrap="off" ${readOnly ? 'readonly' : ''}></textarea></div>
    ${prediction ? `<label class="form-label" for="answer">${t('你预测的完整输出', 'Your predicted output')}</label><textarea id="answer" class="answer" spellcheck="false" autocomplete="off"></textarea>` : ''}
    ${hasInput ? `<details ${question?.input ? 'open' : ''}><summary>${t('标准输入 stdin', 'Standard input (stdin)')}</summary><label class="form-label" for="stdin">${t('每行一次 input()', 'One input() per line')}${question ? t(' · 仅用于「运行」', ' · Run only') : ''}</label><textarea id="stdin" class="stdin" rows="2" ${readOnly ? 'readonly' : ''}></textarea></details>` : ''}
    ${lessonId ? datasetPanel(lesson().data_files) : ''}
    <div class="console"><div class="console-head"><strong>${t('运行结果', 'Run results')}</strong><span id="status" class="caption" role="status">${canEdit ? t('⌘ Enter 运行', '⌘ Enter to run') : t('等待操作', 'Waiting')}</span></div>
      <pre id="output" aria-label="${t('程序输出', 'Program output')}" aria-live="polite">${t('尚未运行。', 'Ready to run.')}</pre>
      ${canEdit ? `<form id="console-input" class="console-input" hidden>
        <label class="form-label" for="runtime-input">${t('程序输入 · 按 Enter 继续', 'Program input · Enter to continue')}</label>
        <div class="console-input-row"><input id="runtime-input" type="text" maxlength="65536" autocomplete="off" aria-label="${t('程序输入', 'Program input')}">
          <button type="submit" class="primary">${t('发送', 'Send')}</button></div>
      </form>` : ''}
      ${hasInput ? `<details><summary>${t('预填多行输入（可选）', 'Prefill multiple inputs (optional)')}</summary>
        <label class="form-label"><input id="use-stdin" type="checkbox" ${draft.useStdin ? 'checked' : ''}> ${t('本次运行使用预填输入', 'Use prefilled input for this run')}</label>
        <label class="form-label" for="stdin">${t('每行对应一次 input()', 'One input() per line')}</label>
        <textarea id="stdin" class="stdin" rows="2" ${readOnly ? 'readonly' : ''}></textarea></details>` : ''}
      <img id="output-chart" class="output-chart" alt="${t('Python 运行生成的 Matplotlib 图形', 'Matplotlib chart generated by Python')}" hidden></div>`;
  $('editor').value = draft.code ?? code;
  if ($('answer')) $('answer').value = draft.answer ?? '';
  if ($('stdin')) $('stdin').value = draft.input ?? question?.input ?? '';
  updateNumbers();
  $('editor').addEventListener('scroll', () => { $('numbers').scrollTop = $('editor').scrollTop; });
  refreshFeedback();
}

function updateNumbers() {
  $('numbers').textContent = $('editor').value.split('\n').map((_, index) => index + 1).join('\n');
  $('numbers').scrollTop = $('editor').scrollTop;
}

const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
let firstRender = true;
let renderedPage = '';

function moveNavPill() {
  const pill = document.querySelector('.nav-pill');
  const current = document.querySelector('.top-nav [aria-current="page"]');
  if (!pill) return;
  if (!current) { pill.style.opacity = '0'; return; }
  pill.style.opacity = '1';
  pill.style.width = current.offsetWidth + 'px';
  pill.style.transform = `translateX(${current.offsetLeft}px)`;
}
addEventListener('resize', moveNavPill);

function render() {
  if (firstRender || reducedMotion.matches || !document.startViewTransition) {
    firstRender = false;
    renderNow();
    if (!reducedMotion.matches && !document.startViewTransition) {
      ['content', 'workspace'].forEach((id) => {
        $(id).classList.remove('swap');
        void $(id).offsetWidth;
        $(id).classList.add('swap');
      });
    }
    return;
  }
  document.startViewTransition(renderNow);
}

function renderNow() {
  activeExecution?.abort();
  panel = null;
  const page = [view, state.week, activeQuestion, activeExam, view === 'study' ? lesson().id : ''].join('/');
  if (renderedPage && page !== renderedPage) scrollTo(0, 0);
  renderedPage = page;
  state.resume = {view, question: activeQuestion, exam: activeExam, filter: practiceFilter};
  if (view === 'errors' && activeQuestion) state.resume.errorReviewIds = errorReviewIds;
  save();
  document.querySelectorAll('.top-nav [data-view]').forEach((button) => {
    const active = button.dataset.view === view &&
      (view !== 'practice' || button.hasAttribute('data-assignments') === (practiceFilter === '课后作业'));
    if (active) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  });
  moveNavPill();
  $('python').innerHTML = '<i class="dot" aria-hidden="true"></i>Python ' + escape(course.python) + (browserRuntime ? ' / BROWSER' : ' / LOCAL');
  $('python').classList.add('ready');
  sidebar();
  ({study, practice, exam: examHome, errors})[view]();
}

let flashTimer;
function showFeedback({message, status, bad, chart}, animate = false) {
  if (!$('output')) return;
  $('output').textContent = message || (chart ? t('图形已生成。', 'Chart generated.') : t('没有标准输出。', 'No standard output.'));
  const image = $('output-chart');
  image.hidden = !chart;
  if (chart) image.src = 'data:image/png;base64,' + chart;
  else image.removeAttribute('src');
  $('output').classList.toggle('bad', !!bad);
  $('status').textContent = label(status);
  $('status').className = bad ? 'bad' : status === '待验证' ? 'caption' : 'good';
  const consoleBox = $('output').closest('.console');
  const loading = status === '运行中';
  consoleBox.classList.remove('flash-good', 'flash-bad', 'loading');
  if (loading) { $('status').className = ''; consoleBox.classList.add('loading'); return; }
  if (!animate) return;
  void consoleBox.offsetWidth;
  consoleBox.classList.add(bad ? 'flash-bad' : 'flash-good');
  clearTimeout(flashTimer);
  flashTimer = setTimeout(() => consoleBox.classList.remove('flash-good', 'flash-bad'), 1200);
}

function gradeMessage(result, question) {
  const {passed, total, failure} = result;
  let message = t(`通过 ${passed} / ${total} 组测试。`, `Passed ${passed} / ${total} tests.`);
  if (failure) {
    if (failure.input !== undefined && failure.number && question.mode !== '预测输出') {
      const label = failure.number <= question.samples.length ? t(`公开样例 ${failure.number}`, `Public example ${failure.number}`) : t('额外用例', 'Extra case');
      message += t('\n首个未通过：', '\nFirst failed case: ') + label;
    }
    if (failure.input !== undefined) message += t('\n\n输入：\n', '\n\nInput:\n') + failure.input;
    if (failure.expected !== undefined) message += t('\n\n预期：', '\n\nExpected:') + (failure.expected.includes('\n') ? '\n' : ' ') + (failure.expected || t('（空）', '(empty)'));
    if (failure.actual !== undefined) message += t('\n实际：', '\nActual:') + (failure.actual.includes('\n') ? '\n' : ' ') + (failure.actual || t('（空）', '(empty)'));
    if (failure.error) message += '\n\n' + failure.error;
  }
  return {message, status: passed === total ? '全部通过' : passed ? '部分测试失败' : '未通过', bad: passed !== total};
}

function payload() {
  return {
    code: $('editor').value, input: $('stdin')?.value ?? '', answer: $('answer')?.value ?? '',
    useStdin: $('use-stdin')?.checked ?? false,
    ...(panel.question?.answer_format ? {answerFormat: panel.question.answer_format} : {}),
  };
}

function refreshFeedback(animate = false) {
  const {key, question} = panel;
  const submitted = question?.exam && currentExam().results[key];
  const output = feedback.get(key) ?? (submitted && {
    ...gradeMessage(submitted, question), action: 'grade', submitted: submitted.submission,
  });
  if (!output) return;
  const current = payload();
  const previous = output.submitted;
  const stale = output.action !== 'review' && (
    previous.code !== current.code || previous.answer !== current.answer ||
    (output.action === 'run' && (previous.input !== current.input || !!previous.useStdin !== current.useStdin))
  );
  if (stale) showFeedback({message: t('代码、答案或运行输入已改动，请重新运行或提交。', 'Your code, answer, or input changed. Run or submit again.'), status: '待验证'});
  else showFeedback(output, animate);
}

function draft() {
  if (!panel) return;
  const destination = panel.question?.exam ? currentExam().drafts : state.drafts;
  destination[panel.key] = payload();
  save();
  if (!running) refreshFeedback();
}

function updateRecord(question, result) {
  const previous = record(question.id);
  const passed = result.passed === result.total;
  const entry = {...previous, ...result, attempts: previous.attempts + 1};
  entry[passed ? 'passingAt' : 'failedAt'] = Date.now();
  state.records[question.id] = entry;
  save();
}

let running = false;
let activeExecution = null;
let waitingInput = null;

function requestInput(event, signal) {
  return new Promise((resolve, reject) => {
    const form = $('console-input');
    const field = $('runtime-input');
    const cancel = () => {
      waitingInput = null;
      form.hidden = true;
      reject(new DOMException('Execution stopped', 'AbortError'));
    };
    signal.addEventListener('abort', cancel, {once: true});
    waitingInput = {
      submit(value) {
        signal.removeEventListener('abort', cancel);
        waitingInput = null;
        form.hidden = true;
        showFeedback({message: event.output + value + '\n', status: '运行中'});
        resolve(value);
      },
    };
    showFeedback({message: event.output || 'input()', status: '等待输入'});
    form.hidden = false;
    field.value = '';
    field.focus({preventScroll: true});
    field.scrollIntoView({block: 'nearest'});
    if (signal.aborted) cancel();
  });
}

document.addEventListener('submit', (event) => {
  if (event.target.id !== 'console-input') return;
  event.preventDefault();
  waitingInput?.submit($('runtime-input').value);
});

addEventListener('pagehide', () => activeExecution?.abort());

async function execute(action) {
  if (running || !panel) return;
  const {key, question, lessonId} = panel;
  const session = question?.exam ? currentExam() : null;
  const input = payload();
  const data = {id: question?.id, lesson_id: lessonId, ...input};
  if (action === 'review') {
    const submission = session.results[key].submission;
    Object.assign(data, submission, {
      review: true,
      legacy_function: question.kind === 'program' && submission.answerFormat !== question.answer_format,
    });
  }
  running = true;
  const controller = new AbortController();
  activeExecution = controller;
  const busyButton = document.querySelector(action === 'run' ? '[data-run]' : '[data-grade]');
  busyButton?.classList.add('is-running');
  document.querySelectorAll('[data-run], [data-grade], [data-finish]').forEach((button) => button.disabled = true);
  $('stop-run').hidden = false;
  showFeedback({
    message: browserRuntime ? t('正在浏览器中运行 Python，首次载入可能稍慢…', 'Running Python in the browser. The first load may take a moment…')
      : t('正在本机运行 Python…', 'Running local Python…'),
    status: '运行中',
  });
  let output;
  try {
    const result = await api(action === 'review' ? 'grade' : action, data, {
      signal: controller.signal,
      onInput: action === 'run' ? (event) => requestInput(event, controller.signal) : undefined,
    });
    controller.signal.throwIfAborted();
    if (action === 'run') {
      const display = question?.kind === 'function' && !result.error ? t('返回值：', 'Returned: ') + result.actual + '\n' + (result.output || '') : result.output;
      output = {message: [display, result.error].filter(Boolean).join('\n'), status: result.error ? '运行错误' : '运行完成', bad: !!result.error, chart: result.chart};
      if (!question && !result.error) {
        state.visited[lessonId] = true;
        save();
        if (panel?.key === key) sidebar();
      }
    } else {
      output = gradeMessage(result, question);
      if (action !== 'review') {
        if (session) {
          const previous = session.results[key];
          session.results[key] = {...result, attempts: (previous?.attempts || 0) + 1, submission: input};
          save();
        } else updateRecord(question, result);
      }
    }
  } catch (error) {
    output = error.name === 'AbortError'
      ? {message: t('运行已停止。', 'Execution stopped.'), status: '已停止'}
      : {message: error.message, status: '运行失败', bad: true};
  } finally {
    running = false;
    activeExecution = null;
    busyButton?.classList.remove('is-running');
    if ($('stop-run')) $('stop-run').hidden = true;
    document.querySelectorAll('[data-run], [data-grade], [data-finish]').forEach((button) => button.disabled = false);
  }
  feedback.set(key, {...output, action, submitted: input});
  if (panel?.key === key) refreshFeedback(true);
}

function dialog(title, html) {
  $('dialog-title').textContent = title;
  $('dialog-body').innerHTML = html;
  $('dialog').showModal();
}

// Click backdrop to close dialog smoothly
$('dialog').addEventListener('click', (event) => {
  if (event.target === $('dialog')) {
    $('dialog').close();
  }
});

async function finish() {
  if (running) return;
  const id = activeExam;
  const session = currentExam();
  const unanswered = examQuestions(id).length - Object.keys(session.results).length;
  if (unanswered && !confirm(t(`还有 ${unanswered} 道题未提交判题。现在交卷？`, `${unanswered} question(s) are unsubmitted. Finish the quiz now?`))) return;
  const review = await api('finish', {exam: id});
  session.finished = true;
  session.review = review;
  Object.entries(session.results).forEach(([key, result]) => updateRecord(questions[key], result));
  save();
  activeQuestion = '';
  render();
}

document.addEventListener('input', (event) => {
  if (!['editor', 'answer', 'stdin', 'use-stdin'].includes(event.target.id)) return;
  if (event.target.id === 'editor') updateNumbers();
  draft();
});

document.addEventListener('keydown', (event) => {
  if (event.target.id === 'editor' && event.key === 'Tab' && !event.shiftKey && !event.target.readOnly) {
    event.preventDefault();
    const editor = event.target;
    editor.setRangeText('    ', editor.selectionStart, editor.selectionEnd, 'end');
    updateNumbers();
    draft();
  }
  if ((event.metaKey || event.ctrlKey) && event.key === 'Enter' && panel) {
    const button = event.shiftKey ? document.querySelector('[data-grade]') : document.querySelector('[data-run]');
    if (button && !button.disabled) {
      event.preventDefault();
      button.click();
    }
  }
});

document.addEventListener('click', async (event) => {
  const button = event.target.closest('button, a[data-view]');
  if (!button) return;
  const {dataset} = button;
  try {
    if ('assignments' in dataset) {
      practiceFilter = '课后作业';
      return mode('practice');
    }
    if (dataset.view) {
      event.preventDefault();
      if (dataset.view === 'practice' && practiceFilter === '课后作业') practiceFilter = '全部';
      return mode(dataset.view);
    }
    if (dataset.week) return selectWeek(Number(dataset.week));
    if (dataset.lesson) {
      state.lesson[state.week] = dataset.lesson;
      save();
      return render();
    }
    if (dataset.lessonPage !== undefined || dataset.pageStep) {
      const index = dataset.lessonPage === undefined
        ? state.lessonPages[lesson().id] + Number(dataset.pageStep)
        : Number(dataset.lessonPage);
      updateLessonPage(index);
      if (dataset.pageStep && matchMedia('(max-width: 820px)').matches) {
        $('content').scrollIntoView({block: 'start'});
      }
      return;
    }
    if (dataset.example) {
      showLessonEditor(lesson(), dataset.example === 'variation');
      if (matchMedia('(max-width: 820px)').matches) $('workspace').scrollIntoView({block: 'start'});
      $('editor').focus({preventScroll: true});
      return;
    }
    if ('returnToLesson' in dataset) return $('content').scrollIntoView({block: 'start'});
    if ('toWorkspace' in dataset) return $('workspace').scrollIntoView({block: 'start'});
    if ('next' in dataset) {
      const index = week().lessons.indexOf(lesson());
      if (index === week().lessons.length - 1) return selectWeek(state.week + 1);
      state.lesson[state.week] = week().lessons[index + 1].id;
      save();
      return render();
    }
    if (dataset.filter) {
      practiceFilter = dataset.filter;
      (state.listPages ??= {})[listKey()] = 0;
      return render();
    }
    if (dataset.listPage !== undefined) {
      (state.listPages ??= {})[listKey()] = Number(dataset.listPage);
      if (matchMedia('(max-width: 820px)').matches) $('content').scrollIntoView({block: 'start'});
      return render();
    }
    if (dataset.errorQuestion) return openQuestion(dataset.errorQuestion, true);
    if (dataset.question) return openQuestion(dataset.question);
    if (dataset.exam) { view = 'exam'; activeQuestion = ''; activeExam = dataset.exam; return render(); }
    if ('backQuestion' in dataset) { activeQuestion = ''; return render(); }
    if ('start' in dataset || 'restart' in dataset) {
      if ('restart' in dataset && !confirm(t('开始新一轮会重置本轮草稿与成绩。继续？', 'A new attempt clears the drafts and scores for this attempt. Continue?'))) return;
      state.exams[activeExam] = {drafts: {}, results: {}, finished: false};
      examQuestions(activeExam).forEach((question) => feedback.delete(question.id));
      save();
      return openQuestion(examQuestions(activeExam)[0].id);
    }
    if ('finish' in dataset) {
      button.disabled = true;
      try { await finish(); } finally { button.disabled = false; }
      return;
    }
    if ('run' in dataset) return execute('run');
    if ('stop' in dataset) return activeExecution?.abort();
    if ('grade' in dataset) return execute('grade');
    if ('review' in dataset) return execute('review');
    if ('previousDraft' in dataset) {
      const archive = panel.question?.exam ? currentExam() : state;
      return dialog(t('旧函数草稿', 'Previous function draft'),
        '<pre>' + escape(archive.previousDrafts[panel.key].code) + '</pre>');
    }
    if (dataset.sampleInput !== undefined) {
      const input = $('stdin');
      input.value = panel.question.samples[Number(dataset.sampleInput)].stdin;
      $('use-stdin').checked = true;
      input.closest('details').open = true;
      input.focus();
      return draft();
    }
    if ('reset' in dataset) {
      $('editor').value = panel.code;
      updateNumbers();
      return draft();
    }
    if (dataset.hint !== undefined) {
      const id = activeQuestion;
      const level = Number(dataset.hint);
      const response = await api('hint', {id, level});
      hints.set(id, response);
      hintLevels.set(id, level);
      if (level >= 2) {
        state.records[id] = {...record(id), solutionAt: Date.now()};
        save();
      }
      if (id === activeQuestion && $('hint-content')) {
        document.querySelectorAll('#hint-panel [data-hint]').forEach((btn) => {
          btn.setAttribute('aria-pressed', String(Number(btn.dataset.hint) === level));
        });
        showHint(response);
      }
      return;
    }
    if (dataset.remediate) {
      const question = questions[dataset.remediate];
      const practiceSet = course.weeks[question.week - 1].practice;
      const candidates = practiceSet.filter((item) => related(question, item));
      const writing = candidates.filter((item) => ['独立编写', '调试', '综合补练'].includes(item.mode));
      const alternative = writing.find((item) => !record(item.id).attempts) || writing[0] || candidates[0];
      return openQuestion(alternative.id);
    }
    if (dataset.teacherSolution) {
      const response = await fetch(dataset.teacherSolution);
      if (!response.ok) throw new Error(t('无法读取老师原答案。', 'Unable to load the teacher’s solution.'));
      const source = await response.text();
      dialog(t('老师原答案', 'Teacher’s original solution'),
        `<iframe id="teacher-solution" sandbox title="${t('老师原答案', 'Teacher’s original solution')}"></iframe>`);
      $('teacher-solution').srcdoc = source;
      return;
    }
    if (dataset.source || dataset.notes) {
      const number = dataset.source || dataset.notes;
      const extension = dataset.notes ? '.md' : '.py';
      const response = await fetch('/source/week' + number + extension);
      if (!response.ok) throw new Error(t('暂时无法读取课程原始资料。', 'Unable to load the original course material.'));
      const title = dataset.notes ? t('详细讲义', 'Original notes') : t('课程原代码', 'Original code');
      return dialog(title + ' · Week ' + number, '<pre>' + escape(await response.text()) + '</pre>');
    }
    if (button.id === 'backup') {
      return dialog(t('学习进度备份', 'Back up learning progress'), `<p>${t('导出当前浏览器中的学习进度、代码草稿和错题。', 'Back up your progress, drafts, and review history.')}</p><div class="actions"><button class="primary" data-export>${t('导出 JSON', 'Export JSON')}</button><label>${t('导入备份', 'Import backup')} <input id="import" type="file" accept=".json,application/json"></label></div><p id="backup-status" role="status" class="caption"></p>`);
    }
    if ('export' in dataset) {
      const url = URL.createObjectURL(new Blob([JSON.stringify(state, null, 2)], {type: 'application/json'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = 'IS5312-progress.json';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      $('backup-status').textContent = t('已导出备份。', 'Backup exported.');
    }
  } catch (error) {
    if (panel) showFeedback({message: error.message, status: '操作失败', bad: true});
    else dialog(t('操作失败', 'Action failed'), '<p>' + escape(error.message) + '</p>');
  }
});

document.addEventListener('change', async (event) => {
  if (event.target.id === 'mobile-lesson') {
    state.lesson[state.week] = event.target.value;
    render();
    return;
  }
  if (event.target.id !== 'import' || !event.target.files[0]) return;
  try {
    const imported = JSON.parse(await event.target.files[0].text());
    if (imported.version !== 1 || !Number.isInteger(imported.week) || imported.week < 1 || imported.week > course.weeks.length ||
      !['lesson', 'visited', 'drafts', 'records', 'exams'].every((key) => imported[key] && typeof imported[key] === 'object')) {
      throw new Error(t('请选择从本工作台导出的 JSON 备份。', 'Choose a JSON backup exported by this learning lab.'));
    }
    if (!confirm(t('导入会覆盖当前浏览器的学习进度。继续？', 'Importing replaces the progress in this browser. Continue?'))) return;
    state = imported;
    practiceFilter = state.resume?.filter || '全部';
    feedback = new Map();
    hints = new Map();
    hintLevels = new Map();
    save();
    $('dialog').close();
    mode('study');
  } catch (error) { $('backup-status').textContent = error.message; }
});

render();
