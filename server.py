"""Run the IS5312 workbench on a loopback HTTP port."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import parse_qs, quote, unquote, urlsplit

from interactive_run import InteractiveRun, RUNS
from assignment_materials import DOWNLOADS, EXAMPLE_DOWNLOADS, SAMPLE_FILES
from bank import COURSE, LAB_SAMPLE, LESSON_FILES, MOCK_EXAM, QUESTIONS
from localization import localize, translate
from teacher_solutions import teacher_hint

ROOT = Path(__file__).resolve().parent
COURSE_PAYLOAD = {'weeks': COURSE, 'mock': MOCK_EXAM, 'lab_sample': LAB_SAMPLE, 'lab_sample_files': SAMPLE_FILES}
ENGLISH_COURSE = localize(COURSE_PAYLOAD, 'en')


def run_python(code, kind, cases, files, preserve=False, *, include_chart=False, legacy_function=False):
    payload = dict(code=code, kind=kind, cases=cases, files=files, preserve=preserve,
                   include_chart=include_chart, legacy_function=legacy_function)
    try:
        result = subprocess.run(
            [sys.executable, '-I', str(ROOT / 'runner.py')],
            input=json.dumps(payload, ensure_ascii=False), capture_output=True,
            text=True, encoding='utf-8', timeout=5,
        )
    except subprocess.TimeoutExpired:
        return [dict(passed=False, error='运行超过 5 秒。检查循环终止条件或递归基例。')]
    if result.returncode or not result.stdout:
        return [dict(passed=False, error=result.stderr.strip()[-1500:] or 'Python 进程提前退出。')]
    return json.loads(result.stdout)


class Handler(SimpleHTTPRequestHandler):
    def stream_run(self, request, question):
        if question and question['mode'] == '预测输出':
            return self.reply({'error': '请先提交预测结果。'}, 400)
        stdin = request['input'] if request.get('useStdin') else ''
        cases = question['cases'][:1] if question else [{'args': [stdin]}]
        kind = question['kind'] if question else 'script'
        files = question['files'] if question else LESSON_FILES.get(request.get('lesson_id'), {})
        if question and question['mode'] == '调试':
            files = question['all_files']
        payload = dict(
            code=request['code'], kind=kind, cases=cases, files=files, stdin=stdin,
            preserve=question['preserve'] if question else False, include_chart=True,
        )
        execution = InteractiveRun(payload)
        token = request['run_id']
        RUNS[token] = execution
        self.send_response(200)
        self.send_header('Content-Type', 'application/x-ndjson; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.close_connection = True
        try:
            for event in execution.events():
                if event['type'] == 'result':
                    event['result'] = localize(event['result'], self.language())
                self.wfile.write((json.dumps(event, ensure_ascii=False) + '\n').encode())
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            RUNS.pop(token, None)
            execution.close()

    def language(self):
        return parse_qs(urlsplit(self.path).query).get('lang', ['zh'])[0]

    def reply(self, value, status=200):
        data = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/api/course':
            course = ENGLISH_COURSE if self.language() == 'en' else COURSE_PAYLOAD
            return self.reply({**course, 'python': sys.version.split()[0]})
        if path.startswith('/assignments/'):
            key = unquote(path.removeprefix('/assignments/'))
            source = DOWNLOADS.get(key)
            if key in EXAMPLE_DOWNLOADS:
                data = EXAMPLE_DOWNLOADS[key].encode('utf-8')
            elif source is not None and source.is_file():
                data = source.read_bytes()
            else:
                return self.send_error(404)
            filename = key.rsplit('/', 1)[-1]
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + quote(filename))
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if path.startswith('/source/'):
            name = path.removeprefix('/source/')
            if name not in {f'week{week}.{extension}' for week in range(1, 8) for extension in ('py', 'md')}:
                return self.send_error(404)
            data = (ROOT / 'sources' / name).read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        return super().do_GET()

    def do_POST(self):
        lang = self.language()
        host = self.headers.get('Host')
        origin = self.headers.get('Origin')
        if self.headers.get_content_type() != 'application/json' or (origin and origin != f'http://{host}') or host not in self.server.allowed_hosts:
            return self.reply({'error': translate('请从本地学习网页发起请求。', lang)}, 403)
        action = urlsplit(self.path).path.removeprefix('/api/')
        if action not in {'run', 'grade', 'hint', 'finish', 'run-interactive', 'input', 'stop'}:
            return self.send_error(404)
        request = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        question = QUESTIONS.get(request.get('id'))
        if action == 'run-interactive':
            return self.stream_run(request, question)
        if action in {'input', 'stop'}:
            execution = RUNS.get(request['run_id'])
            if execution is None:
                return self.reply({'error': '本次运行已结束，请重新运行。'}, 410)
            if action == 'stop':
                execution.close()
            else:
                try:
                    execution.answer(request['value'])
                except (BrokenPipeError, ValueError):
                    return self.reply({'error': '本次运行已结束，请重新运行。'}, 410)
            return self.reply({'ok': True})
        if action == 'finish':
            exam_id = request['exam']
            questions = [item for item in QUESTIONS.values() if item['exam'] and item['exam'] == exam_id]
            return self.reply({item['id']: {'solution': item['solution'], 'explanation': translate(item['hints'][0], lang)} for item in questions})
        if action == 'hint':
            if not question or question['exam']:
                return self.reply({'error': translate('周测和模拟交卷后查看解析。', lang)}, 403)
            level = request['level']
            if question['mode'] == '课后作业' and level == 2:
                return self.reply(teacher_hint(question['id'], lang))
            if question['mode'] == '课后作业' and level == 3:
                return self.reply({'text': question['solution']})
            approach, steps = question['hints']
            if lang == 'en':
                approach, steps = translate(approach, lang), question['english_outline']
            return self.reply({'text': [approach, steps, question['solution']][level]})
        if action == 'run':
            if not question:
                files = LESSON_FILES.get(request.get('lesson_id'), {})
                results = run_python(request['code'], 'script', [{'args': [request.get('input', '')]}], files, include_chart=True)
            elif question['mode'] == '预测输出':
                return self.reply({'error': translate('先提交你预测的结果，再验证。', lang)}, 400)
            else:
                cases = question['cases'][:1]
                stdin = request.get('input', question['input'])
                if question['kind'] == 'script' and stdin != question['input']:
                    cases = next(([case] for case in question['cases'][:len(question['samples'])]
                                  if case['args'] and case['args'][0] == stdin),
                                 [{'args': [stdin]}])
                files = question['all_files'] if question['mode'] == '调试' else question['files']
                results = run_python(request['code'], question['kind'], cases, files, question['preserve'], include_chart=True)
            return self.reply(localize(results[0], lang))
        if not question:
            return self.reply({'error': translate('题目不存在。', lang)}, 404)
        cases = question['cases']
        if question['mode'] == '预测输出':
            guess = request['answer'].replace('\r\n', '\n').rstrip('\n')
            results = [dict(passed=guess == cases[0]['expected'], input='预测输出', actual=guess, expected=cases[0]['label'], error='')]
        else:
            results = run_python(
                request['code'], question['kind'], cases, question['all_files'], question['preserve'],
                legacy_function=bool(request.get('legacy_function')),
            )
        passed = sum(item['passed'] for item in results)
        failure = next(({'number': index, **item} for index, item in enumerate(results, 1) if not item['passed']), None)
        if question['exam'] and not request.get('review') and failure:
            failure = {'error': failure['error']}
        return self.reply({'passed': passed, 'total': len(cases), 'failure': localize(failure, lang)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8531)
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(Handler, directory=ROOT / 'web'))
    server.allowed_hosts = {f'{host}:{args.port}' for host in ('127.0.0.1', 'localhost')}
    print(f'IS5312 学习工作台  http://127.0.0.1:{args.port}', flush=True)
    server.serve_forever()
