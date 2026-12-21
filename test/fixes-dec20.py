# Needs: pip playwright; npm i three@0.160.0 in /tmp/cdn. HALT for the Dec 20 review:
# only Align (green frame) in every station, no Recenter; DIMM: the hidden board never shows and the latches turn when opened (merge by group);
# sled: no part hides or overlaps another from where you stand, the guided highlight is drawn on top and an arrow points; rack: no photos,
# tray labels never cover a port, every port has its cage, cartridge and bar screws show their torque state, brackets with pins, the WI opens the due step.
from playwright.sync_api import sync_playwright
import subprocess, time, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url.split("/npm/", 1)[-1]
    if u.startswith("three@0.160.0/") and os.path.isfile(NM + "/three/" + u[14:]): return route.fulfill(path=NM + "/three/" + u[14:], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8993"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
def page(br, f, desk=True):
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto(f"http://127.0.0.1:8993/{f}", wait_until="load", timeout=240000); pg.wait_for_timeout(4500)
    if desk:
        try: pg.click("#bDesk", timeout=4000); pg.wait_for_timeout(2000)
        except Exception: pass
    return c, pg, errs
CALLS = "(()=>{ const R=window.%s; R.renderer.info.reset(); R.renderer.render(R.scene, R.camera); return R.renderer.info.render.calls; })()"
OCCL = open('/tmp/l5t/two/occl.py').read().split('JS = r"""')[1].split('"""')[0] if False else None
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    for f in ["compute-sled.html", "inspection.html", "dimm.html"]:
        ok(f"{f}: no Recenter button, only Align like the rack", "btn('recenter'" not in open(f).read())
    # ---------- DIMM ----------
    c, pg, errs = page(br, "dimm.html")
    r = pg.evaluate("""(async()=>{ const D=__D, T=D.THREE, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
      const vis=o=>{ for(let q=o;q;q=q.parent) if(!q.visible) return false; return true; };
      D.globalClick('tSrv'); await w(300); let n=0; D.BTYPE.std.g.traverse(m=>{ if(m.isMesh && vis(m)) n++; }); D.station.children.forEach(m=>{ if(m.isMesh && m.name==='__frozen' && vis(m)) { const b=new T.Box3().setFromObject(m); const bz=D.board.getWorldPosition(new T.Vector3()); if (b.max.y > bz.y + 0.004 && b.max.x > bz.x - 0.2 && b.min.x < bz.x + 0.2 && b.max.z > bz.z - 0.16 && b.min.z < bz.z + 0.16) n++; } }); out.stdHidden = n;
      const turn = async (ty) => { D.globalClick(ty); await w(300); const so=D.sockets[0]; D.setLatch(so,0,0); D.setLatch(so,1,0); await w(100);
        const bb=()=>{ const b=new T.Box3(); so.latches[0].piv.traverse(m=>{ if(m.isMesh && vis(m)) b.expandByObject(m); }); return b; };
        const b0=bb(); D.setLatch(so,0,D.SOCK.LAT_OPEN); await w(100); const b1=bb(); return { moved: b0.max.distanceTo(b1.max) + b0.min.distanceTo(b1.min), empty: b0.isEmpty() }; };
      out.srv = await turn('tSrv'); out.std = await turn('tStd'); return out; })()""")
    print("dimm", json.dumps(r))
    ok(f"DIMM server: nothing of the hidden standard board shows ({r['stdHidden']} meshes)", r["stdHidden"] == 0)
    ok(f"DIMM: a latch you open turns where you see it, both boards (server {r['srv']}, standard {r['std']})", not r["srv"]["empty"] and r["srv"]["moved"] > 0.003 and not r["std"]["empty"] and r["std"]["moved"] > 0.003)
    ok("DIMM: no errors", not errs); print(errs[:3]); c.close()
    # ---------- sled ----------
    c, pg, errs = page(br, "compute-sled.html")
    JS = open('/tmp/l5t/two/occl.py').read().split('JS = r"""')[1].split('"""')[0]
    JO = open('/tmp/l5t/two/overlap.py').read().split('JS = """')[1].split('"""')[0]
    for m in ["GUIDED", "SOLO", "GUIDED2", "SOLO2"]:
        pg.evaluate(f"(()=>{{ const R=__R; R.setModule(R.{m}); try{{ R.globalClick('start'); }}catch(e){{}} }})()"); pg.wait_for_timeout(2500)
        hid = pg.evaluate(JS); ov = [x for x in pg.evaluate(JO)["out"] if all(t in x[0] + x[1] for t in []) and any(s in x[0] for s in ["(home)", "(kit)", "(rest)"]) and any(s in x[1] for s in ["(home)", "(kit)", "(rest)"])]
        ov = [x for x in ov if not (x[0].startswith('c') and x[1].startswith('c') and '(kit)' in x[0] and '(kit)' in x[1]) and not ('(rest)' in x[1] and x[1][:2] in ('qd', 'lp', 'uq', 'aq', 'al'))]
        ok(f"sled {m}: no part hidden from where you stand ({hid})", not hid)
        ok(f"sled {m}: no part lying on another on the bench ({ov})", not ov)
        a = pg.evaluate("(()=>{ const R=__R; let g=null; R.scene.children.forEach(o=>{ if(o.isGroup && o.children.length===2 && o.children[0].geometry && o.children[0].geometry.type==='ConeGeometry') g=o; }); return g ? g.visible : null; })()")
        if m.startswith("GUIDED"): ok(f"sled {m}: the guided arrow shows ({a})", a is True)
        else: ok(f"sled {m}: no arrow in Solo ({a})", a is False)
    ok("sled: guided highlight drawn over every part", "depthWrite: false, depthTest: false }); // drawn over everything" in open("compute-sled.html").read())
    ok("sled: no errors", not errs); print(errs[:3]); c.close()
    # ---------- rack ----------
    c, pg, errs = page(br, "rack.html")
    rk = open("rack.html").read()
    ok("rack: no tray photos left", "const PHOTO = {" not in rk and "photoInto(" not in rk)
    pg.evaluate("__R.setModule(__R.MODS.FULLT); __R.MODS.FULLT.start()"); pg.wait_for_timeout(2500)
    r = pg.evaluate("""(()=>{ const R=__R, T=R.THREE, out={bad:[], cages:0, ports:0};
      R.sleds.forEach(s=>{ const u=s.userData; s.updateMatrixWorld(true); const lab=s.children.find(o=>o.userData && o.userData.panel!==undefined && o.position.z>0.39 && o.geometry && o.geometry.type==='PlaneGeometry');
        u.ports.filter(P=>P.fam!=='qd').forEach(P=>{ out.ports++; });
        if (!lab) return; const lb=new T.Box3().setFromObject(lab), inv=s.matrixWorld.clone().invert(); lb.applyMatrix4(inv);
        u.ports.filter(P=>P.fam!=='qd').forEach(P=>{ const m=P.mesh, g=m.geometry.parameters, x0=P.local.x-g.width/2, x1=P.local.x+g.width/2, y0=P.local.y-g.height/2, y1=P.local.y+g.height/2;
          if (lb.max.x > x0 && lb.min.x < x1 && lb.max.y > y0 && lb.min.y < y1) out.bad.push(u.tag+':'+P.name); }); });
      return out; })()""")
    ok(f"rack: no tray label covers a port ({len(r['bad'])} of {r['ports']} ports: {r['bad'][:6]})", not r["bad"] and r["ports"] > 50)
    r = pg.evaluate("""(async()=>{ const R=__R, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
      const c=R.CCG[0], s=R.CC.cc[0]; out.n=c.sc.length; s.st='bay'; s.tq='none'; await w(300); out.loose=c.sc.every(k=>Math.abs(k.hd.position.z+0.007)<1e-6 && !k.dot.visible);
      s.tq='part'; await w(300); out.part=c.sc.every(k=>Math.abs(k.hd.position.z+0.004)<1e-6 && k.dot.visible && !k.stripe.visible);
      s.tq='full'; await w(300); out.full=c.sc.every(k=>k.dot.visible && k.stripe.visible);
      out.bar=R.XBG.every(x=>x.sc && x.sc.length===10); R.CC.xb[0].tq=true; await w(300); out.barFull=R.XBG[0].sc.every(k=>k.stripe.visible); R.CC.xb[0].tq=false; await w(200); out.barLoose=R.XBG[0].sc.every(k=>!k.stripe.visible);
      let br=0; R.rackRoot.children.forEach(g=>{ if(g.isGroup && g.children.length===4 && g.children.filter(m=>m.geometry && m.geometry.type==='CylinderGeometry').length===2) br++; }); out.brackets=br;
      // the WI opens the page of the step that is due when you touch a cartridge part
      s.st='stage'; s.tq='none'; R.S.esd.worn=true; const M=R.MODS.FULLT; M.wiPage=0; const ring=R.ACTS.find(a=>a.userData.act.name==='ring' && a.parent===c.g); R.ccWiFollow(ring.userData.act); const pgN=M.pages[M.wiPage]; out.wi = pgN && pgN.title.en; out.overview = M.pages.some(p=>/the 8 steps/.test(p.title.en));
      return out; })()""")
    print("rack", json.dumps(r))
    ok("rack: 8 captive screws per cartridge: out when loose, flush with a blue dot at 0.1 Nm, yellow stripe at 3.5 Nm", r["n"] == 8 and r["loose"] and r["part"] and r["full"])
    ok("rack: 10 screws per cross bar, yellow stripe when torqued; brackets with pins at the 3 bar heights", r["bar"] and r["barFull"] and r["barLoose"] and r["brackets"] >= 6)
    ok(f"rack: the WI has the 8 steps and opens the step that is due ({r['wi']})", r["overview"] and r["wi"] and "CC1" in r["wi"])
    ok("rack: no errors", not errs); print(errs[:3]); c.close()
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
