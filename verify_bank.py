"""Verify every reference and that incomplete/debug starter code needs editing."""
import ast
from assignment_materials import DOWNLOADS, EXAMPLE_DOWNLOADS
from bank import COURSE, LAB_SAMPLE, LESSON_FILES, MOCK_EXAM, QUESTIONS
from lesson_notes import NOTES
from localization import localize
from runner import execute, run
import builtins
from teacher_solutions import REFERENCES, teacher_hint

assert len(COURSE) == 12 and len(MOCK_EXAM) == 9 and len(QUESTIONS) == 468
assert len(LAB_SAMPLE) == 20 and all(q['exam'] == 'lab-sample' for q in LAB_SAMPLE)
assert len(NOTES) == 72
assignments = {identifier: question for identifier, question in QUESTIONS.items() if question['mode'] == '课后作业'}
assert set(assignments) == set(REFERENCES)
for identifier, question in assignments.items():
    assert question['teacher_reference'] == REFERENCES[identifier]
    original_code = [section['text'] for section in REFERENCES[identifier]['sections']]
    assert [section['text'] for section in teacher_hint(identifier, 'en')['sections']] == original_code
discount_original = REFERENCES['w3-assignment-ex1']['sections'][0]['text']
assert 'original_price=float(input(' in discount_original
assert "if discount_code=='yes':" in discount_original
assert '    if discounted_price<5:' in discount_original
assert 'print(f"Discounted price is' in discount_original
assert 'def solve' not in discount_original
assert QUESTIONS['w3-assignment-ex1']['kind'] == 'script'
assert QUESTIONS['w3-assignment-ex1']['solution'] == discount_original
assert [len(week['assignments']) for week in COURSE] == [0, 2, 6, 2, 5, 1, 2, 4, 2, 4, 5, 2]
for week in COURSE:
    assert len(week['lessons']) == 6
    assert len(week['practice']) == (24 if week['week'] == 12 else 28) and len(week['exam']) == 6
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
    if question['week'] <= 4:
        assert question['kind'] != 'function', question['id']
        for field in ('starter', 'solution'):
            assert not any(isinstance(node, (ast.FunctionDef, ast.Return))
                           for node in ast.walk(ast.parse(question[field]))), question['id']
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
    'w12-assignment-q2': '65',
    'lab-sample-q2.1': '[5, 10]',
    'lab-sample-q4.7': "['Pikacu', 'Droganite', 'Lucoria', 'None', 'Pikacu']",
}
for question, expected in known_values.items():
    assert QUESTIONS[question]['cases'][0]['label'] == expected

first_practice = QUESTIONS['w1-1-write']
assert [(sample['stdin'], sample['expected']) for sample in first_practice['samples']] == [
    ('Ada\n7', 'Ada | 7'), ('李同学\n0', '李同学 | 0'),
]
assert len(first_practice['cases']) == 3
assert QUESTIONS['w11-assignment-q1a']['cases'][1]['label'] == "{'Aces': 750.0, 'Bears': 300.0}"
assert QUESTIONS['w11-assignment-q2a']['cases'][1]['label'] == '[2, 1, 1]'
assert QUESTIONS['lab-sample-q3.2']['cases'][1]['label'] == "['North']"
assert QUESTIONS['lab-sample-q4.9']['cases'][1]['label'] == '[24]'
assert localize(LAB_SAMPLE, 'en')[0]['title'] == 'Q1.1 · NewsArticle and publication decision'
gdp_lesson = COURSE[10]['lessons'][-1]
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
days = QUESTIONS['w1-3-write']
payload = dict(kind='program', cases=days['cases'], files={}, preserve=False)
assert not all(item['passed'] for item in run({**payload, 'code': 'print([2, 2])'}))
assert all(item['passed'] for item in run({**payload, 'code': 'print([days // 7, days % 7])'}))
assert all(item['passed'] for item in run({**payload, 'code': 'def solve(days):\n    return [days // 7, days % 7]', 'legacy_function': True}))
assert QUESTIONS['w2-3-write']['kind'] == 'program'
assert not run(dict(code='print(name + " " + str(amount))', kind='program', cases=QUESTIONS['w2-3-write']['cases'], files={}, preserve=False))[0]['passed']

file_question = QUESTIONS['w4-5-write']
sample_file, = file_question['data_files']
assert sample_file['name'] == 'names.txt' and not sample_file['original']
assert EXAMPLE_DOWNLOADS[sample_file['url'].removeprefix('/assignments/')] == file_question['files']['names.txt']
assert all('blank.txt' not in key for key in EXAMPLE_DOWNLOADS if '/w4-5-write/' in key)

if 'lab-sample/Pokenom.csv' in DOWNLOADS:
    original, = QUESTIONS['lab-sample-q4.1']['data_files']
    assert original['original'] and original['url'] == '/assignments/lab-sample/Pokenom.csv'
    assert original['truncated'] and len(original['preview'].splitlines()) == 6

print(f'{len(QUESTIONS)} 道题，{total} 组参考用例，检查通过。')
