import { spawn } from "node:child_process";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";

const chromePath = process.env.CHROME_PATH ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const origin = process.env.DASHBOARD_URL ?? "http://127.0.0.1:3000";
const dateParts = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {
  timeZone: "Asia/Kolkata",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
}).formatToParts(new Date()).map(part => [part.type, part.value]));
const captureDate = `${dateParts.year}-${dateParts.month}-${dateParts.day}`;
const outputDir = path.resolve(`../docs/research/screenshots/${captureDate}`);
const profileDir = path.join(os.tmpdir(), `heat-atlas-chrome-${Date.now()}`);
const snapshot = JSON.parse(await readFile(path.resolve("public/data/snapshot.json"), "utf8"));
const stateNames = snapshot.states.map(state => state.name);
const layoutFindings = [];
const dialogChecks = [];
await mkdir(outputDir, { recursive: true });

const chrome = spawn(chromePath, [
  "--headless=new", "--no-sandbox", "--disable-gpu", "--use-gl=angle", "--use-angle=swiftshader",
  "--remote-debugging-port=0", `--user-data-dir=${profileDir}`, "about:blank",
], { stdio: ["ignore", "ignore", "pipe"] });

let stderr = "";
chrome.stderr.setEncoding("utf8");
chrome.stderr.on("data", chunk => { stderr += chunk; });
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
const waitFor = async (predicate, timeout = 12000) => {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const value = predicate();
    if (value) return value;
    await wait(100);
  }
  throw new Error(`Timed out waiting for Chrome DevTools endpoint. ${stderr.slice(-800)}`);
};

let ws;
try {
  const devtoolsUrl = await waitFor(() => stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/)?.[1]);
  const endpoint = new URL(devtoolsUrl);
  const targetsUrl = `http://${endpoint.host}/json/list`;
  const targetList = await fetch(targetsUrl).then(response => response.json());
  const target = targetList.find(item => item.type === "page");
  if (!target) throw new Error("Chrome did not create a page target.");

  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve, { once: true });
    ws.addEventListener("error", reject, { once: true });
  });
  let commandId = 0;
  const pending = new Map();
  ws.addEventListener("message", event => {
    const message = JSON.parse(event.data);
    if (message.id && pending.has(message.id)) {
      const { resolve, reject } = pending.get(message.id);
      pending.delete(message.id);
      if (message.error) reject(new Error(message.error.message)); else resolve(message.result);
    }
  });
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++commandId;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Page.navigate", { url: `${origin}/` });
  await wait(1600);
  const routes = [
    { id: "overview", url: "/" },
    { id: "state-profile", url: "/state?state=Puducherry" },
    { id: "heat-grid", url: "/grid?state=Odisha" },
  ];
  const viewports = [
    { id: "desktop", width: 1440, height: 1000, mobile: false },
    { id: "tablet", width: 900, height: 1180, mobile: false },
    { id: "phone", width: 390, height: 844, mobile: true },
  ];
  for (const theme of ["light", "dark"]) {
    await send("Runtime.evaluate", { expression: `localStorage.setItem('heat-theme','${theme}');document.documentElement.dataset.theme='${theme}'` });
    for (const viewport of viewports) {
      await send("Emulation.setDeviceMetricsOverride", { width: viewport.width, height: viewport.height, deviceScaleFactor: 1, mobile: viewport.mobile });
      for (const route of routes) {
        await send("Page.navigate", { url: `${origin}${route.url}` });
        await wait(1400);
        await send("Runtime.evaluate", { expression: `document.documentElement.dataset.theme='${theme}'` });
        await send("Runtime.evaluate", { expression: "(()=>{document.querySelector('nextjs-portal')?.remove();const s=document.createElement('style');s.textContent='nextjs-portal{display:none!important}';document.head.appendChild(s)})()" });
        await wait(300);
        const layout = await send("Page.getLayoutMetrics");
        const size = layout.cssContentSize ?? layout.contentSize;
        const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, fromSurface: true, clip: { x: 0, y: 0, width: size.width, height: size.height, scale: 1 } });
        const file = path.join(outputDir, `${route.id}-${theme}-${viewport.id}.png`);
        await writeFile(file, Buffer.from(shot.data, "base64"));
        console.log(path.relative(process.cwd(), file));

        // Exercise every state selection on every route and viewport without a reload.
        for (const name of stateNames) {
          const quotedName = JSON.stringify(name);
          await send("Runtime.evaluate", { expression: `(()=>{const u=new URL(location.href);u.searchParams.set('state',${quotedName});history.pushState({},'',u);window.dispatchEvent(new PopStateEvent('popstate'))})()` });
          await wait(40);
          const checked = await send("Runtime.evaluate", { returnByValue: true, expression: `(()=>{const doc=document.documentElement;const expected=${quotedName};const select=document.querySelector('.state-picker select')||document.querySelector('.filter-control select');const textEls=[...document.querySelectorAll('h1,h2,h3,p,button,label,small,strong,.distribution-name')];const clipped=textEls.filter(e=>{const r=e.getBoundingClientRect();if(!r.width||!r.height||r.bottom<0||r.top>innerHeight)return false;const s=getComputedStyle(e);if(e.title)return false;return (['hidden','clip'].includes(s.overflowX)&&e.scrollWidth>e.clientWidth+2)||(['hidden','clip'].includes(s.overflowY)&&e.scrollHeight>e.clientHeight+2)}).map(e=>(e.textContent||'').trim().slice(0,70));return {state:expected,page:location.pathname,viewport:innerWidth,documentWidth:doc.scrollWidth,horizontalOverflow:doc.scrollWidth>innerWidth+1,wrongSelection:!!select&&select.value!==expected,clipped}})()` });
          const result = checked.result?.value;
          if (result?.horizontalOverflow || result?.wrongSelection || result?.clipped?.length) layoutFindings.push({ route: route.id, theme, viewport: viewport.id, ...result });
        }
      }

      // Capture the research-provenance dialog at the viewport size; it has its own scroll regions.
      await send("Page.navigate", { url: `${origin}/` });
      await wait(1000);
      await send("Runtime.evaluate", { expression: `localStorage.setItem('heat-theme','${theme}');document.documentElement.dataset.theme='${theme}';window.dispatchEvent(new CustomEvent('research-source-open',{detail:'methodology'}))` });
      await send("Runtime.evaluate", { expression: "(()=>{document.querySelector('nextjs-portal')?.remove();const s=document.createElement('style');s.textContent='nextjs-portal{display:none!important}';document.head.appendChild(s)})()" });
      await wait(350);
      const dialogCheck = await send("Runtime.evaluate", { returnByValue: true, expression: `(()=>{const d=document.querySelector('.source-dialog');const f=d?.querySelector('.source-dialog-foot');const dr=d?.getBoundingClientRect();const fr=f?.getBoundingClientRect();return {open:!!d?.open,dialogHeight:Math.round(dr?.height||0),viewportHeight:innerHeight,footerInsideDialog:!!fr&&!!dr&&fr.bottom<=dr.bottom+1,footerText:f?.innerText}})()` });
      dialogChecks.push({ theme, viewport: viewport.id, ...dialogCheck.result?.value });
      const dialogShot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false, fromSurface: true });
      const dialogFile = path.join(outputDir, `data-provenance-${theme}-${viewport.id}.png`);
      await writeFile(dialogFile, Buffer.from(dialogShot.data, "base64"));
      console.log(path.relative(process.cwd(), dialogFile));
    }
  }
  const audit = [
    "# Dashboard layout and state coverage audit",
    "",
    `Captured ${captureDate} with headless Chrome from the current local frontend at ${origin}. Routes were checked at desktop (1440px), tablet (900px), and phone (390px), in light and dark themes.`,
    "",
    `- ${stateNames.length} state profiles were selected on each of 3 routes at each of 3 viewport sizes and 2 themes (${stateNames.length * 3 * 3 * 2} state-route checks).`,
    "- Checks: page horizontal overflow, state-selector synchronization, visible text clipping in headings, labels, controls and state names.",
    `- Layout findings: ${layoutFindings.length}.`,
    `- Provenance dialog captures: ${dialogChecks.length}; footer remained within dialog: ${dialogChecks.every(check => check.open && check.footerInsideDialog)}.`,
    "- The overview, state-profile and heat-and-grid routes plus the data-provenance dialog are captured. Boundary source, coverage and validation limits are described in the app's source details.",
    "",
    "## State coverage",
    "",
    stateNames.join(", "),
    "",
    layoutFindings.length ? "## Findings\n\n```json\n" + JSON.stringify(layoutFindings, null, 2) + "\n```" : "## Findings\n\nNo horizontal page overflow, state-selection mismatch, or clipped visible text was found in the automated scan.",
    "",
  ].join("\n");
  await writeFile(path.resolve(`../docs/research/dashboard_layout_audit_${captureDate}.md`), audit);
  if (layoutFindings.length || dialogChecks.some(check => !check.open || !check.footerInsideDialog)) throw new Error(`Layout audit found ${layoutFindings.length} layout issues or a dialog-footer issue.`);
} finally {
  if (ws?.readyState === WebSocket.OPEN) ws.close();
  chrome.kill("SIGTERM");
}
