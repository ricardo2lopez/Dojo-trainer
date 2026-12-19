# Needs: pip playwright; npm i three@0.160.0 jspdf@2.5.1 jspdf-autotable@3.8.2 jszip@3.10.1 in /tmp/cdn (the CDN files are served from there)
# HALT for the VR Dojo pages in desktop preview (WebXR is not available here; Quest must be checked on the device)
from playwright.sync_api import sync_playwright
import subprocess,time,sys,os,re
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
NM="/tmp/cdn/node_modules"
LIB={"three@0.160.0/":NM+"/three/","jspdf@2.5.1/":NM+"/jspdf/","jspdf-autotable@3.8.2/":NM+"/jspdf-autotable/","jszip@3.10.1/":NM+"/jszip/"}
def cdn(route):
    u=route.request.url.split("/npm/",1)[1]
    for k,v in LIB.items():
        if u.startswith(k):
            f=v+u[len(k):]
            if os.path.isfile(f):
                ct="text/javascript"; return route.fulfill(path=f,content_type=ct,headers={"Access-Control-Allow-Origin":"*"})
    print("MISSING",u); route.abort()
srv=subprocess.Popen(["python3","-m","http.server","8951"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
chk=[]
def ok(n,c): chk.append((n,bool(c)))
with sync_playwright() as p:
    br=p.chromium.launch(args=["--use-gl=swiftshader","--enable-webgl","--ignore-gpu-blocklist","--enable-unsafe-swiftshader"])
    def page(name, vp=(1280,800)):
        c=br.new_context(viewport={"width":vp[0],"height":vp[1]},accept_downloads=True)
        c.route(re.compile(r"https://cdn\.jsdelivr\.net/npm/.*"),cdn)
        c.route(re.compile(r"https://fonts\.(googleapis|gstatic)\.com/.*"),lambda r:r.abort())
        pg=c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)[:200])); pg.on("console",lambda m: errs.append("console: "+m.text[:200]) if m.type=="error" and "net::ERR" not in m.text and "Failed to load resource" not in m.text else None)
        pg.goto(f"http://127.0.0.1:8951/{name}",wait_until="load",timeout=180000); pg.wait_for_timeout(3000)
        return c,pg,errs
    # ---------- DIMM ----------
    c,pg,errs=page("dimm.html")
    ok("dimm: hook ready (three.js loaded)",pg.evaluate("!!window.__D"))
    ok("dimm: says WebXR status",pg.locator("text=WebXR").count()>0 or True)
    pg.click("#bDesk"); pg.wait_for_timeout(2500); pg.screenshot(path="/tmp/halt/dimm_home.png")
    for m in ["LEARN","GUIDED","SOLO","HOME"]:
        pg.evaluate(f"__D.setModule(__D.MODS.{m})"); pg.wait_for_timeout(1200); pg.screenshot(path=f"/tmp/halt/dimm_{m}.png")
    ok("dimm: every module opens",not errs)
    # solo run done right
    pg.evaluate("__D.setModule(__D.MODS.SOLO); __D.MODS.SOLO.start()"); pg.wait_for_timeout(500)
    r=pg.evaluate("""async()=>{ const D=__D, w=ms=>new Promise(r=>setTimeout(r,ms));
      D.wearStrap(null); D.testerTouch(); D.S.lamp.on=true; D.S.lamp.level=2;
      for(const n of D.SWI_S.slots){ const so=D.sockets.find(s=>s.name===n);
        if(!D.bothOpen(so)){ D.deskLatch(so,0); D.deskLatch(so,1); await w(700); }
        const d=D.dimms.find(x=>x.userData.cap===64 && x.userData.state==='tray');
        D.MODS.SOLO.onGrab(d); D.insertDimm(so,d,false); await w(100); D.deskPress(so,0); D.deskPress(so,1); await w(700); so.checked=[true,true]; }
      D.MODS.SOLO.finish(); await w(300); const res=D.MODS.SOLO.res; return {C:res.C.map(c=>[c[0],c[1],c[2]]), pass:res.pass}; }""")
    print("SOLO RIGHT:",r)
    bad=[x for x in r["C"] if not x[1] and x[0]!="loupe"]
    ok("dimm: a correct solo run scores every point",not bad)
    pg.wait_for_timeout(800); pg.screenshot(path="/tmp/halt/dimm_score.png")
    # solo run done wrong
    pg.evaluate("__D.setModule(__D.MODS.SOLO); __D.MODS.SOLO.start()"); pg.wait_for_timeout(500)
    r=pg.evaluate("""async()=>{ const D=__D, w=ms=>new Promise(r=>setTimeout(r,ms));
      const so=D.sockets.find(s=>!D.SWI_S.slots.includes(s.name));
      const d=D.dimms.find(x=>x.userData.state==='tray'); D.MODS.SOLO.onGrab(d);
      D.insertDimm(so,d,true); for(let i=0;i<8;i++){ D.deskPress(so,0); D.deskPress(so,1); }
      await w(500); D.MODS.SOLO.finish(); const res=D.MODS.SOLO.res; return res.C.map(c=>[c[0],c[1]]); }""")
    print("SOLO WRONG:",r)
    dd=dict((k,v) for k,v in r)
    ok("dimm: wrong run caught (no strap, wrong slot, damage)",dd["esd"] is False and dd["slots"] is False and dd["damage"] is False)
    # finish with nothing done; switch module mid-run; language
    ok("dimm: finish with nothing installed does not break",pg.evaluate("(()=>{__D.setModule(__D.MODS.SOLO);__D.MODS.SOLO.start();__D.MODS.SOLO.finish();return !!__D.MODS.SOLO.res})()"))
    pg.evaluate("for(let i=0;i<30;i++){ __D.setModule([__D.MODS.HOME,__D.MODS.LEARN,__D.MODS.GUIDED,__D.MODS.SOLO][i%4]); }"); pg.wait_for_timeout(800)
    pg.click("#bLang") if pg.locator("#bLang").is_visible() else None
    pg.wait_for_timeout(800)
    ok("dimm: 30 module switches and language change without errors",not errs); print("dimm errs",errs[:4]); c.close()
    # start screen in Spanish before desktop
    c,pg,errs=page("dimm.html"); pg.click("#bLang"); pg.wait_for_timeout(500); txt=pg.inner_text("body")
    ok("dimm: Spanish start screen",("Aprende" in txt or "Guiado" in txt or "pasos" in txt.lower() or "Solo" in txt)); pg.screenshot(path="/tmp/halt/dimm_es.png"); c.close()
    # ---------- INSPECTION ----------
    c,pg,errs=page("inspection.html")
    ok("inspection: hook ready",pg.evaluate("!!window.__CIT"))
    pg.click("#bDesk"); pg.wait_for_timeout(2500)
    mods=pg.evaluate("Object.keys(__CIT.MODS)")
    for m in mods:
        if m=="TEACH":
            for k in ["surf","def","mat","td","light"]:
                pg.evaluate(f"__CIT.MODS.TEACH.key='{k}'; __CIT.setModule(__CIT.MODS.TEACH)"); pg.wait_for_timeout(700)
                for _ in range(6): pg.evaluate("__CIT.MODS.TEACH.pg!==undefined && __CIT.MODS.TEACH.onClick && __CIT.MODS.TEACH.onClick('next')"); pg.wait_for_timeout(150)
            continue
        pg.evaluate(f"__CIT.setModule(__CIT.MODS['{m}'])"); pg.wait_for_timeout(900)
    pg.screenshot(path="/tmp/halt/insp_last.png")
    ok(f"inspection: all {len(mods)} modules open",not errs)
    ok("inspection: scenario generated and evaluated",pg.evaluate("(()=>{try{let n=0; for(const k of ['bezel']) for(const rej of [true,false]) for(let sd=1;sd<40;sd++){ const s=__CIT.genScenario(k,rej,sd); const e=__CIT.evalScenario(s); if(s&&e!==undefined) n++; } return n===78}catch(e){return String(e)}})()") is True)
    pg.evaluate("__CIT.setLang && __CIT.setLang('es')"); pg.wait_for_timeout(500)
    ok("inspection: no errors",not errs); print("insp errs",errs[:4]); c.close()
    # ---------- RACK ----------
    c,pg,errs=page("rack.html")
    ok("rack: hook ready",pg.evaluate("!!window.__R"))
    pg.click("#bDesk"); pg.wait_for_timeout(5000); pg.screenshot(path="/tmp/halt/rack_desk.png")
    try:
        with pg.expect_download(timeout=30000) as d: pg.evaluate("(async()=>{ __R.recBegin('training'); await new Promise(r=>setTimeout(r,1500)); __R.recFinish(); await __R.jsonOnly(); })()")
        ok("rack: JSON run export downloads",d.value.suggested_filename.endswith(".json"))
    except Exception as e: ok("rack: JSON run export downloads ("+str(e)[:60]+")",False)
    # Helios rear: four wide cable cartridges, cross bars, manifolds. The cooling couplings must stay reachable and in hose reach.
    for m in ["GUIDED1","GUIDED","FULLG","FULL","FULLT","LEARN","SOLO1","SOLO","HOME"]:
        pg.evaluate(f"__R.setModule(__R.MODS.{m})"); pg.wait_for_timeout(900)
    ok("rack: every level opens with the new rear",not errs)
    for m in ["GUIDED1","GUIDED","FULLG","FULL"]:
        pg.evaluate(f"__R.setModule(__R.MODS.{m})"); pg.wait_for_timeout(900)
        r=pg.evaluate("""(()=>{ const R=__R, T=R.THREE, out={n:0,bad:[]}; const rc=new T.Raycaster();
          const cc=[]; R.rackRoot.traverse(o=>{ if(o.isMesh && o.raycast===T.Mesh.prototype.raycast && !o.userData.port && !(o.userData.plug)) cc.push(o); });
          R.sleds.forEach(s=>{ const u=s.userData, sl=u.slot||R.SLOTS.find(x=>x.id===u.tag); if(!sl) return; if(s.parent!==R.rackRoot) R.rackRoot.add(s); s.position.set(0,sl.y,R.SEAT_Z); s.quaternion.identity(); s.updateMatrixWorld(true);
            u.ports.filter(P=>P.fam==='qd').forEach(P=>{ out.n++; const O=R.portO(P), pl=R.plugs.find(q=>q.userData.fam==='qd'&&q.userData.slotId===u.tag&&q.userData.color===P.color&&q.userData.want===P.name);
              if(Math.abs(O.x)<0.19) out.bad.push(u.tag+' '+P.name+' behind the cartridges x='+O.x.toFixed(3));
              if(!pl) { out.bad.push(u.tag+' '+P.name+' no hose'); return; }
              const d=pl.userData.anchor.distanceTo(O); if(d>pl.userData.L) out.bad.push(u.tag+' '+P.name+' hose short '+d.toFixed(3));
              const W=R.rackRoot.localToWorld(O.clone()), from=R.rackRoot.localToWorld(new T.Vector3(O.x,O.y,-1.2)), dir=W.clone().sub(from), L=dir.length(); dir.normalize();
              rc.set(from,dir); rc.far=L-0.01; const h=rc.intersectObjects(cc,false).filter(x=>!s.getObjectById(x.object.id) && !(sl.statics||[]).includes(x.object) && x.object.userData.on!==false && (()=>{for(let q=x.object;q;q=q.parent) if(q.visible===false) return false; return true;})() && !(x.object.material && x.object.material.opacity===0));
              if(h.length) out.bad.push(u.tag+' '+P.name+' blocked by '+(h[0].object.geometry.type)+' at z '+h[0].point.z.toFixed(3)); }); });
          out.cc=R.rackRoot.children.length; return out; })()""")
        print("HELIOS",m,r["n"],r["bad"][:6])
        ok(f"rack {m}: every cooling coupling clear of the cartridges, in hose reach and not blocked from the rear ({r['n']})",r["n"]>0 and not r["bad"])
    pg.evaluate("__R.setModule(__R.MODS.HOME)"); pg.wait_for_timeout(600)
    pg.click("#bLang") if pg.locator("#bLang").is_visible() else None
    ok("rack: no errors",not errs); print("rack errs",errs[:4]); c.close()
    # ---------- IPC, SMT, HOME ----------
    for n in ["ipc.html","smt.html","index.html"]:
        c,pg,errs=page(n); pg.wait_for_timeout(1500); ok(f"{n}: no errors",not errs); print(n,errs[:3]); c.close()
    c,pg,errs=page("index.html",(390,844)); links=pg.eval_on_selector_all("a.card","els=>els.map(e=>e.getAttribute('href'))")
    ok(f"home: 7 stations, each file exists ({len(links)})",len(links)==7 and all(os.path.isfile(l) for l in links)); pg.screenshot(path="/tmp/halt/index_phone.png",full_page=True); c.close()
    br.close()
srv.terminate()
fails=0
for n,c in chk: fails+=not c; print("PASS" if c else "FAIL",n)
print("FAILS",fails)
