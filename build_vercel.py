"""Export the workbench and its browser Python runtime as a Vercel static site."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent
PYODIDE_VERSION = '314.0.8'
PYODIDE_URL = f'https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/'
PYODIDE_CACHE = ROOT / '.vercel' / 'pyodide' / PYODIDE_VERSION
CORE_FILES = ('pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip')


def download_runtime_file(name, url=None):
    destination = PYODIDE_CACHE / name
    if not destination.is_file():
        temporary = destination.with_suffix(destination.suffix + '.part')
        with urlopen(url or PYODIDE_URL + name, timeout=60) as response, temporary.open('wb') as target:
            shutil.copyfileobj(response, target)
        temporary.replace(destination)
    return destination


def write_runtime(target):
    PYODIDE_CACHE.mkdir(parents=True, exist_ok=True)
    lock_path = download_runtime_file('pyodide-lock.json')
    lock = json.loads(lock_path.read_text(encoding='utf-8'))
    packages = lock['packages']
    required = set()

    def include(name):
        if name not in required:
            required.add(name)
            for dependency in packages[name]['depends']:
                include(dependency)

    for package in ('numpy', 'pandas', 'matplotlib', 'scikit-learn'):
        include(package)
    filenames = [*CORE_FILES, *(packages[name]['file_name'] for name in sorted(required))]
    target.mkdir()
    shutil.copy2(lock_path, target)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for path in pool.map(download_runtime_file, filenames):
            shutil.copy2(path, target)
    python_version = lock['info']['python']
    pyodide_source = f'https://github.com/pyodide/pyodide/tree/{PYODIDE_VERSION}'
    python_source = f'https://github.com/python/cpython/tree/v{python_version}'
    for name, url in (
        ('LICENSE-Pyodide.txt', f'https://raw.githubusercontent.com/pyodide/pyodide/{PYODIDE_VERSION}/LICENSE'),
        ('LICENSE-CPython.txt', f'https://raw.githubusercontent.com/python/cpython/v{python_version}/LICENSE'),
    ):
        shutil.copy2(download_runtime_file(name, url), target)
    (target / 'SOURCE.txt').write_text(
        f'Pyodide {PYODIDE_VERSION}\n{pyodide_source}\n\nCPython {python_version}\n{python_source}\n',
        encoding='utf-8',
    )
    return python_version


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def write_course(static, python_version):
    from assignment_materials import DOWNLOADS, EXAMPLE_DOWNLOADS, SAMPLE_FILES
    from bank import COURSE, LAB_SAMPLE, LESSON_FILES, MOCK_EXAM, QUESTIONS
    from localization import translate, localize
    from teacher_solutions import teacher_hint

    for key, source in DOWNLOADS.items():
        target = static / 'assignments' / key
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    for key, contents in EXAMPLE_DOWNLOADS.items():
        target = static / 'assignments' / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(contents.encode('utf-8'))

    directory = static / 'course'
    directory.mkdir()
    for language in ('zh', 'en'):
        course = {
            'weeks': COURSE, 'mock': MOCK_EXAM, 'lab_sample': LAB_SAMPLE, 'lab_sample_files': SAMPLE_FILES,
            'python': python_version, 'runtime': 'browser',
        }
        write_json(directory / f'{language}.json', localize(course, language))
    grading = {}
    for identifier, question in QUESTIONS.items():
        grading[identifier] = {key: question[key] for key in (
            'kind', 'mode', 'exam', 'input', 'samples', 'cases', 'all_files',
            'files', 'preserve', 'hints', 'solution',
        )}
        grading[identifier]['english_hints'] = [
            translate(question['hints'][0], 'en'), question['english_outline'],
        ]
        if 'teacher_reference' in question:
            grading[identifier]['teacher_reference'] = question['teacher_reference']
            grading[identifier]['english_teacher_reference'] = teacher_hint(identifier, 'en')
    write_json(directory / 'practice.json', {'questions': grading, 'lesson_files': LESSON_FILES})


def build():
    output = ROOT / '.vercel' / 'output'
    static = output / 'static'
    if output.exists():
        shutil.rmtree(output)
    shutil.copytree(ROOT / 'web', static)
    python_version = write_runtime(static / 'runtime')
    write_course(static, python_version)
    (static / 'python').mkdir()
    shutil.copy2(ROOT / 'runner.py', static / 'python')
    source = static / 'source'
    source.mkdir()
    for week in range(1, 8):
        for extension in ('md', 'py'):
            shutil.copy2(ROOT / 'sources' / f'week{week}.{extension}', source)
    index = static / 'index.html'
    markup = index.read_text(encoding='utf-8')
    index.write_text(
        markup.replace('<head>', '<head>\n  <meta name="python-runtime" content="browser">', 1),
        encoding='utf-8',
    )
    write_json(output / 'config.json', {
        'version': 3,
        'routes': [{
            'src': '/(.*)',
            'headers': {
                'Cross-Origin-Opener-Policy': 'same-origin',
                'Cross-Origin-Embedder-Policy': 'require-corp',
            },
            'continue': True,
        }, {'handle': 'filesystem'}],
    })
    print(f'Vercel build ready in {output}')


if __name__ == '__main__':
    build()
