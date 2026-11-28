"""Build a self-contained static site with browser-based Python for Vercel."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
from urllib.request import urlopen

from assignment_materials import DOWNLOADS
from bank import LESSON_FILES, QUESTIONS
from localization import translate
from teacher_solutions import teacher_hint
from server import COURSE_PAYLOAD, ENGLISH_COURSE

ROOT = Path(__file__).resolve().parent
PYODIDE_VERSION = '314.0.8'
RUNTIME_URL = f'https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/'


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def download_runtime(directory):
    directory.mkdir(parents=True, exist_ok=True)
    lockfile = directory / 'pyodide-lock.json'
    if not lockfile.exists():
        with urlopen(RUNTIME_URL + lockfile.name, timeout=60) as response:
            lockfile.write_bytes(response.read())
    packages = json.loads(lockfile.read_text())['packages']
    needed = set()

    def include(name):
        if name in needed:
            return
        needed.add(name)
        for dependency in packages[name]['depends']:
            include(dependency)

    for name in ('numpy', 'pandas', 'matplotlib', 'scikit-learn'):
        include(name)
    assets = {name: None for name in ('pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip')}
    assets.update({packages[name]['file_name']: packages[name]['sha256'] for name in needed})

    def download(item):
        name, checksum = item
        destination = directory / name
        if destination.is_file() and (not checksum or hashlib.sha256(destination.read_bytes()).hexdigest() == checksum):
            return
        with urlopen(RUNTIME_URL + name, timeout=120) as response:
            data = response.read()
        if checksum and hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError(f'Runtime checksum mismatch: {name}')
        destination.write_bytes(data)

    with ThreadPoolExecutor(max_workers=6) as executor:
        list(executor.map(download, assets.items()))


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / 'web', output, dirs_exist_ok=True)
    index = output / 'index.html'
    index.write_text(index.read_text().replace('<head>', '<head>\n  <meta name="python-runtime" content="browser">'))
    for lang, data in (('zh', COURSE_PAYLOAD), ('en', ENGLISH_COURSE)):
        write_json(output / 'course' / f'{lang}.json', {**data, 'python': '3.14.2', 'runtime': 'browser'})
    questions = {}
    for identifier, question in QUESTIONS.items():
        questions[identifier] = {
            **question,
            'english_hints': [translate(question['hints'][0], 'en'), question['english_outline']],
        }
        if 'teacher_reference' in question:
            questions[identifier]['english_teacher_reference'] = teacher_hint(identifier, 'en')
    write_json(output / 'course/practice.json', {'questions': questions, 'lesson_files': LESSON_FILES})
    python = output / 'python'
    python.mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'runner.py', python / 'runner.py')
    shutil.copytree(ROOT / 'sources', output / 'source', dirs_exist_ok=True)
    for key, source in DOWNLOADS.items():
        destination = output / 'assignments' / key
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    download_runtime(output / 'runtime')
    write_json(output / 'vercel.json', {
        'version': 2,
        'cleanUrls': False,
        'headers': [
            {'source': '/course/:path*', 'headers': [{'key': 'Cache-Control', 'value': 'no-cache'}]},
            {'source': '/(.*).js', 'headers': [{'key': 'Cache-Control', 'value': 'no-cache'}]},
        ],
    })
    print(f'Built {len(COURSE_PAYLOAD["weeks"])} weeks, {len(QUESTIONS)} questions and {len(DOWNLOADS)} resources in {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / '.vercel-dist')
    args = parser.parse_args()
    build(args.output.resolve())
