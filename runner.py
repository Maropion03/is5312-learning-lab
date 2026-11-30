"""Execute Python snippets in a separate interpreter, with per-case input and files."""
from contextlib import redirect_stdout, redirect_stderr
import ast
from copy import deepcopy
from io import StringIO
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory
import base64
import builtins
import json
import os
import sys
import traceback

os.environ.setdefault('MPLBACKEND', 'Agg')


def execute(code, kind, args=(), files=None, artifacts=None, variables=None, input_callback=None, stdin=None):
    output = StringIO()
    diagnostics = StringIO()
    original_stdin = sys.stdin
    original_input = builtins.input
    original_directory = Path.cwd()
    namespace = {'__name__': '__main__'}
    actual_variables = deepcopy(variables or {})
    namespace.update(actual_variables)
    result = None
    changed = False
    error = ''
    with TemporaryDirectory(prefix='is5312-') as directory:
        try:
            os.chdir(directory)
            for name, content in (files or {}).items():
                Path(name).write_text(content, encoding='utf-8')
            text = stdin if stdin is not None else args[0] if kind == 'script' and args else ''
            sys.stdin = StringIO(text + '\n' if text or (kind == 'script' and args and not input_callback) else '')
            if input_callback:
                def interactive_input(prompt=''):
                    output.write(str(prompt))
                    line = sys.stdin.readline()
                    value = line.rstrip('\r\n') if line else input_callback(str(prompt), output.getvalue())
                    output.write(value + '\n')
                    return value
                builtins.input = interactive_input
            with redirect_stdout(output), redirect_stderr(diagnostics):
                exec(compile(code, 'workbench.py', 'exec'), namespace)
                if kind == 'function':
                    actual_args = deepcopy(args)
                    result = namespace['solve'](*actual_args)
                    changed = actual_args != args
                elif kind == 'program':
                    changed = actual_variables != variables
            chart = Path('chart.png')
            if artifacts is not None and chart.is_file():
                artifacts['chart'] = base64.b64encode(chart.read_bytes()).decode('ascii')
        except (Exception, SystemExit) as exc:
            frames = [frame for frame in traceback.extract_tb(exc.__traceback__) if frame.filename == 'workbench.py']
            locations = [f'第 {frame.lineno} 行 · {frame.name}' for frame in frames[-4:]]
            error = '\n'.join(locations + traceback.format_exception_only(type(exc), exc)).strip()
        finally:
            sys.stdin = original_stdin
            builtins.input = original_input
            os.chdir(original_directory)
    if kind != 'function':
        result = output.getvalue().rstrip('\n')
    return result, (output.getvalue() + diagnostics.getvalue())[:10000], error, changed


def serialize(value):
    if isinstance(value, tuple):
        return {'tuple': [serialize(item) for item in value]}
    if isinstance(value, list):
        return [serialize(item) for item in value]
    if isinstance(value, dict):
        return {'dict': [[serialize(key), serialize(item)] for key, item in value.items()]}
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if type(value).__module__.split('.')[0] == 'numpy' and getattr(value, 'ndim', None) == 0:
        return serialize(value.item())
    return {'type': type(value).__name__, 'repr': repr(value)[:1000]}


def equal(actual, expected):
    if isinstance(expected, bool) or isinstance(actual, bool):
        return type(actual) is type(expected) and actual == expected
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return actual == expected or (isinstance(actual, float) or isinstance(expected, float)) and isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9)
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(equal(a, b) for a, b in zip(actual, expected))
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or actual.keys() != expected.keys():
            return False
        if 'dict' in expected:
            left = {json.dumps(key, sort_keys=True): value for key, value in actual['dict']}
            right = {json.dumps(key, sort_keys=True): value for key, value in expected['dict']}
            return equal(left, right)
        return all(equal(actual[key], value) for key, value in expected.items())
    return actual == expected


def case_label(kind, args, variables=None):
    if kind == 'program':
        return '\n'.join(f'{name} = {value!r}' for name, value in variables.items())
    if kind == 'function':
        return 'solve(' + ', '.join(repr(value) for value in args) + ')'
    return args[0] if args else '无标准输入'

def output_matches(actual, case):
    if not case.get('literal_output'):
        return equal(serialize(actual), case.get('expected'))
    try:
        actual = serialize(ast.literal_eval(actual))
        expected = serialize(ast.literal_eval(case['expected']))
    except (ValueError, SyntaxError):
        return False
    return equal(actual, expected)


def run(payload, input_callback=None):
    results = []
    for case in payload['cases']:
        args = case['args']
        artifacts = {} if payload.get('include_chart') else None
        kind = payload['kind']
        variables = case.get('variables')
        legacy = kind == 'program' and payload.get('legacy_function')
        value, output, error, changed = execute(
            payload['code'], 'function' if legacy else kind, args, payload['files'], artifacts, variables, input_callback=input_callback,
            stdin=payload.get('stdin') if input_callback else None,
        )
        if legacy:
            value = str(value)
        if changed and payload['preserve']:
            error = ('程序修改了题目要求保留的原始数据。' if kind == 'program'
                     else '函数修改了输入。请返回新对象，并保留传入对象的内容。')
        results.append({
            'input': case_label(kind, args, variables),
            'output': output,
            'actual': repr(value)[:2000] if payload['kind'] == 'function' else str(value)[:2000],
            'expected': case.get('label', ''),
            'error': error,
            'passed': not error and output_matches(value, case),
            **(artifacts or {}),
        })
    return results


if __name__ == '__main__':
    if '--interactive' in sys.argv:
        transport = sys.stdin
        request = json.loads(transport.readline())

        def send(event):
            sys.__stdout__.write(json.dumps(event, ensure_ascii=False) + '\n')
            sys.__stdout__.flush()

        def request_input(prompt, output):
            send({'type': 'input', 'prompt': prompt, 'output': output})
            line = transport.readline()
            if not line:
                raise EOFError('Input cancelled')
            return json.loads(line)

        send({'type': 'result', 'result': run(request, request_input)[0]})
    else:
        request = json.load(sys.stdin)
        print(json.dumps(run(request), ensure_ascii=False))
