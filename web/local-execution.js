import {t} from './i18n.js';

export async function runLocal(data, {onInput, signal}, language) {
  const runId = crypto.randomUUID();
  const send = (action, body, options = {}) => fetch('/api/' + action + '?lang=' + language, {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({...body, run_id: runId}), ...options,
  });
  const cancel = () => { send('stop', {}, {keepalive: true}).catch(() => {}); };
  signal.addEventListener('abort', cancel, {once: true});
  let reader;
  try {
    const response = await send('run-interactive', data, {signal});
    if (!response.ok) throw new Error((await response.json()).error);
    reader = response.body.getReader();
    const decoder = new TextDecoder();
    let pending = '';
    while (true) {
      const chunk = await reader.read();
      if (chunk.done) throw new Error(t('Python 运行连接已关闭。', 'The Python connection closed.'));
      pending += decoder.decode(chunk.value, {stream: true});
      let newline;
      while ((newline = pending.indexOf('\n')) >= 0) {
        const event = JSON.parse(pending.slice(0, newline));
        pending = pending.slice(newline + 1);
        if (event.type === 'result') return event.result;
        if (event.type === 'input') {
          const value = await onInput(event);
          const inputResponse = await send('input', {value}, {signal});
          if (!inputResponse.ok) throw new Error((await inputResponse.json()).error);
        }
      }
    }
  } finally {
    signal.removeEventListener('abort', cancel);
    await reader?.cancel().catch(() => {});
  }
}
