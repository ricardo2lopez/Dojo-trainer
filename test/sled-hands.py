# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for two hands in the compute sled (Dec 2026):
# a part held in one hand can be taken by the other (pass), or held with both to turn it; letting go of one leaves it in the other;
# the DIMM tool stays where it is put down on the bench, and goes home only off the bench or over the sled.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8973"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
JS = """(async()=>{ const R=__R, T=R.THREE, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
  R.setModule(R.SOLO); await w(1500); R.globalClick('start'); await w(300); R.S.esdOn = true; R.S.esd && (R.S.esd.worn = true);
  const L=R.mkFakeHand('left'), H=R.mkFakeHand('right'); const SW=v=>R.station.localToWorld(v.clone());
  const at=(h,p)=>{ h.pinch.copy(p); h.tipP=p.clone(); }; const hide=h=>at(h,new T.Vector3(0,-5,0));
  hide(L); hide(H); await w(100);
  const take=async(h,o,lp)=>{ at(h, o.localToWorld(lp.clone())); h.hit=null; h.cand=null; await w(80); R.pinchStart(h); await w(60); };
  // 1. DIMM: right hand takes it, left takes the other end -> two hands
  const d=R.DIMMS[0]; await take(H,d,new T.Vector3(0,0.02,0.04));
  out.dimmTaken = H.held===d;
  const pa=H.pinch.clone(); at(L, d.localToWorld(new T.Vector3(0,0.02,-0.04))); await w(80); R.pinchStart(L); await w(60);
  out.twoHands = H.held===d && L.coHeld===d;
  const q0=d.getWorldQuaternion(new T.Quaternion()), c0=pa.clone().add(L.pinch).multiplyScalar(0.5);
  // lift both 10 cm and turn the pair 90 degrees around the vertical
  const v=L.pinch.clone().sub(pa); const rot=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),Math.PI/2); const c1=c0.clone().add(new T.Vector3(0,0.1,0));
  at(H, c1.clone().sub(v.clone().applyQuaternion(rot).multiplyScalar(0.5))); at(L, c1.clone().add(v.clone().applyQuaternion(rot).multiplyScalar(0.5))); await w(900);
  const q1=d.getWorldQuaternion(new T.Quaternion()); out.turn = q0.angleTo(q1); out.lift = d.getWorldPosition(new T.Vector3()).y - 0;
  // turn it over: left hand goes 8 cm above the right hand
  at(L, H.pinch.clone().add(new T.Vector3(0,0.08,0))); await w(900); const q2=d.getWorldQuaternion(new T.Quaternion()); out.tilt = q1.angleTo(q2);
  // right lets go: the left keeps it, no jump
  const p3=d.getWorldPosition(new T.Vector3()); R.pinchEnd(H); await w(700); out.leftKeeps = L.held===d && !H.held && !L.coHeld && !d.userData.co; out.jump = d.getWorldPosition(new T.Vector3()).distanceTo(p3);
  // pass: the right pinches 2 cm from the left -> the DIMM jumps to the right hand
  at(H, L.pinch.clone().add(new T.Vector3(0.012,0,0))); await w(80); R.pinchStart(H); await w(100); out.pass = H.held===d && !L.held;
  // left hand moves away: DIMM follows the right only
  at(L, new T.Vector3(0,-5,0)); const ph=H.pinch.clone(); at(H, ph.clone().add(new T.Vector3(0,0.05,0))); await w(700); out.follows = d.getWorldPosition(new T.Vector3()).distanceTo(ph) < 0.2;
  R.pinchEnd(H); await w(1500);
  // 2. driver: pass from right to left
  const dr=R.drvT10; await take(H,dr,new T.Vector3(0,0,0)); out.drvTaken = H.held===dr; at(L, H.pinch.clone().add(new T.Vector3(0.012,0,0))); await w(80); R.pinchStart(L); await w(100);
  out.drvPass = L.held===dr && !H.held && !L.coHeld; R.pinchEnd(L); await w(1500);
  // 3. DIMM tool: put down on the bench, it stays; over the sled or off the bench it goes home
  const tl=R.tool, home=tl.userData.home.pos.clone(); const take2=async()=>{ await take(H, tl, new T.Vector3(0,0.056,0)); return H.held===tl; };
  out.toolTaken = await take2(); out.toolHeldBy = H.held && (H.held.userData.part||'?');
  at(H, SW(new T.Vector3(0.55,0.91+0.2,-0.2))); await w(700); R.pinchEnd(H); await w(1500);
  out.toolStays = tl.userData.state==='table' && Math.abs(tl.position.x-0.55)<0.01 && Math.abs(tl.position.z+0.2)<0.01 && Math.abs(tl.position.y-(0.914+0.012))<0.003;
  out.toolRetake = await take2(); out.upright = new T.Vector3(0,1,0).applyQuaternion(tl.getWorldQuaternion(new T.Quaternion())).y;
  at(H, SW(new T.Vector3(0.0,0.91+0.25,-0.45))); await w(700); R.pinchEnd(H); await w(1500); out.overSled = tl.position.distanceTo(home);
  await take2(); at(H, SW(new T.Vector3(1.3,0.91+0.2,-0.3))); await w(700); R.pinchEnd(H); await w(1500); out.offBench = tl.position.distanceTo(home);
  // the tool from the bench still seats a DIMM (handed over between hands too)
  await take2(); at(H, SW(new T.Vector3(-0.3,0.91+0.2,-0.15))); await w(700); R.pinchEnd(H); await w(1500); out.toolStays2 = tl.userData.state==='table';
  await take2(); at(L, H.pinch.clone().add(new T.Vector3(-0.03,0,0))); await w(80); R.pinchStart(L); await w(100); out.toolPass = L.held===tl && !H.held; R.pinchEnd(L); await w(1500);
  // 4. a big part with two hands stays level
  const big=[R.amc,R.dcp,R.manRet].find(o=>o && o.userData.big && R.canTake(o,H)); out.bigName = big && big.userData.part;
  if (big) { big.updateMatrixWorld(true); const bb=new T.Box3().setFromObject(big); const c=bb.getCenter(new T.Vector3()), sz=bb.getSize(new T.Vector3());
    at(H, c.clone().add(new T.Vector3(-sz.x*0.35,0,0))); H.cand=null; await w(80); R.pinchStart(H); await w(60); out.bigTaken = H.held===big;
    at(L, c.clone().add(new T.Vector3(sz.x*0.35,0,0))); await w(80); R.pinchStart(L); await w(60); out.bigTwo = L.coHeld===big;
    at(L, L.pinch.clone().add(new T.Vector3(0,0.1,0.05))); await w(900); const e=new T.Euler().setFromQuaternion(big.getWorldQuaternion(new T.Quaternion()),'YXZ'); out.bigLevel = Math.max(Math.abs(e.x),Math.abs(e.z));
    R.pinchEnd(L); await w(60); out.bigOne = H.held===big; R.pinchEnd(H); await w(1500); }
  return out; })()"""
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8973/compute-sled.html", wait_until="load", timeout=240000); pg.wait_for_timeout(4000); pg.click("#bDesk"); pg.wait_for_timeout(2500)
    r = pg.evaluate(JS); print(json.dumps(r))
    ok("DIMM: second hand makes a two-hand hold", r["dimmTaken"] and r["twoHands"])
    ok(f"DIMM: turns with the two hands ({r['turn']:.2f} rad)", abs(r["turn"] - 1.571) < 0.1)
    ok(f"DIMM: tilts when one hand goes up ({r['tilt']:.2f} rad)", r["tilt"] > 0.5)
    ok(f"DIMM: let go of one hand, the other keeps it, no jump ({r['jump']*1000:.1f} mm)", r["leftKeeps"] and r["jump"] < 0.002)
    ok("DIMM: passed from left to right hand", r["pass"] and r["follows"])
    ok("driver: passed from one hand to the other", r["drvTaken"] and r["drvPass"])
    ok("DIMM tool: stays where it is put down on the bench", r["toolTaken"] and r["toolStays"] and r["toolStays2"])
    ok(f"DIMM tool: stands up when taken again (up.y {r['upright']:.2f})", r["toolRetake"] and r["upright"] > 0.99)
    ok(f"DIMM tool: over the sled or off the bench goes home ({r['overSled']:.3f}, {r['offBench']:.3f})", r["overSled"] < 0.005 and r["offBench"] < 0.005)
    ok("DIMM tool: passed between hands", r["toolPass"])
    ok(f"big part {r.get('bigName')}: two hands, stays level ({r.get('bigLevel')})", r.get("bigTaken") and r.get("bigTwo") and r.get("bigLevel", 1) < 0.01 and r.get("bigOne"))
    pg.evaluate("for (let i = 0; i < 20; i++) __R.setModule([__R.HOME,__R.LEARN,__R.GUIDED,__R.SOLO,__R.LEARN2,__R.GUIDED2,__R.SOLO2][i % 7])"); pg.wait_for_timeout(1000)
    ok("no errors", not errs); print(errs[:4])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
