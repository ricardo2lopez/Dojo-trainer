# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for the compute sled changes of Dec 2026:
# no board photo left on any part, the pencil driver is straight (tip down) from the moment it is taken, seats on the screw and drives it with a hand,
# the manifold thumbscrews sit on the ears (visible, not inside the bar), the CPU leak cord stays off the DIMM slots, DIMMs still install.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8972"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto("http://127.0.0.1:8972/compute-sled.html", wait_until="load", timeout=240000); pg.wait_for_timeout(4000); pg.click("#bDesk"); pg.wait_for_timeout(2500)
    for m in ["GUIDED", "GUIDED2"]:
        pg.evaluate(f"__R.setModule(__R.{m})"); pg.wait_for_timeout(2500)
        n = pg.evaluate("(()=>{ let n=0, names=[]; __R.scene.traverse(o=>{ if(!o.isMesh) return; (Array.isArray(o.material)?o.material:[o.material]).forEach(mt=>{ const im=mt&&mt.map&&mt.map.image; if(im && im.src && /^data:image\\/jpeg/.test(im.src)) { n++; names.push(o.parent&&o.parent.userData&&o.parent.userData.part); } }); }); return [n, names.slice(0,6)]; })()")
        ok(f"{m}: no photo texture left on any 3D part ({n})", n[0] == 0)
    # manifold thumbscrews: on the ears, outside the bar, visible from above
    r = pg.evaluate("""(()=>{ const R=__R; return R.SCREWS.filter(s=>s.k==='ret'||s.k==='sup').map(s=>[Math.abs(s.L.x), s.L.y]); })()""")
    ok(f"manifold thumbscrews on the ears outside the bar ({r})", all(x > 0.23 and y < 0.006 for x, y in r))
    # leak cord of the CPU cold plate: never over the DIMM slots (both banks), once connected
    r = pg.evaluate("""(()=>{ const R=__R, T=R.THREE; R.setModule(R.GUIDED2); return 0; })()"""); pg.wait_for_timeout(2500)
    over = pg.evaluate("""(()=>{ const R=__R, T=R.THREE, h=R.QDS ? null : null; const cord = R.LPLUGS.find(p=>p.userData.part==='lpC'); let bad=0, n=0;
      R.scene.updateMatrixWorld(true);
      const mesh = R.scene.getObjectsByProperty ? null : null;
      const all=[]; R.scene.traverse(o=>{ if(o.isMesh && o.geometry && o.geometry.type==='TubeGeometry' && o.geometry.parameters && o.geometry.parameters.radius===0.0022) all.push(o); });
      for (const m of all) { const pos=m.geometry.attributes.position, v=new T.Vector3(); for(let i=0;i<pos.count;i+=7){ v.fromBufferAttribute(pos,i).applyMatrix4(m.matrixWorld); const l=R.mb.worldToLocal(v.clone()); n++; if(Math.abs(l.z)<0.071 && ((l.x>-0.083&&l.x<-0.041)||(l.x>0.041&&l.x<0.083)) && l.y>0.0 && l.y<0.045) bad++; } }
      return [bad, n, all.length]; })()""")
    ok(f"leak cords never cross over the DIMM slots below the cold plate bar ({over})", over[0] == 0 and over[1] > 0)
    # pencil driver: a hand takes it, comes within 3 cm of a manifold screw, the driver stands perpendicular and drives the screw to torque
    pg.evaluate("__R.setModule(__R.SOLO)"); pg.wait_for_timeout(2500)
    r = pg.evaluate("""(async()=>{ const R=__R, T=R.THREE, w=ms=>new Promise(r=>setTimeout(r,ms));
      R.globalClick('start'); await w(300); R.S.esdOn = true; if (R.wearStrap) try { R.wearStrap(R.mouse); } catch(e) {}
      const man=R.manRet, t=man.userData.target; t.parent.attach(man); man.position.copy(t.pos); man.quaternion.identity(); man.userData.state='placed'; R.scene.updateMatrixWorld(true);
      const sc=R.SCREWS.find(s=>s.k==='ret'&&s.n===1); sc.st='loose'; 
      const h=R.mkFakeHand('right'); h.active=true; const d=R.drvT10; const g=d.localToWorld(new T.Vector3(0,0,0)); h.pinch.copy(g); h.tipP=g.clone(); h.anchorQ.copy(d.getWorldQuaternion(new T.Quaternion()));
      h.hit=null; h.cand=d; let took=false; try { R.pinchStart(h); took = h.held===d; } catch(e) { return {err:String(e)}; }
      if(!took) return {notTaken:true, flash: R.S.flash && (R.S.flash.text||{}).en, can: R.canTake ? R.canTake(d,h) : 'n/a'};
      // hold the driver tilted 30 degrees, bit 2 cm beside and above the screw head
      const head=sc.g.getWorldPosition(new T.Vector3()); const q=new T.Quaternion().setFromEuler(new T.Euler(-Math.PI/2+0.5,0.3,0)); h.anchorQ.copy(q);
      const tipOff=new T.Vector3(0,0,-0.12); const want=head.clone().add(new T.Vector3(0.012,0.015,0.008));
      let perp=0, dist=1;
      for(let k=0;k<12;k++){ h.pinch.copy(want.clone().add(new T.Vector3(0,0.12,0))); h.tipP=h.pinch.clone(); await w(60);
        if (R.DRV ? R.DRV.drive : sc.st!=='done') { const ax=new T.Vector3(0,0,-1).applyQuaternion(d.getWorldQuaternion(new T.Quaternion())); const tipW=d.localToWorld(new T.Vector3(0,0,-0.12)); perp=Math.max(perp, ax.dot(new T.Vector3(0,-1,0))); dist=Math.min(dist, tipW.distanceTo(sc.g.getWorldPosition(new T.Vector3()))); } }
      for(let k=0;k<30 && sc.st!=='done';k++) await w(100);
      return { held: h.held===d, perp, dist, st: sc.st }; })()""")
    print("driver", r)
    ok(f"pencil driver: seats perpendicular on the screw (axis dot down = {r.get('perp')})", r.get("held") and r.get("perp", 0) > 0.995 and r.get("dist", 1) < 0.01)
    ok(f"pencil driver: drives the thumbscrew to torque with the hand ({r.get('st')})", r.get("st") == "done")
    # far from any screw, the driver follows the hand (no snap)
    r2 = pg.evaluate("""(async()=>{ const R=__R, T=R.THREE, w=ms=>new Promise(r=>setTimeout(r,ms)); const h=R.xrHands[R.xrHands.length-1], d=R.drvT10; const q=new T.Quaternion().setFromEuler(new T.Euler(-0.4,0.2,0)); h.anchorQ.copy(q); h.pinch.set(0,1.3,0.3); await w(300);
      const ax=new T.Vector3(0,0,-1).applyQuaternion(d.getWorldQuaternion(new T.Quaternion())), p=d.getWorldPosition(new T.Vector3()); return [ax.y, p.distanceTo(h.pinch)]; })()""")
    ok(f"pencil driver stays straight (tip down) with the hand tilted, and follows the hand ({r2})", r2[0] < -0.999 and r2[1] < 0.01)
    pg.evaluate("for (let i = 0; i < 30; i++) __R.setModule([__R.HOME,__R.LEARN,__R.GUIDED,__R.SOLO,__R.LEARN2,__R.GUIDED2,__R.SOLO2][i % 7])"); pg.wait_for_timeout(1000)
    ok("no errors", not errs); print(errs[:4])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
