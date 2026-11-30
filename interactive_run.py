"""One native Python process per interactive run."""
import json
from pathlib import Path
import subprocess
import sys
from threading import Timer


RUNS = {}


class InteractiveRun:
    def __init__(self, payload):
        self.process = subprocess.Popen(
            [sys.executable, '-I', str(Path(__file__).with_name('runner.py')), '--interactive'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding='utf-8', bufsize=1,
        )
        self.output = ''
        self.error = ''
        self.timer = None
        self.arm_timeout(5)
        self.process.stdin.write(json.dumps(payload, ensure_ascii=False) + '\n')
        self.process.stdin.flush()

    def arm_timeout(self, seconds):
        if self.timer:
            self.timer.cancel()
        self.timer = Timer(seconds, self.expire)
        self.timer.daemon = True
        self.timer.start()

    def expire(self):
        self.error = '运行超时，请检查循环或重新运行。'
        self.process.kill()

    def answer(self, value):
        self.arm_timeout(5)
        self.process.stdin.write(json.dumps(value, ensure_ascii=False) + '\n')
        self.process.stdin.flush()

    def events(self):
        for line in self.process.stdout:
            event = json.loads(line)
            if event['type'] == 'input':
                self.arm_timeout(300)
                self.output = event['output']
            yield event
            if event['type'] == 'result':
                return
        yield {'type': 'result', 'result': {
            'passed': False, 'output': self.output,
            'error': self.error or 'Python 进程提前退出。',
        }}

    def close(self):
        self.timer.cancel()
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.process.stdin.close()
        self.process.stdout.close()
