# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for two hands in the rack (Dec 2026):
# the driver, a cable connector and a new screw held in one hand can be taken by the other hand (pass); servers still lift with two hands.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8974"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
JS = """(async()=>{ const R=__R, T=R.THREE, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
  R.setModule(R.MODS.SOLO); await w(1500); try { R.MODS.SOLO.start && R.MODS.SOLO.start(); R.globalClick('start'); } catch(e) {} await w(500); R.S.esd.worn = true;
  const L=R.mkFakeHand('left'), H=R.mkFakeHand('right'); const at=(h,p)=>{ h.pinch.copy(p); h.tipP=p.clone(); };
  at(L,new T.Vector3(0,-5,0)); at(H,new T.Vector3(0,-5,0)); await w(200);
  const take=async(h,p)=>{ at(h,p); h.hit=null; h.cand=null; await w(300); R.pinchStart(h); await w(300); };
  const dr=R.driver; await take(H, dr.getWorldPosition(new T.Vector3())); out.drvTaken = H.held===dr;
  at(L, H.pinch.clone().add(new T.Vector3(0.012,0,0))); await w(300); R.pinchStart(L); await w(500);
  out.drvPass = L.held===dr && !H.held; at(L, L.pinch.clone().add(new T.Vector3(0,0.1,0))); await w(800); out.drvFollows = dr.getWorldPosition(new T.Vector3()).distanceTo(L.pinch) < 0.15;
  R.pinchEnd(L); await w(1200); out.drvHome = !dr.userData.heldBy;
  const pl=R.plugs.find(p=>p.visible && p.userData.state==='park' && !p.userData.jumper); out.plug = pl && pl.userData.label;
  const pc=pl.getWorldPosition(new T.Vector3()); await take(H, pc); if (pl.userData.capOn) { R.pinchEnd(H); await w(300); await take(H, pc); }
  out.plugTaken = H.held===pl; out.plugHeldState = pl.userData.state;
  const pw=pl.getWorldPosition(new T.Vector3()); at(L, pw.clone().add(new T.Vector3(0,0.008,0))); await w(300); R.pinchStart(L); await w(500);
  out.plugPass = L.held===pl && !H.held; const p0=pl.getWorldPosition(new T.Vector3()); at(L, L.pinch.clone().add(new T.Vector3(0.03,0,0))); await w(800); out.plugMove = pl.getWorldPosition(new T.Vector3()).distanceTo(p0);
  R.pinchEnd(L); await w(1200); out.plugBack = pl.userData.state;
  return out; })()"""
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8974/rack.html", wait_until="load", timeout=240000); pg.wait_for_timeout(5000)
    try: pg.click("#bDesk", timeout=5000)
    except Exception: pass
    pg.wait_for_timeout(2500)
    r = pg.evaluate(JS); print(json.dumps(r))
    ok("driver: passed from one hand to the other and follows the new hand", r["drvTaken"] and r["drvPass"] and r["drvFollows"] and r["drvHome"])
    ok(f"cable connector {r.get('plug')}: passed between hands and follows ({r.get('plugMove',0)*1000:.0f} mm)", r["plugTaken"] and r["plugPass"] and r.get("plugMove", 0) > 0.02)
    ok("no errors", not errs); print(errs[:4])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
