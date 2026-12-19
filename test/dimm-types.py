# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for the DIMM station with two types (Dec 2026):
# type 1 standard and type 2 server (compute sled: 1 CPU, 2 banks of 8 between the cold plate fins, DIMM tool, one DIMM at a time),
# no board photo, every module of both types opens, the tool seats a DIMM and stays where it is put down on the bench,
# thumbs cannot seat on the server board, parts pass between hands and a DIMM can be held and turned with both hands.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8975"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
JS = """(async()=>{ const D=__D, T=D.THREE, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
  const XH=typeof D.xrHands==="function"?D.xrHands():D.xrHands; const [H,L]=XH; [H,L].forEach(h=>{ h.active=true; h.isHand=true; });
  const at=(h,p)=>{ h.pinch.copy(p); h.anchor.position.copy(p); h.anchor.updateMatrixWorld(true); }; at(H,new T.Vector3(0,-5,0)); at(L,new T.Vector3(0,-5,0));
  D.globalClick('tSrv'); await w(300);
  out.type = D.S.type; out.nSock = D.sockets.length; out.names = D.sockets.map(s=>s.name).join(','); out.toolVis = D.dimmTool.visible; out.srvVis = D.BTYPE.srv.g.visible && !D.BTYPE.std.g.visible;
  D.setModule(D.MODS.SOLO); D.MODS.SOLO.start(); await w(500); D.S.esd.worn=true;
  const so=D.sockets.find(s=>s.name==='CPU0 A1'); D.setLatch(so,0,D.SOCK.LAT_OPEN); D.setLatch(so,1,D.SOCK.LAT_OPEN);
  const top=d=>d.userData.inner.localToWorld(new T.Vector3(0,D.DIM.H-2,0));
  const d1=D.dimms.find(d=>d.userData.cap===64 && d.userData.state==='tray'); at(H, top(d1)); D.pinchStart(H); await w(100); out.took = H.held===d1;
  D.insertDimm(so, d1, false); await w(100); out.inserted = so.dimm===d1 && !H.held;
  // one at a time: the other hand cannot take another DIMM while A1 is not finished
  const d2=D.dimms.find(d=>d!==d1 && d.userData.state==='tray'); at(L, top(d2)); D.pinchStart(L); await w(100); out.oneBlocked = !L.held && D.S.oneBlocks===1; D.pinchEnd(L); at(L,new T.Vector3(0,-5,0));
  // a thumb on the DIMM top does not seat it on the server board
  const tc=so.inner.localToWorld(new T.Vector3(0, D.SOCK.TOP-D.SOCK.ENTRY+D.DIM.H-3, 0)); window.__D_TIPS=[[tc.x,tc.y,tc.z]]; await w(700); window.__D_TIPS=null; out.thumbNoSeat = so.d[0]===0 && so.d[1]===0;
  // the DIMM tool: take it, foot on the center of the top edge, push down
  const tl=D.dimmTool; at(H, tl.localToWorld(new T.Vector3(0,0.058,0))); D.pinchStart(H); await w(100); out.toolTaken = H.held===tl;
  const top0=so.inner.localToWorld(new T.Vector3(0, D.SOCK.TOP-D.SOCK.ENTRY+D.DIM.H, 0));
  for (let k=0;k<=24;k++) { at(H, top0.clone().add(new T.Vector3(0, 0.006 - k*0.0008 + 0.058, 0))); await w(60); }
  await w(400); out.seated = so.seated[0] && so.seated[1]; out.latched = so.latches.every(L=>L.a<0.01); out.byTool = !!so.byTool;
  const fq=tl.getWorldQuaternion(new T.Quaternion()), sq=so.g.getWorldQuaternion(new T.Quaternion()); out.toolStraight = fq.angleTo(sq);
  // put the tool down on the bench: it stays there, lying
  at(H, D.station.localToWorld(new T.Vector3(-0.3, 0.9+0.2, -0.3))); await w(200); D.pinchEnd(H); await w(1200);
  out.toolStays = Math.abs(tl.position.x+0.3)<0.01 && Math.abs(tl.position.z+0.3)<0.01 && Math.abs(tl.position.y-(0.904+0.012))<0.003;
  out.lying = Math.abs(new T.Vector3(0,1,0).applyQuaternion(tl.quaternion).y) < 0.05;
  at(H, tl.localToWorld(new T.Vector3(0,0.058,0))); D.pinchStart(H); await w(100); out.retake = H.held===tl; out.upright = new T.Vector3(0,1,0).applyQuaternion(tl.getWorldQuaternion(new T.Quaternion())).y;
  // pass the tool to the other hand
  at(L, H.pinch.clone().add(new T.Vector3(0.015,0,0))); await w(60); D.pinchStart(L); await w(100); out.toolPass = L.held===tl && !H.held;
  // let go over the board: back to its last place on the bench
  at(L, D.station.localToWorld(new T.Vector3(0, 1.1, -0.46))); await w(100); D.pinchEnd(L); await w(1200); out.overBoard = tl.position.distanceTo(new T.Vector3(-0.3,0.916,-0.3));
  // two hands on a DIMM: turn it, let go of one, the other keeps it
  at(H,new T.Vector3(0,-5,0)); at(L,new T.Vector3(0,-5,0));
  const d3=D.dimms.find(d=>d.userData.state==='tray'); const e1=d3.userData.inner.localToWorld(new T.Vector3(-50,D.DIM.H-2,0)), e2=d3.userData.inner.localToWorld(new T.Vector3(50,D.DIM.H-2,0));
  at(H,e1); D.pinchStart(H); await w(60); at(L,e2); D.pinchStart(L); await w(60); out.two = H.held===d3 && L.coHeld===d3;
  const q0=d3.getWorldQuaternion(new T.Quaternion()), c=e1.clone().add(e2).multiplyScalar(0.5).add(new T.Vector3(0,0.1,0)), v=e2.clone().sub(e1).multiplyScalar(0.5), r=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),Math.PI/2);
  at(H, c.clone().sub(v.clone().applyQuaternion(r))); at(L, c.clone().add(v.clone().applyQuaternion(r))); await w(300); out.turn = q0.angleTo(d3.getWorldQuaternion(new T.Quaternion()));
  const p3=d3.getWorldPosition(new T.Vector3()); D.pinchEnd(H); await w(200); out.leftKeeps = L.held===d3 && !L.coHeld && !d3.userData.co; out.jump = d3.getWorldPosition(new T.Vector3()).distanceTo(p3);
  at(L, L.pinch.clone().add(new T.Vector3(0,0.05,0))); await w(200); out.follows = d3.getWorldPosition(new T.Vector3()).distanceTo(p3) > 0.03;
  D.pinchEnd(L); await w(300);
  // desktop on the server board: a click without the tool does not seat; with the tool it does
  const so2=D.sockets.find(s=>s.name==='CPU0 I1'); D.setLatch(so2,0,D.SOCK.LAT_OPEN); D.setLatch(so2,1,D.SOCK.LAT_OPEN); const d4=D.dimms.find(d=>d.userData.state==='tray' && d.userData.cap===64); D.insertDimm(so2,d4,false);
  D.deskPress(so2,0); out.deskNoTool = !so2.seated[0]; D.grabInput(D.mouse, tl); D.deskPress(so2,0); out.deskTool = so2.seated[0] && so2.seated[1]; D.releaseInput(D.mouse); await w(300);
  D.setModule(D.MODS.HOME); await w(200); D.setModule(D.MODS.SOLO); await w(300); out.toolReset = tl.position.distanceTo(tl.userData.home0.pos) < 0.001;
  return out; })()"""
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8975/dimm.html", wait_until="load", timeout=240000); pg.wait_for_timeout(4000); pg.click("#bDesk"); pg.wait_for_timeout(2000)
    n = pg.evaluate(r"(()=>{ let n=0; __D.scene.traverse(o=>{ if(!o.isMesh) return; (Array.isArray(o.material)?o.material:[o.material]).forEach(m=>{ const im=m&&m.map&&m.map.image; if(im && im.src && /^data:image\/(jpeg|png)/.test(im.src)) n++; }); }); return n; })()")
    ok(f"no photo texture on the boards ({n})", n == 0 and "HELIOS_IMG" not in open("dimm.html").read())
    for ty in ["tStd", "tSrv"]:
        pg.evaluate(f"__D.setModule(__D.MODS.HOME); __D.globalClick('{ty}')"); pg.wait_for_timeout(300)
        pg.evaluate("(async()=>{ const D=__D; D.setModule(D.MODS.LEARN); const n=D.MODS.LEARN; for(let i=0;i<(D.S.type==='srv'?D.PAGES_SRV:D.PAGES).length;i++){ n.go(i); await new Promise(r=>setTimeout(r,150)); } D.setModule(D.MODS.GUIDED); await new Promise(r=>setTimeout(r,300)); D.setModule(D.MODS.SOLO); D.MODS.SOLO.start(); await new Promise(r=>setTimeout(r,300)); D.MODS.SOLO.finish(); })()"); pg.wait_for_timeout(2500)
        ok(f"{ty}: every page of learn, guided and solo opens without errors", not errs)
    r = pg.evaluate(JS); print(json.dumps(r))
    ok(f"server type: 16 slots A1 to P1, tool shown, server board shown ({r['nSock']})", r["type"] == "srv" and r["nSock"] == 16 and "CPU0 P1" in r["names"] and "CPU0 H1" in r["names"] and r["toolVis"] and r["srvVis"])
    ok("server type: one DIMM at a time (second DIMM blocked)", r["took"] and r["inserted"] and r["oneBlocked"])
    ok("server type: a thumb on the DIMM does not seat it", r["thumbNoSeat"])
    ok(f"server type: the DIMM tool seats both ends, latches close, tool straight ({r['toolStraight']:.3f})", r["toolTaken"] and r["seated"] and r["latched"] and r["byTool"] and r["toolStraight"] < 0.01)
    ok("DIMM tool: stays lying where it is put down on the bench", r["toolStays"] and r["lying"])
    ok(f"DIMM tool: taken again it stands up (up.y {r['upright']:.2f})", r["retake"] and r["upright"] > 0.99)
    ok("DIMM tool: passed between hands", r["toolPass"])
    ok(f"DIMM tool: let go over the board goes back to its last place ({r['overBoard']:.3f})", r["overBoard"] < 0.005)
    ok(f"DIMM: held with two hands turns with them ({r['turn']:.2f} rad)", r["two"] and abs(r["turn"] - 1.571) < 0.1)
    ok(f"DIMM: let go of one hand, the other keeps it, no jump ({r['jump']*1000:.1f} mm)", r["leftKeeps"] and r["jump"] < 0.002 and r["follows"])
    ok("desktop server: no tool no seat, with the tool it seats", r["deskNoTool"] and r["deskTool"])
    ok("tool back to its base when a module starts again", r["toolReset"])
    pg.evaluate("__D.setModule(__D.MODS.HOME); __D.globalClick('tStd')"); pg.wait_for_timeout(300)
    std = pg.evaluate("(()=>({n:__D.sockets.length, cpu1: __D.sockets.some(s=>s.name==='CPU1 H1'), tool: __D.dimmTool.visible}))()")
    ok(f"standard type back: 2 CPUs, 16 slots, no tool ({std})", std["n"] == 16 and std["cpu1"] and not std["tool"])
    for i, ty in enumerate(["tStd", "tSrv"]):
        pg.evaluate(f"__D.setModule(__D.MODS.HOME); __D.globalClick('{ty}')"); pg.wait_for_timeout(600); pg.screenshot(path=f"/tmp/l5t/two/dimm_home_{ty}.png")
    ok("no errors", not errs); print(errs[:4])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
