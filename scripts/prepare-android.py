#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1]).resolve()

def edit(rel, fn):
    p = root / rel
    if not p.exists():
        raise SystemExit(f"Required source file missing: {rel}")
    old = p.read_text()
    new = fn(old)
    if new == old:
        raise SystemExit(f"No change made to {rel}; source layout may have changed")
    p.write_text(new)

def replace_once(text, old, new, label):
    if text.count(old) != 1:
        raise SystemExit(f"Expected exactly one occurrence of {label}, got {text.count(old)}")
    return text.replace(old, new, 1)

# Fix the two TypeScript issues found by the first CI run.
def patch_store(s):
    return replace_once(s, "status: 'pending' }, ...s.signals", "status: 'pending' as const }, ...s.signals", "signal pending literal")
edit("src/lib/trading/store.ts", patch_store)

def patch_bots(s):
    return replace_once(s, "const e9 = ema(closes, 9), e21 = ema(closes, 21), e50 = ema(closes, 50)", "const e9 = ema(closes, 9), e21 = ema(closes, 21)", "unused EMA 50 variable")
edit("src/routes/bots.tsx", patch_bots)

# Make the same app router render both in the SSR website and in a local Android WebView.
def patch_root(s):
    s = replace_once(s, "import { HeadContent, Scripts, createRootRoute }", "import { HeadContent, Scripts, Outlet, createRootRoute }", "root route imports")
    s = replace_once(s, "  shellComponent: RootDocument,", "  component: RootApp,\n  shellComponent: RootDocument,", "root route component")
    start = s.index("function RootDocument(")
    s = s[:start] + """function RootApp() {
  return (
    <TooltipProvider>
      <AppShell><Outlet /></AppShell>
      <Toaster position="top-center" />
    </TooltipProvider>
  )
}

function RootDocument({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <head>
        <HeadContent />
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body>
        {children}
        <Scripts />
      </body>
    </html>
  )
}
"""
    return s
edit("src/routes/__root.tsx", patch_root)

# Native Android can use the user's configured HTTPS market feed directly.
# The normal web app continues to use the safer same-origin server proxy.
def patch_feed(s):
    s = replace_once(
        s,
        "import { MINUTE, simCandle, simCandles, simPriceAt, type Candle } from './market'",
        "import { MINUTE, parseCandlePayload, simCandle, simCandles, simPriceAt, type Candle } from './market'",
        "market parser import"
    )
    old = """        const res = await fetch('/api/market/candles', {
          method: 'POST',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({
            symbol: inst.feedSymbol,
            endpoint: settings.apiEndpoint,
            apiKey: settings.apiKey || undefined,
          }),
        })
        const body = (await res.json().catch(() => null)) as { candles?: Candle[]; error?: string } | null
        if (!res.ok || !body?.candles) throw new Error(body?.error ?? `Live feed returned ${res.status}`)
        if (cancelled) return
        liveRef.current = body.candles
        const last = body.candles[body.candles.length - 1]
        liveQuotes.set(inst.id, { price: last.close, at: Date.now() })
        setCandles(body.candles)
"""
    new = """        let liveCandles: Candle[] | null = null
        if (window.location.protocol === 'capacitor:' || window.location.protocol === 'ionic:') {
          const target = new URL(settings.apiEndpoint.replaceAll('{symbol}', encodeURIComponent(inst.feedSymbol)))
          if (target.protocol !== 'https:') throw new Error('Live feed URL must use HTTPS')
          const upstream = await fetch(target, {
            headers: {
              accept: 'application/json',
              ...(settings.apiKey ? { authorization: `Bearer ${settings.apiKey}`, 'x-api-key': settings.apiKey } : {}),
            },
          })
          if (!upstream.ok) throw new Error(`Market provider returned ${upstream.status}`)
          liveCandles = parseCandlePayload(await upstream.json())
        } else {
          const res = await fetch('/api/market/candles', {
            method: 'POST',
            headers: { 'content-type': 'application/json' },
            body: JSON.stringify({
              symbol: inst.feedSymbol,
              endpoint: settings.apiEndpoint,
              apiKey: settings.apiKey || undefined,
            }),
          })
          const body = (await res.json().catch(() => null)) as { candles?: Candle[]; error?: string } | null
          if (!res.ok || !body?.candles) throw new Error(body?.error ?? `Live feed returned ${res.status}`)
          liveCandles = body.candles
        }
        if (!liveCandles) throw new Error('Provider response had no usable candles (CORS or format may be unsupported)')
        if (cancelled) return
        liveRef.current = liveCandles
        const last = liveCandles[liveCandles.length - 1]
        liveQuotes.set(inst.id, { price: last.close, at: Date.now() })
        setCandles(liveCandles)
"""
    return replace_once(s, old, new, "live market feed request")
edit("src/lib/trading/feed.ts", patch_feed)

# Standalone local SPA entry for Capacitor: app shell and demo engine work offline.
(root / "android.html").write_text("""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
    <meta name="theme-color" content="#12131c" />
    <meta name="mobile-web-app-capable" content="yes" />
    <title>Jenixa AI Multi-Bot Trading</title>
    <link rel="manifest" href="./manifest.webmanifest" />
    <link rel="icon" href="./favicon-64.png" />
    <script>
      (function () {
        function show(message) {
          var box = document.getElementById("jenixa-startup-error");
          if (!box) {
            box = document.createElement("pre");
            box.id = "jenixa-startup-error";
            box.style.cssText = "position:fixed;inset:12px;z-index:999999;overflow:auto;white-space:pre-wrap;background:#160d18;color:#fff;padding:16px;font:14px monospace;border:2px solid #f66;border-radius:10px";
            document.body.appendChild(box);
          }
          box.textContent = "Jenixa startup error:\\n" + message;
        }
        window.addEventListener("error", function (event) {
          show((event.message || "Script error") + (event.filename ? "\\n" + event.filename + ":" + event.lineno : "") + (event.error && event.error.stack ? "\\n\\n" + event.error.stack : ""));
        });
        window.addEventListener("unhandledrejection", function (event) {
          show(event.reason && (event.reason.stack || event.reason.message) || String(event.reason));
        });
      })();
    </script>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/android-main.tsx"></script>
  </body>
</html>
""")
(root / "src/android-main.tsx").write_text("""import './styles.css'
import { createRoot } from 'react-dom/client'
import { RouterProvider } from '@tanstack/react-router'
import { getRouter } from './router'

const router = getRouter()
const root = document.getElementById('root')
if (!root) throw new Error('Android app root element is missing')
createRoot(root).render(<RouterProvider router={router} />)
""")
(root / "vite.android.config.ts").write_text("""import { defineConfig } from 'vite'
import viteReact from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { fileURLToPath } from 'node:url'
import { dirname, resolve } from 'node:path'

const __dirname = dirname(fileURLToPath(import.meta.url))

export default defineConfig({
  base: './',
  resolve: { tsconfigPaths: true },
  plugins: [tailwindcss(), viteReact()],
  build: {
    target: 'es2017',
    outDir: 'www',
    emptyOutDir: true,
    rollupOptions: {
      input: { index: resolve(__dirname, 'android.html') },
    },
  },
})
""")
print("Android source prepared: type fixes, SPA root, native feed, and offline web entry.")
