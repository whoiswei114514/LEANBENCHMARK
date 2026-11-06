# LEANBENCHMARK Frontend

To test an already running Docker console without starting a second dev server:

```powershell
$env:PLAYWRIGHT_EXTERNAL_SERVER="1"
$env:PLAYWRIGHT_BASE_URL="http://127.0.0.1:18765"
$env:PLAYWRIGHT_CHANNEL="chrome"
npm run test:e2e -- --workers=1
```

The workflow suite intercepts every API route and rejects unmocked routes. It does
not upload fixtures into the live database or spend model tokens.

React + Vite workspace for the benchmark API. All dependencies are exactly pinned
in `package.json` and `package-lock.json`. Node 20 or newer is required.

```powershell
npm.cmd ci
npm.cmd run dev
```

Vite starts at `http://127.0.0.1:5173` and chooses the next free port if occupied.
The default API proxy is `http://127.0.0.1:18765`. Benchmark services use only ports above 10000.
Set `LEANBENCHMARK_API_PROXY` to override the backend address. The proxy forwards
same-host development origins for the backend CSRF check and has no timeout for
sequential corpus validation.

```powershell
npm.cmd run build
npm.cmd test
npx.cmd playwright install chromium
npm.cmd run test:e2e
```

Browser tests use mocked API routes and never mutate the real backend. They run
desktop and mobile projects, cover every workflow, and produce screenshots in
`work/screenshots/`. To use an installed Chrome instead of downloading Chromium:

```powershell
$env:PLAYWRIGHT_CHANNEL = "chrome"
npm.cmd run test:e2e
```

Set `PLAYWRIGHT_BASE_URL` if the dev server has fallen back to another port.
Playwright can also start Vite itself when no server is running at that address.
Build output is `dist/`, which the backend serves in production.

Provider secrets and the administrator token are never written to browser
storage. Blank provider keys preserve the existing secret only while the base
URL is unchanged. A changed endpoint needs a new key or the backend clears it.
Full benchmark quotas use `full_ready`, distinct from executable smoke tasks.
