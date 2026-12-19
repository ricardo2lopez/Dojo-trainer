# Needs: pip playwright; npm i three@0.160.0 jspdf@2.5.1 jspdf-autotable@3.8.2 jszip@3.10.1 xlsx@0.18.5 in /tmp/cdn (CDN files are served from there)
# HALT for the MODAPTS Studio station in the Dojo: home card, every view, demo study, exports, a rack run imported (JSON and ZIP), bad files, language and theme.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json, zipfile, io
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
LIB = {"three@0.160.0/": NM + "/three/", "jspdf@2.5.1/": NM + "/jspdf/", "jspdf-autotable@3.8.2/": NM + "/jspdf-autotable/", "jszip@3.10.1/": NM + "/jszip/"}
def cdn(route):
    u = route.request.url
    if "cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/" in u: return route.fulfill(path=NM + "/xlsx/dist/" + u.rsplit("/", 1)[1], content_type="text/javascript")
    u = u.split("/npm/", 1)[1] if "/npm/" in u else ""
    for k, v in LIB.items():
        if u.startswith(k) and os.path.isfile(v + u[len(k):]): return route.fulfill(path=v + u[len(k):], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8967"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 860}, accept_downloads=True)
    c.route(re.compile(r"https://(cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("dialog", lambda d: (errs.append("dialog: " + d.message[:120]), d.dismiss()))
    # home
    pg.goto("http://127.0.0.1:8967/index.html"); cards = pg.eval_on_selector_all("a.card", "a => a.map(x => x.getAttribute('href'))")
    ok(f"home: 7 stations, MODAPTS Studio among them ({cards})", len(cards) == 7 and "modapts.html" in cards and all(os.path.isfile(h) for h in cards))
    pg.screenshot(path="/tmp/l5t/dojo_home.png", full_page=True)
    # MODAPTS Studio
    pg.click("a[href='modapts.html']"); pg.wait_for_load_state("load"); pg.wait_for_timeout(2500)
    ok("modapts: page opens from the Dojo with no errors", "MODAPTS" in pg.title() and not errs); print(errs[:3])
    pg.screenshot(path="/tmp/l5t/modapts_home.png")
    pg.click("#goAna"); pg.wait_for_timeout(600); pg.click("#btnDemo"); pg.wait_for_timeout(2500)
    rows = pg.eval_on_selector_all("#tb tr", "r => r.length"); kp = pg.inner_text("#kpis") if pg.is_visible("#kpis") else ""
    ok(f"modapts: demo study analyzed ({rows} rows in the table)", rows > 3 and len(kp) > 10)
    pg.screenshot(path="/tmp/l5t/modapts_demo.png", full_page=False)
    got = []
    for b in ["#bCsv", "#bJson", "#bXlsx", "#bPdf", "#bZip"]:
        if not pg.is_visible(b): got.append((b, "hidden")); continue
        try:
            with pg.expect_download(timeout=40000) as d: pg.click(b)
            got.append((b, os.path.getsize(d.value.path())))
        except Exception as e: got.append((b, "no download " + str(e)[:40]))
    print("exports", got)
    ok("modapts: CSV, JSON, Excel and PDF exports download (the ZIP button shows only when the study has video)", all(isinstance(x[1], int) and x[1] > 100 for x in got if x[0] != "#bZip"))
    # a rack run: JSON and ZIP from the rack station, imported into MODAPTS Studio
    rk = c.new_page(); rk.goto("http://127.0.0.1:8967/rack.html", wait_until="load", timeout=180000); rk.wait_for_timeout(3000); rk.click("#bDesk"); rk.wait_for_timeout(2500)
    with rk.expect_download(timeout=60000) as d: rk.evaluate("(async()=>{ __R.recBegin('test'); await new Promise(r=>setTimeout(r,2500)); __R.recFinish(); await __R.jsonOnly(); })()")
    jf = d.value.path(); data = open(jf, "rb").read(); rk.close()
    if data[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(data)); jn = [n for n in z.namelist() if n.endswith(".json")]; jpath = "/tmp/l5t/rack_run.json"; open(jpath, "wb").write(z.read(jn[0])); zpath = "/tmp/l5t/rack_run.zip"; open(zpath, "wb").write(data)
    else:
        jpath = "/tmp/l5t/rack_run.json"; open(jpath, "wb").write(data); zpath = None
    n0 = pg.eval_on_selector_all("#slist > *", "r => r.length")
    pg.set_input_files("#imp", jpath); pg.wait_for_timeout(2500)
    n1 = pg.eval_on_selector_all("#slist > *", "r => r.length"); msg = pg.inner_text("#msg") if pg.is_visible("#msg") else ""
    ok(f"modapts: a rack run JSON imports as a study ({n0} -> {n1} studies) {msg[:80]}", n1 > n0 and not errs)
    pg.screenshot(path="/tmp/l5t/modapts_rack.png")
    if zpath:
        pg.set_input_files("#imp", zpath); pg.wait_for_timeout(2500); n2 = pg.eval_on_selector_all("#slist > *", "r => r.length")
        ok(f"modapts: the rack ZIP imports too ({n2} studies)", n2 > n1 and not errs)
    # bad files must not break it
    open("/tmp/l5t/bad.json", "w").write("{not json"); open("/tmp/l5t/empty.json", "w").write("{}")
    for f in ["/tmp/l5t/bad.json", "/tmp/l5t/empty.json"]: pg.set_input_files("#imp", f); pg.wait_for_timeout(800)
    real = [e for e in errs if not e.startswith("dialog:")]
    ok("modapts: a broken or empty file is refused without breaking the page", not real); print(errs[:3])
    # other views, language, theme
    pg.reload(); pg.wait_for_timeout(2000)
    for v in ["#goCmp", "#goCal"]:
        pg.goto("http://127.0.0.1:8967/modapts.html"); pg.wait_for_timeout(1500); pg.click(v); pg.wait_for_timeout(800)
    pg.click("#langBtn"); pg.wait_for_timeout(400); pg.click("#theme"); pg.wait_for_timeout(400); pg.click("#langBtn")
    real = [e for e in errs if not e.startswith("dialog:")]
    ok("modapts: compare and calibrate views, language and theme with no errors", not real); print(real[:3])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
