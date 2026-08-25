const PORT = process.argv[2] || '9222';
const BASE = `http://127.0.0.1:${PORT}`;

async function findPageTarget() {
  for (let i = 0; i < 25; i++) {
    try {
      const list = await (await fetch(`${BASE}/json/list`)).json();
      const page = Array.isArray(list)
        ? list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl)
        : undefined;
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 800));
  }
  throw new Error(`no CDP page target found on port ${PORT}`);
}

const wsUrl = await findPageTarget();
const ws = new WebSocket(wsUrl);
const errors = [];
let snapshotSeen = false;
let liveApiSeen = false;

function finish() {
  if (snapshotSeen && liveApiSeen) {
    console.log('=== ERRORS (' + errors.length + ') ===');
    errors.slice(0, 10).forEach((e) => console.log(e));
    process.exit(0);
  }
}

ws.addEventListener('open', () => {
  ws.send(JSON.stringify({ id: 1, method: 'Runtime.enable', params: {} }));
  ws.send(
    JSON.stringify({
      id: 2,
      method: 'Runtime.evaluate',
      params: {
        expression: `JSON.stringify({
          url: location.href,
          title: document.title,
          readyState: document.readyState,
          scripts: [...document.scripts].map((s) => s.src),
          rootChildCount: document.getElementById('root')?.childElementCount ?? null,
          rootHtmlSample: (document.getElementById('root')?.innerHTML || '').slice(0, 400),
          rootTextSample: (document.getElementById('root')?.innerText || '')
            .replace(/\\s+/g, ' ')
            .slice(0, 600),
          htmlLen: document.documentElement.outerHTML.length
        })`,
        returnByValue: true,
      },
    })
  );
  // Live-API evidence: fetch the backend health endpoint from inside the
  // page (packaged builds pin the absolute base http://127.0.0.1:8000).
  // A JSON payload here proves the app origin can reach a live API; an HTML
  // body or network error means SPA-fallback / degraded mode instead.
  ws.send(
    JSON.stringify({
      id: 3,
      method: 'Runtime.evaluate',
      params: {
        awaitPromise: true,
        returnByValue: true,
        expression: `(async () => {
          const out = {};
          try {
            const r = await fetch('http://127.0.0.1:8000/health');
            out.status = r.status;
            out.contentType = r.headers.get('content-type');
            out.body = (await r.text()).slice(0, 300);
          } catch (e) {
            out.error = String(e);
          }
          try {
            const r2 = await fetch('http://127.0.0.1:8000/api/v1/settings');
            out.settingsStatus = r2.status;
            out.settingsBody = (await r2.text()).slice(0, 300);
          } catch (e) {
            out.settingsError = String(e);
          }
          return JSON.stringify(out);
        })()`,
      },
    })
  );
});

ws.addEventListener('message', (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.method === 'Runtime.exceptionThrown') {
    const d = msg.params.exceptionDetails;
    errors.push('EXCEPTION: ' + (d.exception?.description || d.text));
  }
  if (
    msg.method === 'Runtime.consoleAPICalled' &&
    ['error', 'warning'].includes(msg.params.type)
  ) {
    errors.push(
      'CONSOLE.' +
        msg.params.type +
        ': ' +
        msg.params.args.map((a) => a.value ?? a.description ?? '').join(' ')
    );
  }
  if (msg.id === 3) {
    console.log('=== LIVE API ===');
    console.log(msg.result?.result?.value ?? JSON.stringify(msg));
    liveApiSeen = true;
    finish();
  }
  if (msg.id === 2) {
    console.log('=== SNAPSHOT ===');
    console.log(msg.result?.result?.value ?? JSON.stringify(msg));
    snapshotSeen = true;
    finish();
  }
});

setTimeout(() => {
  console.error('TIMEOUT waiting for CDP evaluate response');
  process.exit(2);
}, 15000);
