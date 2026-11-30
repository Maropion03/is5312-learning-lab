"""Translate displayed lesson text without changing runnable code or grading cases."""
import json
from pathlib import Path
import re

from week_12 import ENGLISH as WEEK_12_ENGLISH
from program_text import english_program_prompt, program_prompt


ENGLISH = json.loads((Path(__file__).parent / 'locales/en.json').read_text(encoding='utf-8'))
ENGLISH.update(WEEK_12_ENGLISH)
ENGLISH.update({program_prompt(zh): english_program_prompt(en) for zh, en in list(ENGLISH.items())
                if program_prompt(zh) != zh})
ENGLISH['程序修改了题目要求保留的原始数据。'] = 'Your program changed data that the question asks you to preserve.'
DISPLAY_FIELDS = {'title', 'description', 'guide', 'goal', 'concept', 'pitfall',
                  'explanation', 'question', 'why', 'prompt', 'text', 'error'}


def translate(text, language):
    return ENGLISH.get(text, text) if language == 'en' else text


def localize(value, language):
    if language != 'en':
        return value
    if isinstance(value, list):
        return [localize(item, language) for item in value]
    if isinstance(value, dict):
        return {
            key: item if key == 'variables'
            else display_text(key, item) if key in DISPLAY_FIELDS and isinstance(item, str)
            else localize(item, language)
            for key, item in value.items()
        }
    return value


def display_text(key, text):
    if key == 'error':
        return '\n'.join(
            ENGLISH.get(line, re.sub(r'^第 (\d+) 行 · ', r'Line \1 · ', line))
            for line in text.split('\n')
        )
    return translate(text, 'en')
