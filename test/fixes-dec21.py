# Dec 21: module 2 parts never under another mesh (module 1 foam came back through the mesh merge), module visibility
# works on merged meshes, module 2 draws the finished module 1 parts merged, small labels drawn only when near.
exec(open('/home/claude/dojo-trainer/test/sled-hands.py').read().split("srv = subprocess")[0])
import subprocess, time, sys
srv = subprocess.Popen(["python3", "-m", "http.server", "8993"], cwd="/home/claude/dojo-trainer", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
FAILS = []
def ok(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c: FAILS.append(m)
BUR = """(()=>{ const R=__R,T=R.THREE,rc=new T.Raycaster(),out=[]; rc.layers.enableAll(); const vis=o=>{ for(let q=o;q;q=q.parent) if(!q.visible && q.name!=='__frozen') return false; return true; };
  R.scene.traverse(m=>{ if(m.name==='__frozen') m.raycast=T.Mesh.prototype.raycast; });
  for (const [k,o] of Object.entries(R.PARTS)) { if(!vis(o) || /^drv/.test(k) || !['home','kit','rest','on'].includes(o.userData.state)) continue; /* drivers stand in their holster cups on purpose */ const b=new T.Box3().setFromObject(o); if(b.isEmpty()) continue; const c=b.getCenter(new T.Vector3());
    for (const [dx,dz] of [[0,0],[-0.3,-0.3],[0.3,0.3]]) { const p=new T.Vector3(c.x+dx*(b.max.x-b.min.x), b.max.y+0.25, c.z+dz*(b.max.z-b.min.z)); rc.set(p,new T.Vector3(0,-1,0)); rc.far=0.25+(b.max.y-b.min.y)+0.002;
      const h=rc.intersectObject(R.scene,true).filter(x=>x.object.isMesh && x.object.layers.isEnabled(0) && (x.object.name==='__frozen' ? x.object.visible && vis(x.object.parent) : vis(x.object)) && !(x.object.material&&(x.object.material.depthTest===false||x.object.material.transparent)) && !/Tube/.test(x.object.geometry.type))[0];
      if (h) { let mine=false; for(let q=h.object;q;q=q.parent) if(q===o) mine=true; if(!mine && h.point.y > b.max.y + 0.003 && h.object.name==='__frozen') { out.push(k+' by '+(h.point.y-b.max.y).toFixed(3)); break; } } } }
  R.scene.traverse(m=>{ if(m.name==='__frozen') m.raycast=()=>{}; }); return out; })()"""
CALLS = "(()=>{ const R=__R; R.renderer.render(R.scene,R.camera); return R.renderer.info.render.calls; })()"
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width":1000,"height":700}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn); pg = c.new_page(); errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("http://127.0.0.1:8993/compute-sled.html", wait_until="load", timeout=240000); pg.wait_for_timeout(4500); pg.click("#bDesk"); pg.wait_for_timeout(1500)
    for mod in ['GUIDED2', 'SOLO2', 'GUIDED', 'SOLO', 'GUIDED2']:
        pg.evaluate(f"(()=>{{ const R=__R; R.setModule(R.{mod}); try{{ R.globalClick('start'); }}catch(e){{}} }})()"); pg.wait_for_timeout(2500)
        b = pg.evaluate(BUR); ok(not b, f"{mod}: no part buried under a bench mesh {b}")
        st = pg.evaluate("(()=>{ const R=__R; let foam=null; R.scene.traverse(m=>{ if(m.name==='__frozen'&&m.userData.members) m.userData.members.forEach(o=>{ const s=new R.THREE.Box3().setFromObject(o).getSize(new R.THREE.Vector3()); if(Math.abs(s.x-0.46)<0.01&&Math.abs(s.z-0.4)<0.01) foam=[o.userData.want, m.geometry.attributes.position?m.geometry.attributes.position.count:0]; }); }); const l1=[]; R.scene.traverse(o=>{ if(o.isMesh && !o.layers.isEnabled(0) && o.layers.isEnabled(1)) l1.push(o); }); return {foam, baked: !!R.BAKE.g, layer1: l1.length}; })()")
        two = mod.endswith('2')
        ok(st['foam'] and st['foam'][0] == (not two), f"{mod}: module 1 foam {'hidden' if two else 'shown'} {st['foam']}")
        ok(st['baked'] == two and (st['layer1'] > 0) == two, f"{mod}: finished module 1 parts merged only in module 2 {st}")
        cl = pg.evaluate(CALLS); ok(cl < (700 if two else 520), f"{mod}: draw calls {cl}")
    # picking still reaches a merged part (raycast on layer 1)
    hit = pg.evaluate("(()=>{ const R=__R,T=R.THREE,rc=new T.Raycaster(); rc.layers.enableAll(); const mb=R.PARTS.mb, c=new T.Box3().setFromObject(mb).getCenter(new T.Vector3()); rc.set(c.clone().add(new T.Vector3(0,0.3,0)), new T.Vector3(0,-1,0)); return rc.intersectObject(mb,true).length; })()")
    ok(hit > 0, f"module 2: the merged motherboard can still be hit by the pointer ({hit})")
    # labels: far ones not drawn, near ones drawn
    lab = pg.evaluate("(()=>{ const R=__R; const c=R.camera.getWorldPosition(new R.THREE.Vector3()); let near=0, far=0, bad=0; R.LABELS.forEach(m=>{ const d=m.getWorldPosition(new R.THREE.Vector3()).distanceTo(c), on=m.layers.isEnabled(0); if(d<m.userData.lodFar) { near++; if(!on) bad++; } else { far++; if(on) bad++; } }); return {near, far, bad}; })()")
    ok(lab['bad'] == 0 and lab['far'] > 0, f"labels drawn only when near enough to read {lab}")
    # AMC cable bracket: it covers the R-BB and DC-SCM places, so it goes back in module 2 after them
    pg.evaluate("(()=>{ const R=__R; R.setModule(R.GUIDED2); try{ R.globalClick('start'); }catch(e){} })()"); pg.wait_for_timeout(2500)
    st = pg.evaluate("""(()=>{ const R=__R, k2=R.STEPS2.map(s=>s.k), k1=R.STEPS.map(s=>s.k); return { amc: R.amc.userData.state, inSled: R.amc.parent===R.sledRoot, m1: k1.filter(k=>k==='amcI'||k==='amcF'), i: ['bbRS','dcsF','amcBI','amcBF','cAMC'].map(k=>k2.indexOf(k)) }; })()""")
    print(st)
    ok(st['amc'] == 'park' and not st['inSled'], f"module 2 starts with the AMC bracket outside the chassis {st['amc']}")
    ok(not st['m1'], "module 1 no longer puts the bracket back")
    i = st['i']; ok(all(x >= 0 for x in i[2:4]) and i[1] < i[2] < i[3] < i[4], f"module 2 order: DC-SCM, bracket in, bracket screws, AMC cable {i}")
    pg.evaluate("(()=>{ const R=__R; R.setModule(R.SOLO2); try{ R.globalClick('start'); }catch(e){} })()"); pg.wait_for_timeout(2500); pg.evaluate("(()=>{ try{ __R.wearStrap(); }catch(e){ __R.S && (__R.S.esd.worn=true); } })()"); pg.wait_for_timeout(500)
    r = pg.evaluate("""(async()=>{ const R=__R, T=R.THREE, w=ms=>new Promise(r=>setTimeout(r,ms)); const H=R.mkFakeHand('right'); const at=p=>{ H.pinch.copy(p); H.tipP=p.clone(); };
      const a=R.amc, out={}; at(a.localToWorld(new T.Vector3(0,0.02,0))); H.hit=null; H.cand=null; await w(80); R.pinchStart(H); await w(80); out.took = H.held===a;
      const off=a.worldToLocal(H.pinch.clone()); at(R.sledRoot.localToWorld(a.userData.target.pos.clone()).add(new T.Vector3(off.x,off.y,off.z))); await w(200); R.pinchEnd(H); await w(800); out.placed = a.userData.state;
      const b=R.bbR; at(b.localToWorld(new T.Vector3(0.019,0.002,0))); H.hit=null; H.cand=null; await w(80); R.pinchStart(H); await w(80); out.bbTook = H.held===b;
      const ob=b.worldToLocal(H.pinch.clone()); at(R.sledRoot.localToWorld(R.pinsPos(b)).add(ob)); await w(200); R.pinchEnd(H); await w(900); out.bbState = b.userData.state;
      at(a.localToWorld(new T.Vector3(0,0.02,0))); H.hit=null; H.cand=null; await w(80); out.dbg = { can: R.canTake(a,H), scr: R.SCREWS.filter(x=>x.k==='amc').map(x=>x.st), cand: (R.candidate(H)||{}).userData ? R.candidate(H).userData.part : String(R.candidate(H)), allow: (()=>{ try { return R.S ? 1 : 0; } catch(e){ return -1; } })() }; R.pinchStart(H); await w(80); out.retook = H.held===a; out.held = H.held && (H.held.userData.part||H.held.name); at(R.station.localToWorld(new T.Vector3(-0.3,1.1,-0.5))); await w(300); R.pinchEnd(H); await w(900); out.back = a.userData.state;
      return out; })()""")
    print(r)
    ok(r['took'] and r['placed'] == 'placed', f"the bracket can be put back in module 2 {r}")
    ok(r['bbTook'] and r['bbState'] in ('home', 'held'), f"with the bracket in, the R-BB cannot go in its place {r['bbState']}")
    ok(r['retook'] and r['back'] == 'park', f"the bracket with loose screws can be taken out again {r}")
    ok(not errs, f"no page errors {errs[:3]}")
    br.close()
srv.terminate()
print("FAILS", len(FAILS)); sys.exit(1 if FAILS else 0)
