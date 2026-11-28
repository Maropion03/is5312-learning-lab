"""Teacher reference solutions extracted from the supplied HTML exports and feedback slides."""
import json
from pathlib import Path

REFERENCES = json.loads((Path(__file__).parent / 'sources/teacher_solutions.json').read_text(encoding='utf-8'))

ENGLISH_NOTES = {
    2: 'Code transcribed from the feedback screenshot. Curly quotation marks were normalized to Python quotation marks.',
    4: 'The screenshots use lst and prime_num from the preceding steps. The condition len(prime_num)>1 in the original misses the case of exactly one prime. The web grader includes that boundary case.',
    5: 'A complete reference solution for this exercise is unavailable in the supplied Week 5 feedback. Any available guidance is shown below. Use the web adaptation for the solve() interface.',
    6: 'In the original, querying a student with no courses divides by zero. The web exercise specifies returning None in that case.',
    7: 'The original counts word lengths for every occurrence, including repeated words, and preserves first appearance order for ties.',
    10: 'The original places all three parts of Q2 in one code cell. The full cell is shown here.',
    11: 'The original groups the three parts of Q1 in one cell and both steps of Q2 in another. Q2 reads exercise.csv; the web exercise uses data.csv.',
    12: 'The original offers two solutions for Q1. The second selects the five required columns before dropping duplicates, matching the web output.',
}
ENGLISH_QUESTION_NOTES = {
    'w7-assignment-q1': 'The original reverses the string recursively and calls upper() on each vowel character. The web version follows these steps.',
}


def teacher_hint(identifier, language='zh'):
    reference = REFERENCES[identifier]
    if language != 'en':
        return reference
    week = int(identifier.split('-')[0][1:])
    headings = {
        '原参考解答': 'Original reference solution',
        '原文件中的另一种解法': 'Alternative in the original file',
        '反馈截图代码转录': 'Code transcribed from the feedback screenshot',
    }
    note = ENGLISH_QUESTION_NOTES.get(identifier, ENGLISH_NOTES.get(week, '')) if reference['note'] else ''
    return {
        **reference,
        'locator': reference['locator'].replace('代码单元', 'Code cell').replace('反馈 PPT', 'Feedback slides'),
        'sections': [{**section, 'heading': headings.get(section['heading'], section['heading'])}
                     for section in reference['sections']],
        'note': note,
    }
