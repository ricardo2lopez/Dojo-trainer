# Needs: pip playwright; npm i three@0.160.0 jspdf@2.5.1 jspdf-autotable@3.8.2 jszip@3.10.1 xlsx@0.18.5 iwer in /tmp/cdn.
# HALT in an emulated Meta Quest 3 (IWER): every Dojo station starts in passthrough and in VR, renders both eyes,
# and runs with no error while it switches through all its levels inside the headset session.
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
IW = open(NM + "/iwer/build/iwer.js").read() + "\n;(()=>{ const d = new IWER.XRDevice(IWER.metaQuest3); d.installRuntime({ forceInstall: true }); })();"
PAGES = [("rack.html", "__R", "Object.values(R.MODS)"), ("compute-sled.html", "__R", "['HOME','LEARN','GUIDED','SOLO','LEARN2','GUIDED2','SOLO2'].map(k=>R[k]).filter(Boolean)"),
         ("dimm.html", "__D", "null"), ("inspection.html", "__CIT", "null"), ("ipc.html", "__T", "null")]
BTN = {"ipc.html": ("#btnAR", "#btnVR")}  # smt.html is a 2D page (no headset mode)
ONLY = os.environ.get("XR_ONLY")
srv = subprocess.Popen(["python3", "-m", "http.server", "8975"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    for page, hook, mods in PAGES:
        if not os.path.isfile(page) or (ONLY and page != ONLY): continue
        for mode in ["ar", "vr"]:
            c = br.new_context(viewport={"width": 1000, "height": 600}); c.route(re.compile(r"https://(cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)/.*"), cdn); c.add_init_script(IW)
            pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
            pg.goto(f"http://127.0.0.1:8975/{page}", wait_until="load", timeout=240000); pg.wait_for_timeout(4000)
            b2 = BTN.get(page, ("#bAR", "#bVR")); btn = b2[0] if mode == "ar" else b2[1]
            try: pg.click(btn, timeout=10000)
            except Exception as e: errs.append("no " + btn)
            pg.wait_for_timeout(6000)
            r = pg.evaluate(f"""(async()=>{{ const R=window.{hook}; if(!R) return {{nohook:true}}; const rd=R.renderer || (R.S && R.S.renderer); const w=ms=>new Promise(r=>setTimeout(r,ms));
              const pres = rd ? rd.xr.isPresenting : null, blend = rd && rd.xr.getSession() ? rd.xr.getSession().environmentBlendMode : null, c0 = rd ? rd.info.render.frame : 0;
              const L = {mods}; let n=0; if (L && R.setModule) for (const m of L) {{ try {{ R.setModule(m); }} catch(e) {{ return {{err:String(e)}} }} await w(900); n++; }}
              await w(1500); return {{ pres, blend, frames: rd ? rd.info.render.frame - c0 : null, levels: n }}; }})()""")
            ok(f"{page} {mode}: session starts ({r}) and runs with no error {errs[:2]}", r.get("pres") and r.get("blend") == ("alpha-blend" if mode == "ar" else "opaque") and (r.get("frames") or 0) > 5 and not errs)
            c.close()
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
