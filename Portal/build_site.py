#!/usr/bin/env python3
"""Assemble the installable web app in Portal/dist from the portal sources.

Run from the vault root after build_portal_data.py:
    python3 Portal/build_portal_data.py && python3 Portal/build_site.py
Portal/index.html is kept as a page fragment (that is what the claude.ai artifact wants);
this script wraps it in a full document with the manifest, icons and service worker for
GitHub Pages and for "Add to Home Screen" on a phone.
"""
import pathlib, shutil, hashlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "Portal"
DIST = SRC / "dist"

fragment = (SRC / "index.html").read_text(encoding="utf-8")
data = (SRC / "portal-data.js").read_bytes()
version = datetime.date.today().isoformat() + "-" + hashlib.sha1(fragment.encode() + data).hexdigest()[:8]

head = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#F6F1E7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1B1D22" media="(prefers-color-scheme: dark)">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="Reading Room">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
<style>
:root {{ padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px); }}
img {{ max-width: 100%; }} [hidden] {{ display: none !important; }}
#install-hint {{ position: fixed; left: max(12px, env(safe-area-inset-left, 0px)); right: max(12px, env(safe-area-inset-right, 0px)); bottom: calc(12px + env(safe-area-inset-bottom, 0px)); z-index: 30; background: #2A2F36; color: #F6F1E7; border-radius: 12px; padding: 12px 14px; font: 14px/1.4 "Figtree", system-ui, sans-serif; display: flex; gap: 12px; align-items: center; box-shadow: 0 8px 24px rgba(0,0,0,.25); }}
#install-hint button {{ margin-left: auto; background: transparent; border: 1px solid rgba(246,241,231,.5); color: inherit; border-radius: 8px; padding: 6px 10px; font: inherit; }}
</style>
</head>
<body>
"""
tail = """
<div id="install-hint" hidden><span id="install-text"></span><button type="button" id="install-ok">Got it</button></div>
<script>
(function () {
  if ('serviceWorker' in navigator) { navigator.serviceWorker.register('sw.js').catch(function () {}); }
  var standalone = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  var dismissed = false; try { dismissed = localStorage.getItem('install-hint') === '1'; } catch (e) {}
  var hint = document.getElementById('install-hint'), text = document.getElementById('install-text');
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) && !window.MSStream;
  var deferred = null;
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); deferred = e; if (!standalone && !dismissed) { text.textContent = 'Install Reading Room as an app on this device.'; document.getElementById('install-ok').textContent = 'Install'; hint.hidden = false; } });
  if (ios && !standalone && !dismissed) { text.textContent = 'To keep this on your Home Screen: tap Share, then "Add to Home Screen".'; hint.hidden = false; }
  document.getElementById('install-ok').addEventListener('click', function () { if (deferred) { deferred.prompt(); deferred = null; } hint.hidden = true; try { localStorage.setItem('install-hint', '1'); } catch (e) {} });
})();
</script>
</body>
</html>
"""

if DIST.exists():
    shutil.rmtree(DIST)
DIST.mkdir(parents=True)
(DIST / "index.html").write_text(head + fragment + tail, encoding="utf-8")
(DIST / "sw.js").write_text((SRC / "sw.js").read_text(encoding="utf-8").replace("__BUILD_VERSION__", version), encoding="utf-8")
for name in ["owl.png", "portal-data.js", "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png"]:
    shutil.copy2(SRC / name, DIST / name)
(DIST / ".nojekyll").write_text("", encoding="utf-8")
# interactive lessons: one folder per lesson, same wrapper, data inlined per lesson
import json as _json
lesson_tpl = (SRC / "lessons" / "lesson.html").read_text(encoding="utf-8") if (SRC / "lessons" / "lesson.html").exists() else ""
for lj in sorted((SRC / "lessons").glob("*.json")):
    meta = _json.loads(lj.read_text(encoding="utf-8"))
    out = DIST / "lessons" / meta["id"]; out.mkdir(parents=True, exist_ok=True)
    (out / "lesson-data.js").write_text("window.LESSON = " + _json.dumps(meta, ensure_ascii=False) + ";\n", encoding="utf-8")
    shutil.copy2(SRC / "owl.png", out / "owl.png")
    page = lesson_tpl.replace("<title>IVT Section 3 Lesson</title>", "<title>" + meta.get("title", "Lesson") + "</title>")
    (out / "index.html").write_text(head.replace('href="manifest.webmanifest"', 'href="../../manifest.webmanifest"').replace('href="apple-touch-icon.png"', 'href="../../apple-touch-icon.png"').replace('href="icon-192.png"', 'href="../../icon-192.png"') + page + tail.replace("register('sw.js')", "register('../../sw.js', {scope: '../../'})"), encoding="utf-8")
    print("built lesson", meta["id"])
print(f"built Portal/dist (version {version})")
