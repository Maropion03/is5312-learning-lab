"""Verify every reference and that incomplete/debug starter code needs editing."""
from bank import COURSE, LESSON_FILES, MOCK_EXAM, QUESTIONS
from assignment_materials import DOWNLOADS
from lesson_notes import NOTES
from runner import execute, run
import builtins

assert len(COURSE) == 11 and len(MOCK_EXAM) == 9 and len(QUESTIONS) == 416
assert len(NOTES) == 66
assert [len(week['assignments']) for week in COURSE] == [0, 2, 6, 2, 5, 1, 2, 4, 2, 4, 5]
for week in COURSE[1:]:
    assert any(file['label'] in {'参考解答', '作业反馈'} for file in week['assignment_files']), week['week']
assert all(path.is_file() for path in DOWNLOADS.values())
for week in COURSE:
    assert len(week['lessons']) == 6
    assert len(week['practice']) == 28 and len(week['exam']) == 6
    assert sum(question['core'] for question in week['practice'] + week['exam']) == 14
    for lesson in week['lessons']:
        source = lesson['code'].splitlines()
        covered = set()
        for step in lesson['trace']:
            first, _, last = step['lines'].partition('–')
            start, stop = int(first), int(last or first)
            assert 1 <= start <= stop <= len(source), (lesson['id'], step['lines'])
            covered.update(range(start, stop + 1))
        assert all(index in covered for index, line in enumerate(source, 1) if line.strip()), lesson['id']
        assert lesson['output'] != lesson['experiment']['output'], lesson['id']

total = 0
for question in QUESTIONS.values():
    spec = dict(
        code=question['solution'], kind=question['kind'], cases=question['cases'],
        files=question['all_files'], preserve=question['preserve'],
    )
    results = run(spec)
    total += len(results)
    assert all(result['passed'] for result in results), (question['id'], results)
    if question['mode'] in ('调试', '补全'):
        spec['code'] = question['starter']
        assert not all(result['passed'] for result in run(spec)), question['id']

known_values = {
    'w1-3-exam': '[1, 1, 1]',
    'w4-6-exam': "['Chan, Ada', 'Wu']",
    'w8-4-exam': '[100, 101, 102]',
    'w9-3-exam': '[[10, 20], [60, 80]]',
    'w10-1-exam': '[0, 1, 4]',
    'w10-3-write': '[2, 12]',
    'w10-6-write': "{'A': [19.0, 19.0, 19.0], 'B': [20.0, 18.0, 22.0]}",
    'w2-assignment-q2': '[387880.28, 0.4]',
    'w8-assignment-q2': '[10, 1512, 693, 8]',
    'w10-assignment-q1': '[[0, 0, 0, 0, 1], [0, 0, 1, 0, 0], [0, 0, 0, 1, 0], [0, 0, 1, 0, 0], [0, 1, 0, 0, 0], [1, 0, 0, 0, 0]]',
}
for question, expected in known_values.items():
    assert QUESTIONS[question]['cases'][0]['label'] == expected

first_practice = QUESTIONS['w1-1-write']
assert [(sample['stdin'], sample['expected']) for sample in first_practice['samples']] == [
    ('Ada\n7', 'Ada | 7'), ('李同学\n0', '李同学 | 0'),
]
assert len(first_practice['cases']) == 3
assert QUESTIONS['w11-assignment-q1a']['cases'][1]['expected'] == {'dict': [['Aces', 750.0], ['Bears', 300.0]]}
assert QUESTIONS['w11-assignment-q2a']['cases'][1]['expected'] == [2, 1, 1]
gdp_lesson = COURSE[-1]['lessons'][-1]
chart_run = run(dict(code=gdp_lesson['code'], kind='script', cases=[{'args': []}],
                     files=LESSON_FILES[gdp_lesson['id']], preserve=False, include_chart=True))[0]
assert not chart_run['error'] and chart_run['chart'].startswith('iVBORw0KGgo')
script_run = run(dict(
    code='import sys\nprint("diagnostic", file=sys.stderr)\nprint("answer")',
    kind='script', cases=[{'args': [], 'expected': 'answer'}], files={}, preserve=False,
))[0]
assert script_run['passed'] and 'diagnostic' in script_run['output']
saved_input = builtins.input
prompts = []
answers = iter(['李同学', ''])
def supply_input(prompt, transcript):
    prompts.append((prompt, transcript))
    return next(answers)
_, transcript, error, _ = execute(
    'name = input("Name: ")\nnote = input("Note: ")\nprint(name, repr(note))',
    'script', args=[''], input_callback=supply_input,
)
assert not error and len(prompts) == 2
assert prompts[1][1] == 'Name: 李同学\nNote: '
assert "李同学 ''" in transcript
assert builtins.input is saved_input
print(f'{len(QUESTIONS)} 道题，{total} 组参考用例，检查通过。')
