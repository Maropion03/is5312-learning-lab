"""Expose the course handouts already stored on this computer."""
import os
from pathlib import Path
from urllib.parse import quote

from curriculum import WEEKS

ROOT = Path(os.environ.get('IS5312_ASSIGNMENT_DIR', Path.home() / '分类/下载杂项')).expanduser()
BUNDLED_ROOT = Path(__file__).parent / 'materials/assignments'
MATERIALS = {}
DOWNLOADS = {}
EXAMPLE_DOWNLOADS = {}

ROOT_FILES = {11: (
    'data.csv', 'GDP.csv', 'nba.csv', 'IS5312 week 11_Le.pptx', 'IS5312 week 11.pptx',
    'IS5312 week 11.ipynb', 'Week 11 Assignment solution.html', 'Week 11 Assignment.docx',
), 12: (
    'IS5312 Week 12.pptx', 'IS5312 week12.ipynb', 'Week 12 Assignment.docx',
    'Week 12 Assignment Solution.html', 'HR_Analytics.csv', 'housing.csv', 'movie.csv',
)}

for week in range(1, len(WEEKS) + 1):
    folder = ROOT / f'week{week}'
    bundled = BUNDLED_ROOT / str(week)
    paths = {path.name: path for path in bundled.iterdir()} if bundled.is_dir() else {}
    if folder.is_dir():
        paths.update({path.name: path for path in folder.iterdir()})
    for name in ROOT_FILES.get(week, ()):
        if (ROOT / name).is_file() and not (folder / name).is_file():
            paths[name] = ROOT / name
    materials = []
    for path in sorted(paths.values(), key=lambda item: item.name.casefold()):
        if path.name.startswith(('.', '~$')) or not path.is_file():
            continue
        suffix = path.suffix.lower()
        label = {
            '.docx': '作业原题', '.html': '参考解答', '.pptx': '作业反馈',
            '.ipynb': '练习 Notebook', '.csv': '数据文件', '.txt': '数据文件',
        }.get(suffix)
        if path.name in ROOT_FILES.get(week, ()):
            label = {'.pptx': '课程课件', '.ipynb': '课堂 Notebook'}.get(suffix, label)
        if not label:
            continue
        key = f'{week}/{path.name}'
        DOWNLOADS[key] = path
        materials.append(dict(name=path.name, label=label, url='/assignments/' + quote(key)))
    MATERIALS[week] = materials

SAMPLE_FILES = []
for name, label in (
    ('IS5312_Final_Lab_Test_Sample_Questions.pdf', '样卷原题'),
    ('CityAQIData.txt', '数据文件'),
    ('Pokenom.csv', '数据文件'),
):
    candidates = [ROOT / name, BUNDLED_ROOT / 'lab-sample' / name]
    if name.endswith('.pdf'):
        candidates.extend(sorted(ROOT.glob('IS5312_Final_Lab_Test_Sample_Questions (*).pdf')))
        candidates.extend(sorted((BUNDLED_ROOT / 'lab-sample').glob('IS5312_Final_Lab_Test_Sample_Questions (*).pdf')))
    source = next((path for path in candidates if path.is_file()), None)
    if source:
        key = f'lab-sample/{source.name}'
        DOWNLOADS[key] = source
        SAMPLE_FILES.append(dict(name=source.name, label=label, url='/assignments/' + quote(key)))

SELF_CHECK = {
    4: [{
        'title': 'Q1.1 随机抽样',
        'text': '用循环从 1–50 随机抽取 15 个互不重复的整数，最后升序显示。运行数次，每次核对长度、范围、唯一性与排序。随机结果可以不同。',
    }],
    11: [{
        'title': '课件绘图实操',
        'text': '在「GDP 多图对比」示例上练习用相同年份画 Asia、Korea、China 三条折线。保存为 chart.png 后运行，逐项核对曲线、图例、标题和坐标轴。',
    }],
}

if '12/movie.csv' not in DOWNLOADS:
    SELF_CHECK[12] = [{
        'title': '电影评分题数据',
        'text': '原作业引用 movie.csv，当前网页练习提供小型示例数据。',
    }]


def describe_datasets(identifier, group, files):
    """Expose the data for a lesson or public case, using original bytes when available."""
    datasets = []
    for name, contents in files.items():
        key = f'{group}/{name}'
        source = DOWNLOADS.get(key)
        original = source is not None and source.read_text(encoding='utf-8-sig') == contents
        if not original:
            key = f'examples/{identifier}/{name}'
            EXAMPLE_DOWNLOADS[key] = contents
        lines = contents.splitlines()
        datasets.append({
            'name': name,
            'url': '/assignments/' + quote(key),
            'original': original,
            'preview': '\n'.join(lines[:6]),
            'truncated': len(lines) > 6,
        })
    return datasets
