# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for the compute sled station: every module opens, 40 switches, language, panels draw, no errors.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8969"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1400, "height": 900}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8969/index.html"); cards = pg.eval_on_selector_all("a.card", "a => a.map(x => x.getAttribute('href'))")
    ok(f"home: 7 stations, compute sled among them, every file exists ({cards})", len(cards) == 7 and "compute-sled.html" in cards and all(os.path.isfile(h) for h in cards))
    pg.screenshot(path="/tmp/l5t/dojo_home7.png", full_page=True)
    pg.click("a[href='compute-sled.html']"); pg.wait_for_load_state("load", timeout=240000); pg.wait_for_timeout(4000)
    ok("sled: opens from the Dojo with no errors", "Compute Sled" in pg.title() and not errs); print(errs[:3])
    pg.click("#bDesk"); pg.wait_for_timeout(3000)
    mods = pg.evaluate("['HOME','LEARN','GUIDED','SOLO','LEARN2','GUIDED2','SOLO2'].filter(k => __R[k])")
    shots = {}
    for m in mods:
        pg.evaluate(f"__R.setModule(__R.{m})"); pg.wait_for_timeout(2500); pg.screenshot(path=f"/tmp/l5t/sled_{m}.png")
        ok(f"sled: module {m} opens", not errs); print(errs[:2])
    pg.evaluate(f"for (let i = 0; i < 40; i++) __R.setModule(__R[{mods!r}[i % {len(mods)}]])"); pg.wait_for_timeout(1500)
    pg.evaluate("__R.setLang && __R.setLang('es'); __R.panels.forEach(p => p.draw && p.draw()); __R.setLang && __R.setLang('en')"); pg.wait_for_timeout(800)
    ok("sled: 40 module switches, Spanish, every panel draws, no errors", not errs); print(errs[:3])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
