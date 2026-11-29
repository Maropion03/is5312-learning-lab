import {t} from './i18n.js';

let practicePromise;

async function fetchJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(t('无法加载课程数据。', 'Unable to load the course data.'));
  return response.json();
}

function execute(request) {
  return new Promise((resolve) => {
    const worker = new Worker(new URL('./python-worker.js', import.meta.url), {type: 'module'});
    const finish = (results) => {
      clearTimeout(timer);
      worker.terminate();
      resolve(results);
    };
    const failure = (error) => finish([{passed: false, error}]);
    let timer = setTimeout(() => failure(t('浏览器 Python 加载超时，请重试。', 'Browser Python took too long to load. Try again.')), 60_000);
    worker.onmessage = ({data}) => {
      if (data.ready) {
        clearTimeout(timer);
        timer = setTimeout(() => failure(t('运行超过 5 秒，请检查循环或递归。', 'Execution exceeded 5 seconds. Check your loops or recursion.')), 5000);
      } else if (data.error) {
        failure(data.error);
      } else {
        finish(data.results);
      }
    };
    worker.onerror = () => failure(t('无法启动浏览器 Python。', 'Unable to start browser Python.'));
    worker.postMessage(request);
  });
}

function localizeResult(result, language) {
  if (language !== 'en' || !result.error) return result;
  const error = result.error
    .replace(/^第 (\d+) 行 · /gm, 'Line $1 · ')
    .replace('函数修改了输入。请返回新对象，并保留传入对象的内容。', 'Your function changed the input. Return a new object and leave the input intact.');
  return {...result, error: error.replace('程序修改了题目要求保留的原始数据。', 'Your program changed data that the question asks you to preserve.')};
}

export async function browserApi(action, data, language) {
  if (action === 'course') return fetchJson('/course/' + language + '.json');
  practicePromise ??= fetchJson('/course/practice.json').catch((error) => {
    practicePromise = undefined;
    throw error;
  });
  const {questions, lesson_files: lessonFiles} = await practicePromise;
  const question = questions[data.id];
  const hints = (item) => language === 'en' ? item.english_hints : item.hints;
  if (action === 'finish') {
    return Object.fromEntries(Object.entries(questions)
      .filter(([, item]) => item.exam === data.exam)
      .map(([id, item]) => [id, {solution: item.solution, explanation: hints(item)[0]}]));
  }
  if (action === 'hint') {
    if (!question || question.exam) throw new Error(t('交卷后可以查看解析。', 'Solutions are available after submission.'));
    if (question.mode === '课后作业' && data.level === 2) {
      return language === 'en' ? question.english_teacher_reference : question.teacher_reference;
    }
    if (question.mode === '课后作业' && data.level === 3) return {text: question.solution};
    return {text: [...hints(question), question.solution][data.level]};
  }
  if (action === 'run') {
    if (!question) {
      const [result] = await execute({
        code: data.code, kind: 'script', cases: [{args: [data.input ?? '']}],
        files: lessonFiles[data.lesson_id] ?? {}, include_chart: true,
      });
      return localizeResult(result, language);
    }
    if (question.mode === '预测输出') throw new Error(t('请先提交预测结果。', 'Submit your predicted output first.'));
    let sample = question.cases[0];
    if (question.kind === 'script' && data.input !== question.input) {
      sample = question.cases.slice(0, question.samples.length).find((item) => item.args[0] === data.input)
        ?? {args: [data.input]};
    }
    const [result] = await execute({
      code: data.code, kind: question.kind, cases: [sample], preserve: question.preserve,
      files: question.mode === '调试' ? question.all_files : question.files, include_chart: true,
    });
    return localizeResult(result, language);
  }

  const {cases, kind, preserve, all_files: files} = question;
  let results;
  if (question.mode === '预测输出') {
    const answer = data.answer.replace(/\r\n/g, '\n').replace(/\n+$/, '');
    results = [{
      passed: answer === cases[0].expected,
      input: t('预测输出', 'Predicted output'),
      actual: answer, expected: cases[0].label, error: '',
    }];
  } else {
    results = await execute({code: data.code, kind, cases, files, preserve, legacy_function: !!data.legacy_function});
  }
  const index = results.findIndex((result) => !result.passed);
  let failure = index < 0 ? null : {number: index + 1, ...localizeResult(results[index], language)};
  if (failure && question.exam && !data.review) failure = {error: failure.error};
  return {passed: results.filter((result) => result.passed).length, total: cases.length, failure};
}
