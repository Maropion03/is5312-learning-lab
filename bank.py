"""Build the public course map and private answer bank from authored exercises."""
import ast

from assignment_exercises import EXERCISES
from assignment_materials import MATERIALS, SELF_CHECK, describe_datasets
from curriculum import EXTRAS, MOCK, PPT_SOURCES, TOPICS, WEEKS
from lesson_notes import NOTES
from runner import case_label, execute, serialize
from teacher_solutions import REFERENCES
from program_text import program_prompt
import weeks_1_3
import weeks_4_6
import weeks_7_9
import week_10
import week_11
import week_12
from lab_sample import EXERCISES as SAMPLE_EXERCISES

QUESTIONS = {}
COURSE = []
LESSON_FILES = {
    'w11-5': {'data.csv': week_11.DATA_FILES['data.csv']},
    'w11-6': {'GDP.csv': week_11.GDP_FILES['GDP.csv']},
    **week_12.LESSON_FILES,
}

def program_variables(parameters, args):
    variables = {}
    for index, parameter in enumerate(parameters.split(',')):
        name, _, default = parameter.strip().partition('=')
        variables[name.strip()] = args[index] if index < len(args) else ast.literal_eval(default)
    return variables


def prepare(spec):
    cases = []
    for args in spec['cases']:
        variables = program_variables(spec['parameters'], args) if spec['kind'] == 'program' else None
        value, _, error, _ = execute(spec['code'], spec['kind'], args, spec['files'], variables=variables)
        if error:
            raise ValueError(f"{spec['prompt']}: {case_label(spec['kind'], args, variables)}\n{error}")
        cases.append({
            'args': args,
            'expected': serialize(value),
            'label': repr(value) if spec['kind'] == 'function' else value,
            **({'variables': variables, 'literal_output': spec['literal_output']} if variables is not None else {}),
        })
    return cases


def outline(spec, language='zh'):
    nodes = list(ast.walk(ast.parse(spec['code'])))
    calls = list(dict.fromkeys(ast.unparse(node.func) for node in nodes if isinstance(node, ast.Call)))
    structures = [en if language == 'en' else zh for cls, zh, en in [
        (ast.ClassDef, '定义类并初始化对象', 'Define the class and initialize its objects'),
        (ast.While, '维护循环状态', 'Update the loop state'),
        (ast.For, '逐项遍历', 'Process each item'),
        (ast.If, '检查分支及边界', 'Check branches and boundary cases'),
        (ast.Try, '处理可能出现的异常', 'Handle expected exceptions'),
        (ast.With, '打开数据文件', 'Open the data file'),
        (ast.ListComp, '筛选或转换序列', 'Filter or transform the sequence'),
    ] if any(isinstance(node, cls) for node in nodes)]
    if calls:
        structures.append(('Useful calls: ' + ', '.join(calls[:5])) if language == 'en'
                          else '可参考的调用：' + '、'.join(calls[:5]))
    if language == 'en':
        return ' → '.join(structures) or 'Work through the sample by hand, then turn the calculation into an expression.'
    return ' → '.join(structures) or '拆开算式，先用样例手算各个中间值，再写成表达式。'


def build_lesson(identifier, week, title, guide, demo):
    note = NOTES[identifier]
    before, after = note['edit']
    assert demo.count(before) == 1, identifier
    variation = demo.replace(before, after, 1)
    lines = demo.splitlines()
    trace = []
    for label, explanation in note['steps']:
        first, _, last = label.partition('–')
        trace.append({
            'lines': label,
            'code': '\n'.join(lines[int(first) - 1:int(last or first)]),
            'explanation': explanation,
        })
    files = LESSON_FILES.get(identifier, {})
    output, _, error, _ = execute(demo, 'script', files=files)
    varied_output, _, varied_error, _ = execute(variation, 'script', files=files)
    assert not (error or varied_error), (identifier, error or varied_error)
    return {
        'id': identifier, 'title': title, 'guide': guide, 'code': demo,
        'goal': note['goal'], 'concept': note['concept'], 'trace': trace,
        'pitfall': note['pitfall'], 'output': output,
        'files': list(files),
        'data_files': describe_datasets(identifier, week, files),
        'experiment': {
            'code': variation, 'before': before, 'after': after,
            'question': note['question'], 'output': varied_output, 'why': note['why'],
        },
    }


def build_question(identifier, week, topic, title, mode, spec, *, core=False, exam='', starter=None, guide=None):
    cases = prepare(spec)
    code = spec['code']
    kind = spec['kind']
    if starter is None:
        starter = (code.split('\n')[0] + '\n    pass\n') if kind == 'function' else '# 在这里编写你的程序\n'
    preserve = any(word in spec['prompt'] for word in ('不修改输入', '保持原列表', '保持旧列表'))
    samples = [
        {
            'input': case_label(kind, case['args'], case.get('variables')),
            'expected': case['label'],
            'stdin': case['args'][0] if kind == 'script' and case['args'] else None,
        }
        for case in cases[:spec.get('public_cases', 1)]
    ] if mode != '预测输出' else []
    public_files = {key: value for key, value in spec['files'].items() if key in cases[0]['args']}
    visible_files = spec['files'] if mode in ('预测输出', '调试') else public_files
    material_group = 'lab-sample' if exam == 'lab-sample' else week
    question = {
        'id': identifier, 'week': week, 'topic': topic, 'title': title, 'mode': mode,
        'prompt': program_prompt(spec['prompt']) if kind == 'program' else spec['prompt'],
        'kind': kind, 'core': core, 'exam': exam, 'starter': starter,
        'input': cases[0]['args'][0] if kind == 'script' and cases[0]['args'] else '',
        'sample': samples[0] if samples else None, 'samples': samples,
        'signature': code.split('\n')[0] if kind == 'function' else '',
        'files': public_files,
        'data_files': describe_datasets(identifier, material_group, visible_files),
    }
    if kind == 'program':
        question['variables'] = cases[0]['variables']
        question['answer_format'] = 'program-v1'
    elif spec.get('answer_format'):
        question['answer_format'] = spec['answer_format']
    if identifier in REFERENCES:
        question['teacher_reference_kind'] = REFERENCES[identifier]['kind']
    QUESTIONS[identifier] = {
        **question, 'cases': cases, 'all_files': spec['files'], 'preserve': preserve,
        'hints': [guide or '先列出输入、目标输出和一个容易漏掉的边界。', outline(spec)],
        'english_outline': outline(spec, 'en'),
        'solution': code,
        **({'teacher_reference': REFERENCES[identifier]} if identifier in REFERENCES else {}),
    }
    return question


for week, (title, description) in enumerate(WEEKS, 1):
    section = {
        'week': week, 'title': title, 'description': description, 'ppt': PPT_SOURCES.get(week),
        'lessons': [], 'practice': [], 'exam': [],
        'assignments': [], 'assignment_files': MATERIALS.get(week, []),
        'assignment_self_check': SELF_CHECK.get(week, []),
    }
    COURSE.append(section)
    for index, topic in enumerate(TOPICS[week], 1):
        base = f'w{week}-{index}'
        name, guide, demo = (topic[key] for key in ('title', 'guide', 'demo'))
        section['lessons'].append(build_lesson(base, week, name, guide, demo))
        demonstration = {'prompt':'阅读给出的代码，填写它打印的完整结果。空格和换行会参与判定。', 'code':demo,'kind':'script','cases':[()], 'files':LESSON_FILES.get(base, {})}
        debug = {**demonstration, 'prompt':'修改右侧代码，让它输出题目给定的正确结果。'}
        bug = '\n'.join(demo.split('\n')[:-1] + [topic['mistake']])
        practice = topic['practice']
        writing_starter = 'name = input()\npoints = int(input())\n# 使用上面给出的 name 和 points，写出一行输出。\n' if base == 'w1-1' else None
        lines = practice['code'].splitlines()
        last = lines[-1]
        indent = last[:len(last) - len(last.lstrip())]
        placeholder = 'return ...' if last.lstrip().startswith('return ') else '...'
        scaffold = '\n'.join(lines[:-1] + [indent + placeholder + '  # 补全这一行'])
        for suffix, mode, spec, starter, core in [
            ('write','独立编写',practice,writing_starter,True),
            ('predict','预测输出',demonstration,demo,index == 1),
            ('debug','调试',debug,bug,index == 3),
            ('fill','补全',practice,scaffold,False),
        ]:
            section['practice'].append(build_question(f'{base}-{suffix}', week, base, name, mode, spec, starter=starter, core=core, guide=guide))
        section['exam'].append(build_question(f'{base}-exam', week, base, name, '独立编写', topic['exam'], exam=f'week-{week}', core=True, guide=guide))
    for index, (name, spec) in enumerate(EXTRAS[week], 1):
        section['practice'].append(build_question(f'w{week}-extra-{index}', week, '', name, '综合补练', spec))
    for number, title, spec, hint in EXERCISES[week]:
        identifier = f'w{week}-assignment-{number.lower()}'
        question = build_question(identifier, week, '', f'{number} · {title}', '课后作业', spec, guide=hint)
        section['assignments'].append(question)

MOCK_EXAM = [
    build_question(f'mock-{week}', week, '', title, '独立编写', spec, exam='mock')
    for week, title, spec in MOCK
]

SAMPLE_TOPICS = {'Q1': 'w8-1', 'Q2': 'w9-4', 'Q3': 'w9-2', 'Q4': 'w10-2'}
LAB_SAMPLE = []
for number, title, spec in SAMPLE_EXERCISES:
    group, _, _ = number.partition('.')
    topic = SAMPLE_TOPICS[group]
    identifier = f'lab-sample-{number.lower().replace("–", "-")}'
    LAB_SAMPLE.append(build_question(identifier, int(topic[1:].split('-')[0]), topic, title,
                                     '独立编写', spec, exam='lab-sample', guide=title))
