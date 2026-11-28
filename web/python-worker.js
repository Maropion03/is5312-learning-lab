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
    python.globals.set('runner_source', source);
    python.globals.set('request_json', JSON.stringify(request));
    self.postMessage({ready: true});
    const result = python.runPython(`
import json
from types import ModuleType

runner = ModuleType('is5312_runner')
exec(runner_source, runner.__dict__)
json.dumps(runner.run(json.loads(request_json)), ensure_ascii=False)
`);
    self.postMessage({results: JSON.parse(result)});
  } catch (error) {
    self.postMessage({error: error.message});
  }
};
