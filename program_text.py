"""Output wording for exercises completed as ordinary Python scripts."""


def program_prompt(text):
    return (text.replace('在 solve 内', '在脚本中')
            .replace('在 solve 中', '在脚本中')
            .replace('solve 返回', '脚本输出')
            .replace('返回', '输出'))


def english_program_prompt(text):
    return (text.replace('inside solve', 'in the script')
            .replace('inside the Solve', 'in the script')
            .replace('Return ', 'Print ')
            .replace('return ', 'print ')
            .replace('Returns ', 'Prints '))
