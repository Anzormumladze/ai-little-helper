// One independent, temporary browser for the terminal owner's session.
// Playwright's pipes stay private. The assistant never receives a CDP endpoint.
import {chromium} from 'playwright-core';
import {createServer} from 'node:net';
import {readFileSync, existsSync} from 'node:fs';
import {createInterface} from 'node:readline';

let browser, server, closing = false;
async function stop(code) {
  if (closing) return;
  closing = true;
  server?.close();
  setTimeout(() => process.exit(code), 3000).unref();
  await browser?.close().catch(() => {});
  process.exit(code);
}
process.once('SIGTERM', () => stop(0));
process.once('SIGINT', () => stop(0));
process.stdin.once('end', () => stop(0));
process.on('unhandledRejection', () => stop(1));
const input = createInterface({input: process.stdin});
input.once('line', line => start(JSON.parse(line)).catch(() => stop(1)));

async function start({url, socket, nonce, control, expires, state}) {
  const initial = new URL(url);
  if (!['https:', 'http:'].includes(initial.protocol) || initial.username || initial.password)
    throw Error('Expected an HTTP(S) address.');
  const valid = value => {
    const dest = new URL(value);
    return dest.origin === initial.origin && dest.protocol === initial.protocol &&
      !dest.username && !dest.password;
  };
  const channel = process.platform === 'darwin' && existsSync('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome') ? 'chrome' : 'chromium';
  browser = await chromium.launch({channel, headless: true, chromiumSandbox: true, timeout: 15000});
  const context = await browser.newContext({
    viewport: {width: 1024, height: 768}, acceptDownloads: false,
    serviceWorkers: 'block', permissions: [], deviceScaleFactor: 1,
  });
  const page = await context.newPage();
  context.on('page', extra => { if (extra !== page) extra.close().catch(() => {}); });
  page.once('close', () => stop(0));
  browser.once('disconnected', () => stop(1));
  page.on('dialog', dialog => dialog.dismiss().catch(() => {}));
  await context.route('**/*', async route => {
    const req = route.request();
    if (req.isNavigationRequest()) {
      try {
        if (req.frame() !== page.mainFrame() || !valid(req.url())) return await route.abort();
      } catch { return route.abort(); }
    }
    return route.continue();
  });
  // Redirect targets aren't always intercepted by route(). Discard the context on escape.
  page.on('framenavigated', frame => {
    if (frame === page.mainFrame() && !valid(frame.url())) stop(1);
  });
  await page.goto(initial.href, {waitUntil: 'domcontentloaded', timeout: 20000});
  if (!valid(page.url()) || closing) throw Error('Page left the paired site.');

  function paired() {
    try {
      const saved = JSON.parse(readFileSync(state, 'utf8'));
      return !closing && Date.now() < expires * 1000 && saved.nonce === nonce &&
        saved.identity === socket && saved.control === control && valid(page.url());
    } catch { return false; }
  }
  async function handle(request) {
    const {id, action, args} = request;
    if (id !== nonce || !paired() || !Array.isArray(args)) throw Error();
    if (action === 'capture') {
      const png = await page.screenshot({timeout: 5000, caret: 'hide'});
      if (!paired()) throw Error();
      return png;
    }
    if (!control) throw Error();
    const [x,y,u,v] = args;
    const point = (a,b) => Number.isInteger(a) && Number.isInteger(b) &&
      a >= 0 && a < 1024 && b >= 0 && b < 768;
    const mouse = page.mouse;
    switch(action) {
      case 'click':
        if (!point(x,y)) throw Error();
        await mouse.click(x,y);
        break;
      case 'drag':
        if (!point(x,y) || !point(u,v)) throw Error();
        await mouse.move(x,y);
        await mouse.down();
        try { await mouse.move(u,v,{steps:8}); } finally { await mouse.up(); }
        break;
      case 'scroll':
        if (!point(x,y) || ![u,v].every(n => Number.isInteger(n) && Math.abs(n) <= 4096)) throw Error();
        await mouse.move(x,y);
        await mouse.wheel(u,v);
        break;
      case 'type':
        if (typeof x !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9 @._+,-]{0,127}$/.test(x)) throw Error();
        await page.keyboard.insertText(x);
        break;
      case 'press':
        if (!['tab','escape','enter','backspace','down','up','left','right'].includes(x)) throw Error();
        await page.keyboard.press(['up','down','left','right'].includes(x) ?
          'Arrow'+x[0].toUpperCase()+x.slice(1) : x[0].toUpperCase()+x.slice(1));
        break;
      default: throw Error();
    }
    return Buffer.from('OK');
  }
  let busy = false;
  server = createServer({allowHalfOpen:true}, client => {
    client.setTimeout(8000, () => client.destroy());
    client.on('error', () => client.destroy());
    let body = '';
    client.on('data', part => {
      body += part.toString();
      if (body.length > 1024) client.destroy();
    });
    client.on('end', async () => {
      if (busy || client.destroyed) return client.destroy();
      busy = true;
      try { client.end(await handle(JSON.parse(body))); }
      catch { client.end(); }
      finally { busy = false; }
    });
  });
  server.on('error', () => stop(1));
  server.listen(socket, () => {
    // Origin only. The initial path/query is not part of the pairing.
    process.stdout.write(JSON.stringify(initial.origin)+'\n');
    input.once('line', ack => {
      if (ack !== 'paired') return stop(1);
      setInterval(() => { if (!paired()) stop(0); }, 300);
    });
  });
}
