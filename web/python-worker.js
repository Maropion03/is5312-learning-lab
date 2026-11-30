import {loadPyodide} from '/runtime/pyodide.mjs';

self.onmessage = async ({data: request}) => {
  try {
    const [python, source] = await Promise.all([
      loadPyodide({
        indexURL: new URL('/runtime/', self.location.href).href,
        stdout: () => {},
        stderr: () => {},
      }),
      fetch('/python/runner.py').then((response) => response.text()),
    ]);
    await python.loadPackagesFromImports(request.code);
    if (request.interactive) {
      const control = new Int32Array(request.sharedInput, 0, 2);
      python.globals.set('read_value', (prompt, output) => {
        Atomics.store(control, 0, 0);
        self.postMessage({inputRequired: true, prompt, output});
        while (Atomics.load(control, 0) === 0) Atomics.wait(control, 0, 0);
        const bytes = new Uint8Array(request.sharedInput, 8, Atomics.load(control, 1)).slice();
        return new TextDecoder().decode(bytes);
      });
    }
    python.globals.set('runner_source', source);
    python.globals.set('request_json', JSON.stringify(request));
    self.postMessage({ready: true});
    const result = python.runPython(`
import json
from types import ModuleType

runner = ModuleType('is5312_runner')
exec(runner_source, runner.__dict__)
payload = json.loads(request_json)
json.dumps(runner.run(payload, read_value if payload.get('interactive') else None), ensure_ascii=False)
`);
    self.postMessage({results: JSON.parse(result)});
  } catch (error) {
    self.postMessage({error: error.message});
  }
};
