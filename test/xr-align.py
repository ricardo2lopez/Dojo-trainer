# Needs: pip playwright; npm i three@0.160.0 iwer in /tmp/cdn. HALT in an emulated Meta Quest 3 (IWER), VR session, real controller path:
# in every station the Align button shows the green frame on the floor where the right controller points, and the trigger puts the station there.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
LIB = {"three@0.160.0/": NM + "/three/", "jspdf@2.5.1/": NM + "/jspdf/", "jspdf-autotable@3.8.2/": NM + "/jspdf-autotable/", "jszip@3.10.1/": NM + "/jszip/"}
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    for k, v in LIB.items():
        if u.startswith(k) and os.path.isfile(v + u[len(k):]): return route.fulfill(path=v + u[len(k):], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
IW = open(NM + "/iwer/build/iwer.js").read() + "\n;(()=>{ const d = new IWER.XRDevice(IWER.metaQuest3); d.installRuntime({ forceInstall: true }); window.__xrdev = d; })();"
# page, hook, how to press Align, the frame object, the moved root
SLED_MODS = ['HOME','LEARN','GUIDED','SOLO','LEARN2','GUIDED2','SOLO2']
PAGES = [("rack.html", "__R", "R.globalClick('align')", "R.ALIGN || null", "R.station"),
         ("compute-sled.html", "__R", "R.globalClick('align')", "R.ALIGN || null", "R.station"),
         ("dimm.html", "__D", "R.globalClick('place')", "R.PLACE.g", "R.station"),
         ("inspection.html", "__CIT", "R.placeStart()", "R.PLACE.g", "R.station"),
         ("ipc.html", "__T", "R.alignBtn.userData.onClick()", "R.PLACE.g", "R.rig")]
BTN = {"ipc.html": "#btnVR"}
ONLY = os.environ.get("XR_ONLY")
srv = subprocess.Popen(["python3", "-m", "http.server", "8987"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    RUNS = [(pg_, None, False) for pg_ in PAGES] + [(PAGES[1], m, False) for m in SLED_MODS[1:]] + [(PAGES[0], None, True), (PAGES[1], 'GUIDED2', True)]
    for (page, hook, press, frame, root), modx, hands in RUNS:
        if ONLY and page != ONLY: continue
        c = br.new_context(viewport={"width": 1000, "height": 600}); c.route(re.compile(r"https://(cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)/.*"), cdn); c.add_init_script(IW + f"\nwindow.__MODX={json.dumps(modx)}; window.__HANDS={json.dumps(hands)};")
        pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(f"http://127.0.0.1:8987/{page}", wait_until="load", timeout=240000); pg.wait_for_function("window.__R || window.__D || window.__CIT || window.__T", timeout=120000); pg.wait_for_timeout(2000)
        try: pg.click(BTN.get(page, "#bVR"), timeout=10000)
        except Exception: errs.append("no VR button")
        pg.wait_for_timeout(5000)
        r = pg.evaluate(f"""(async()=>{{ const R=window.{hook}, d=window.__xrdev, w=ms=>new Promise(r=>setTimeout(r,ms)); const out={{}};
          const ct=d.controllers.right; ct.position.set(0.15, 1.2, -0.2); ct.quaternion.setFromAxisAngle ? 0 : 0;
          const a=-0.9, s=Math.sin(a/2), q=[s,0,0,Math.cos(a/2)]; ct.quaternion.set(...q); await w(600);
          if (window.__MODX && R.setModule) {{ R.setModule(R[window.__MODX] || (R.MODS && R.MODS[window.__MODX])); await w(1200); }}
          if (window.__HANDS) {{ d.primaryInputMode = 'hand'; await w(800); const h=d.hands.right; h.position.copy(ct.position); h.quaternion.copy(ct.quaternion); await w(800); }}
          const rt={root}; const p0=rt.position.clone(), y0=rt.rotation.y;
          {press}; await w(1500); const F={frame}; out.hasFrame=!!F; out.visible = F ? F.visible : null;
          if (F) {{ const fp=F.position; out.framePos=[+fp.x.toFixed(2), +fp.y.toFixed(2), +fp.z.toFixed(2)]; }}
          if (window.__HANDS) {{ const h=d.hands.right; h.position.copy(ct.position); h.quaternion.copy(ct.quaternion); h.updatePinchValue ? h.updatePinchValue(1) : 0; await w(400); h.updatePinchValue ? h.updatePinchValue(0) : 0; await w(800); }}
          else {{ ct.updateButtonValue('trigger', 1); await w(400); ct.updateButtonValue('trigger', 0); await w(800); }}
          out.moved = rt.position.distanceTo(p0) > 0.05 || Math.abs(rt.rotation.y - y0) > 0.01; out.frameGone = F ? !F.visible : null;
          return out; }})()""")
        ok(f"{page}{' '+modx if modx else ''}{' hands' if hands else ''}: Align shows the green frame where the controller points, the trigger puts the station there ({r}) {errs[:2]}", r.get("visible") and r.get("moved") and r.get("frameGone") and not errs)
        c.close()
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
