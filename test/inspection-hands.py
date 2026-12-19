# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for two hands in the inspection station (Dec 2026):
# the free hand pinches the part held by the other hand: apart = held with both hands and turns with them; close = it passes over.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8978"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
JS = """(async()=>{ const C=__CIT, T=window.__CIT.THREE || null, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
  const XH=C.xrHandsL(), [H,L]=XH; const V=(x,y,z)=>new H.pinch.constructor(x,y,z);
  [H,L].forEach(h=>{ h.active=true; h.isHand=true; });
  const at=(h,p)=>{ h.pinch.copy(p); h.anchor.position.copy(p); h.anchor.updateMatrixWorld(true); }; at(H,V(0,-5,0)); at(L,V(0,-5,0));
  const parts=C.grabbablesL().filter(g=>g.userData.part && g.visible); out.nParts=parts.length; if(!parts.length) return out;
  const g=parts[0]; g.updateMatrixWorld(true); const P=g.userData.P; const e1=g.localToWorld(V(-P.w/2000*0.7,0,0)), e2=g.localToWorld(V(P.w/2000*0.7,0,0));
  at(H,e1); H.hit=null; C.onSelectStart(H,false); await w(100); out.took = H.held===g;
  at(L,e2); L.hit=null; C.onSelectStart(L,false); await w(100); out.two = H.held===g && L.coHeld===g;
  const q0=g.getWorldQuaternion(H.anchor.quaternion.clone()), c=H.pinch.clone().add(L.pinch).multiplyScalar(0.5), v=L.pinch.clone().sub(H.pinch).multiplyScalar(0.5);
  at(H, c.clone().add(V(0,-v.length(),0))); at(L, c.clone().add(V(0,v.length(),0))); await w(400); out.turn = q0.angleTo(g.getWorldQuaternion(H.anchor.quaternion.clone()));
  const p3=g.getWorldPosition(V(0,0,0)); C.pressEnd(H,'select'); await w(200); out.keeps = L.held===g && !H.held && !L.coHeld; out.jump = g.getWorldPosition(V(0,0,0)).distanceTo(p3);
  at(H, L.pinch.clone().add(V(0.012,0,0))); H.hit=null; C.onSelectStart(H,false); await w(200); out.pass = H.held===g && !L.held;
  C.pressEnd(H,'select'); await w(300);
  return out; })()"""
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8978/inspection.html", wait_until="load", timeout=240000); pg.wait_for_timeout(4000); pg.click("#bDesk"); pg.wait_for_timeout(2000)
    pg.evaluate("__CIT.setModule(__CIT.MODS.MOD2)"); pg.wait_for_timeout(2500)
    r = pg.evaluate(JS); print(json.dumps(r))
    ok(f"part: second hand apart from the first = two-hand hold ({r.get('nParts')} parts)", r.get("took") and r.get("two"))
    ok(f"part: turns with the two hands ({r.get('turn',0):.2f} rad)", r.get("turn", 0) > 1.3)
    ok(f"part: let go of one hand, the other keeps it, no jump ({r.get('jump',1)*1000:.1f} mm)", r.get("keeps") and r.get("jump", 1) < 0.002)
    ok("part: passed to the other hand when pinched close to it", r.get("pass"))
    ok("no errors", not errs); print(errs[:4])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
