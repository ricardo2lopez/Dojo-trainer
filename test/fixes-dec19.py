# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for the Dec 19 fixes:
# 1 sled: the copper tubes of the DIMM cold plate never run over a slot; 2 sled: pencil driver straight (in sled-3d.py);
# 3 no shake: sled and DIMM draw far fewer meshes (merged, same look), no shadow map in the headset, DIMM resolution like the rack;
# 4 place the station like the rack (frame on the floor, pinch, undo) in DIMM, inspection and IPC;
# 5 DIMM server type: latches of every SWI slot open, then the cold plate, then the DIMM; latches locked under the plate; strap like the sled;
# 6 rack level 4: cartridge cart right behind the rack, rack turns by itself, the cart is dragged by its handle, not into the rack.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8984"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
def page(br, f, desk=True):
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto(f"http://127.0.0.1:8984/{f}", wait_until="load", timeout=240000); pg.wait_for_timeout(4500)
    if desk:
        try: pg.click("#bDesk", timeout=4000); pg.wait_for_timeout(2000)
        except Exception: pass
    return c, pg, errs
CALLS = "(()=>{ const R=window.%s; R.renderer.info.reset(); R.renderer.render(R.scene, R.camera); return R.renderer.info.render.calls; })()"
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    # ---------- compute sled ----------
    c, pg, errs = page(br, "compute-sled.html")
    r = pg.evaluate("""(()=>{ const R=__R, d=R.PARTS.dcp, T=R.THREE; const xs=[]; d.traverse(o=>{ if(o.isMesh && o.geometry.type==='CylinderGeometry' && Math.abs(o.geometry.parameters.radiusTop-0.0035)<1e-6) xs.push(Math.abs(o.position.x)); });
      const slots=[]; [-0.062,0.062].forEach(b=>{ for(let j=0;j<8;j++) slots.push(b+(j-3.5)*0.0058); });
      const gap = Math.min(...xs.map(x=>Math.min(...slots.map(s=>Math.abs(Math.abs(s)-x))))); return {xs, gap, frozen: window.__FROZEN}; })()""")
    ok(f"sled: cold plate copper tubes beside the banks, never over a slot (tubes at {r['xs']}, nearest slot {r['gap']*1000:.1f} mm)", len(r["xs"]) == 2 and r["gap"] > 0.0035 + 0.003)
    calls = {}
    for m in ["GUIDED", "GUIDED2"]:
        pg.evaluate(f"__R.setModule(__R.{m})"); pg.wait_for_timeout(2500); calls[m] = pg.evaluate(CALLS % "__R")
    ok(f"sled: draw calls down (module 1 {calls['GUIDED']} was 985, module 2 {calls['GUIDED2']} was 1588; {r['frozen']} meshes merged)", calls["GUIDED"] < 600 and calls["GUIDED2"] < 1050)
    sh = pg.evaluate("(()=>{ const R=__R, x=R.renderer.xr; x.dispatchEvent({type:'sessionstart'}); const a=R.renderer.shadowMap.enabled; x.dispatchEvent({type:'sessionend'}); return [a, R.renderer.shadowMap.enabled]; })()")
    ok(f"sled: no shadow map in the headset, back on the desktop ({sh})", sh == [False, True])
    ok("sled: no errors", not errs); print(errs[:3]); c.close()
    # ---------- DIMM ----------
    c, pg, errs = page(br, "dimm.html")
    cs = pg.evaluate(CALLS % "__D")
    ok(f"DIMM: draw calls down ({cs}, was 359)", cs < 200)
    fb = open("dimm.html").read()
    ok("DIMM: headset resolution and foveation like the rack (1.2, 0.35)", "setFramebufferScaleFactor(1.2)" in fb and "setFoveation(0.35)" in fb)
    r = pg.evaluate("""(async()=>{ const D=__D, T=D.THREE, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
      D.setModule(D.MODS.HOME); D.globalClick('tSrv'); await w(200); D.setModule(D.MODS.SOLO); D.MODS.SOLO.start(); await w(400);
      const dcp=D.BTYPE.srv.dcp; out.home = dcp.parent===D.station && !D.PLATE.on;
      const so=D.sockets.find(s=>s.name==='CPU0 A1');
      // a DIMM before the cold plate is refused
      const d=D.dimms.find(x=>x.userData.state==='tray'); D.grabInput(D.mouse,d); D.setLatch(so,0,D.SOCK.LAT_OPEN); D.setLatch(so,1,D.SOCK.LAT_OPEN); D.deskInsert(so); out.dimmBlocked = !so.dimm && D.S.plateFirst===1; D.releaseInput(D.mouse); await w(300);
      // the cold plate on top of closed latches is counted
      D.setLatch(so,0,0); D.setLatch(so,1,0); D.plateSnap(); out.closedCount = D.S.plateClosed===1 && D.PLATE.on;
      // latches cannot move under the plate
      D.deskLatch(so,0); await w(400); out.locked = so.latches[0].a===0;
      // off, open the latches, back on: no new error
      D.grabInput(D.mouse,dcp); out.off = !D.PLATE.on; D.releaseInput(D.mouse); await w(800); D.SWI_S2.slots.forEach(n=>{ const x=D.sockets.find(s=>s.name===n); [0,1].forEach(i=>{ if(x.latches[i].a < D.SOCK.LAT_OPEN/2) D.deskLatch(x,i); }); }); await w(600); D.grabInput(D.mouse,dcp); D.plateSnap(); out.cleanOn = D.PLATE.on && D.S.plateClosed===1 && dcp.parent===D.BTYPE.srv.g;
      // now the DIMM goes in; with a DIMM in a slot the plate stays on
      D.grabInput(D.mouse,d); D.deskInsert(so); out.dimmIn = so.dimm===d; D.grabInput(D.mouse,dcp); out.plateStays = D.PLATE.on && D.mouse.held!==dcp;
      // the server guided steps: open latches, then the cold plate, then the DIMM; numbered
      const ks=D.GSTEPS_SRV.map(s=>s.k); out.order = ks.indexOf('open') < ks.indexOf('plate') && ks.indexOf('plate') < ks.indexOf('pick'); out.nums = D.GSTEPS_SRV.filter(s=>s.k!=='done').map(s=>(s.say.en.match(/Step (\\d+)/)||[])[1]).join(',');
      // wrist strap like the sled: pinched with one hand, near the other wrist (9 cm) it goes on
      D.setModule(D.MODS.HOME); await w(200); D.S.esd.worn=false; const XH=typeof D.xrHands==='function'?D.xrHands():D.xrHands; const [H,L]=XH; [H,L].forEach(h=>{ h.active=true; h.isHand=true; });
      const at=(h,p)=>{ h.pinch.copy(p); h.anchor.position.copy(p); h.anchor.updateMatrixWorld(true); }; at(L,new T.Vector3(0,-5,0));
      const st=D.strap; at(H, st.getWorldPosition(new T.Vector3())); D.pinchStart(H); await w(100); out.strapHeld = H.held===st && st.position.length()<1e-6;
      L.wristPos = H.pinch.clone().add(new T.Vector3(0.08,0,0)); await w(300); out.worn = D.S.esd.worn===true;
      // place the station like the rack: frame on the floor, pinch, undo
      const s0=D.station.position.clone(), r0=D.station.rotation.y; window.__PLACE_RAY=[[0,1.6,0],[0.3,-1.6,-1.2]]; D.mainP.click ? 0 : 0; D.MODS.HOME.onClick ? 0 : 0;
      D.globalClick('place'); await w(300); out.frame = D.PLACE.on && D.PLACE.g.visible; D.pinchStart(H.held?L:H); await w(200);
      const front = D.station.localToWorld(new T.Vector3(0,0,-0.1)); const hit = new T.Vector3(0,1.6,0).addScaledVector(new T.Vector3(0.3,-1.6,-1.2).normalize(), (D.station.position.y-1.6)/(new T.Vector3(0.3,-1.6,-1.2).normalize().y));
      out.placed = !D.PLACE.on && front.distanceTo(hit) < 0.01; out.undoShown = !!D.PLACE.undo; D.globalClick('place'); await w(100); out.undo = D.station.position.distanceTo(s0) < 1e-6 && Math.abs(D.station.rotation.y-r0)<1e-6; window.__PLACE_RAY=null;
      return out; })()""")
    print("dimm", json.dumps(r))
    ok("DIMM server: the cold plate starts on the bench; a DIMM before the plate is refused", r["home"] and r["dimmBlocked"])
    ok("DIMM server: the plate put on closed latches is counted; latches cannot move under it", r["closedCount"] and r["locked"])
    ok("DIMM server: plate off, latches open, plate on again; then the DIMM goes in and the plate stays on", r["off"] and r["cleanOn"] and r["dimmIn"] and r["plateStays"])
    ok(f"DIMM server guided: open latches, cold plate, DIMM, steps numbered ({r['nums']})", r["order"] and r["nums"] == "1,2,3,4,5,6,7,8,9,10,11")
    ok("DIMM: wrist strap sits on the pinch and goes on near the other wrist, like the sled", r["strapHeld"] and r["worn"])
    ok("DIMM: place like the rack (frame on the floor, pinch puts the bench front there, undo)", r["frame"] and r["placed"] and r["undoShown"] and r["undo"])
    ok("DIMM: no errors", not errs); print(errs[:3]); c.close()
    # ---------- inspection ----------
    c, pg, errs = page(br, "inspection.html")
    r = pg.evaluate("""(async()=>{ const C=__CIT, w=ms=>new Promise(r=>setTimeout(r,ms)), st=C.station, V=st.position.constructor, out={}; const XH=C.xrHandsL(); const H=XH[0]; H.active=true; H.isHand=true;
      const s0=st.position.clone(), o=[0,1.6,0], d=new V(-0.4,-1.6,-1.0).normalize(); window.__PLACE_RAY=[o,[d.x,d.y,d.z]];
      C.placeStart(); await w(400); out.frame = C.PLACE.on && C.PLACE.g.visible; C.placePinch(H); await w(100);
      const hit = new V(...o).addScaledVector(d, (st.position.y-1.6)/d.y), front = st.localToWorld(new V(0,0,0));
      out.placed = !C.PLACE.on && front.distanceTo(hit) < 0.01 && !!C.PLACE.undo; C.placeUndo(); out.undo = st.position.distanceTo(s0) < 1e-6; window.__PLACE_RAY=null; return out; })()""")
    ok("inspection: place like the rack (frame on the floor, pinch puts the bench front there, undo)", r["frame"] and r["placed"] and r["undo"])
    ok("inspection: no errors", not errs); c.close()
    # ---------- IPC ----------
    c, pg, errs = page(br, "ipc.html", desk=False)
    r = pg.evaluate("""(()=>{ const T=__T, V=T.turntable.position.constructor; window.__PLACE_RAY=[[0,1.6,0],[0.5,-1.6,-1.0]]; const p=T.placeHit(null); T.PLACE.on=true; T.placeAt(p);
      const front=T.rig.localToWorld(new V(0,0,-0.25)); const placed = front.distanceTo(p)<0.01 && !T.PLACE.on && !!T.PLACE.undo; T.alignBtn.userData.onClick(); const undo = T.rig.position.length()<1e-6; window.__PLACE_RAY=null; return {placed, undo}; })()""")
    ok("IPC: place like the rack (frame on the floor, trigger puts the front there, undo)", r["placed"] and r["undo"])
    ok("IPC: no errors", not errs); print(errs[:3]); c.close()
    # ---------- rack level 4 ----------
    c, pg, errs = page(br, "rack.html")
    pg.evaluate("__R.setModule(__R.MODS.FULLT); __R.MODS.FULLT.start()"); pg.wait_for_timeout(2500)
    r = pg.evaluate("""(async()=>{ const R=__R, T=R.THREE, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
      out.turned = R.S.yawT === Math.PI; for (let i=0; i<60 && Math.abs(R.rackRoot.rotation.y-Math.PI)>0.01; i++) await w(250); out.rot = R.rackRoot.rotation.y; /* waits for the turn: slow software rendering */
      const g=R.CCG[0].g, p0=g.position.clone(); out.behind = p0.z < -0.45 && p0.z > -1.0 && Math.abs(p0.x) < 0.9;
      const H=R.mkFakeHand('right'); H.active=true; const gp=R.CART.grip.getWorldPosition(new T.Vector3()); H.pinch.copy(gp); H.tipP=gp.clone(); H.hit=null; H.cand=null; R.pinchStart(H); out.grab=!!H.cartDrag;
      const pr=R.rackRoot.localToWorld(R.rackRoot.worldToLocal(gp.clone()).add(new T.Vector3(0,0,-0.3))); H.pinch.copy(pr); for (let i=0; i<30 && Math.abs(R.CART.off.z + 0.3) >= 0.01; i++) await w(200); out.moved = g.position.z < p0.z - 0.25 && Math.abs(R.CART.off.z + 0.3) < 0.01;
      const into=R.rackRoot.localToWorld(R.rackRoot.worldToLocal(gp.clone()).add(new T.Vector3(-0.5,0,0.9))); H.pinch.copy(into); await w(2500); const o=R.CART.off, x0=0.54+o.x-0.25, z0=-0.8+o.z-0.2; out.notInRack = !(x0+0.5 > -0.32 && x0 < 0.32 && z0+0.4 > -0.47 && z0 < 0.47);
      R.pinchEnd(H); out.released = !H.cartDrag; return out; })()""")
    print("rack", json.dumps(r))
    ok(f"rack level 4: the rack turns by itself to its rear ({r['rot']:.2f} rad)", r["turned"] and abs(r["rot"] - 3.1416) < 0.05)
    ok("rack level 4: cartridges on the cart right behind the rack", r["behind"])
    ok("rack level 4: the cart is dragged by its handle, cartridges ride on it, never into the rack", r["grab"] and r["moved"] and r["notInRack"] and r["released"])
    ok("rack: no errors", not errs); print(errs[:3]); c.close()
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
