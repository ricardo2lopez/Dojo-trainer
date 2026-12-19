# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for two hands in the IPC station (Dec 2026):
# the second hand on the part: held with both hands and turns with them; let go of one, the other keeps it; close to the first hand = pass.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8979"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
JS = """(()=>{ const T=__T, C=T.ctrls, tt=T.turntable, out={}; window.__T_FORCE=true; const V=tt.position.constructor, Q=tt.quaternion.constructor;
  const at=(c,p)=>{ c.matrixAutoUpdate=false; c.matrix.makeTranslation(p.x,p.y,p.z); c.updateMatrixWorld(true); };
  const [a,b]=C; const P=tt.getWorldPosition(new V()); at(a,P.clone().add(new V(-0.08,0,0))); T.startGrab(a); out.one=a.userData.grabbing;
  at(b,P.clone().add(new V(0.08,0,0))); T.startGrab(b); out.two=T.TWO.on && b.userData.grabbing;
  const q0=tt.getWorldQuaternion(new Q()); at(a,P.clone().add(new V(0,0,0.08))); at(b,P.clone().add(new V(0,0,-0.08))); T.updateTwo(); out.turn=q0.angleTo(tt.getWorldQuaternion(new Q()));
  const p1=tt.getWorldPosition(new V()); T.endGrab(a); T.updateGrab(b); out.keeps=!T.TWO.on && b.userData.grabbing && !a.userData.grabbing; out.jump=tt.getWorldPosition(new V()).distanceTo(p1);
  at(b, b.matrixWorld.elements ? new V().setFromMatrixPosition(b.matrixWorld).add(new V(0,0.05,0)) : P); T.updateGrab(b); out.follows=tt.getWorldPosition(new V()).distanceTo(p1)>0.04;
  const pb=new V().setFromMatrixPosition(b.matrixWorld); at(a,pb.clone().add(new V(0.01,0,0))); T.startGrab(a); out.pass=a.userData.grabbing && !b.userData.grabbing && !T.TWO.on;
  T.endGrab(a); window.__T_FORCE=false; return out; })()"""
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8979/ipc.html", wait_until="load", timeout=240000); pg.wait_for_timeout(5000)
    r = pg.evaluate(JS); print(json.dumps(r))
    ok("part: second hand makes a two-hand hold", r["one"] and r["two"])
    ok(f"part: turns with the two hands ({r['turn']:.2f} rad)", abs(r["turn"] - 1.571) < 0.05)
    ok(f"part: let go of one hand, the other keeps it, no jump ({r['jump']*1000:.1f} mm)", r["keeps"] and r["jump"] < 0.002 and r["follows"])
    ok("part: second hand close to the first takes it over (pass)", r["pass"])
    ok("no errors", not errs); print(errs[:4])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
