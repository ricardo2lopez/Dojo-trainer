# Level 3 guided: the cable cartridges are taught first, step by step, including how to set the CC tool (tool, bit, Nm) on the left panel.
# Follows the guide only by what it points at: a panel button or a part. HALT: also wrong tool settings and out-of-order touches.
import re, sys, time, subprocess, os
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
srv = subprocess.Popen(["python3", "-m", "http.server", "8997"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
CDN = "/tmp/cdn/node_modules"
def cdn(route):
    u = route.request.url; m = re.search(r"npm/([^@/]+(?:/[^@/]+)?)@[^/]+/(.*)$", u) or re.search(r"npm/(three)@[^/]+/(.*)$", u)
    p = os.path.join(CDN, m.group(1), m.group(2)) if m else None
    if p and os.path.exists(p): route.fulfill(path=p, headers={"Access-Control-Allow-Origin": "*", "Content-Type": "application/javascript" if p.endswith("js") else "application/octet-stream"})
    else: route.abort()
FAILS = []
def ok(c, msg):
    print(("PASS " if c else "FAIL ") + msg)
    if not c: FAILS.append(msg)
STEP = r"""(async () => {
  const R = __R, M = R.FULLG, seen = [], btnSeen = [], noPt = [];
  const act = (o, name) => R.ACTS.find(a => a.userData.act.name === name && (a.parent === o || a.parent === o.parent && false));
  const run = (grp, name) => { const a = R.ACTS.find(x => x.userData.act.name === name && x.parent === grp); if (!a) throw new Error('no act ' + name); const u = a.userData.act; if (!u.can()) throw new Error('cannot ' + name); u.run({ kind: 'mouse' }); };
  for (let k = 0; k < 400; k++) {
    R.mainP.draw && R.mainP.dirty && R.mainP.draw();
    const n = M.fullNext(); if (!n || !/^cc/.test(n.k)) { return { seen, btnSeen, noPt, last: n && n.k, done: R.ccDone(), def: R.CC.def.map(d => d.k + ':' + d.id), tool: R.S.tool, turned: R.CC.turnedBack }; }
    if (seen[seen.length - 1] !== n.k) seen.push(n.k);
    if (n.k === 'ccWait') { await new Promise(r => setTimeout(r, 300)); continue; }
    if (!n.pt) noPt.push(n.k);
    const sel = { ccHand: 'tool_hand', ccTool: 'tool_ccdrv' }[n.k] || (n.k === 'ccBit' ? 'bit_' + /T\d+/.exec(n.t.en)[0] : n.k === 'ccNm' ? 'nm_' + /([\d.]+)\.$/.exec(n.t.en)[1] : null);
    if (sel) { btnSeen.push(sel); const b = R.mainP.buttons.find(x => x.id === sel); if (!b) throw new Error('button not drawn ' + sel); R.mainP.onClick ? M.onClick(sel) : R.toolClick(sel); continue; }
    const m = /CC(\d)/.exec(n.t.en), i = m ? +m[1] - 1 : -1, xb = /Cross bar (\d)/.exec(n.t.en), j = xb ? +xb[1] - 1 : -1;
    if (n.k === 'ccRing') run(R.CCG[i].g, 'ring');
    else if (n.k === 'ccHandles') run(R.CCG[i].g, 'handle');
    else if (n.k === 'ccPart' || n.k === 'ccFull') run(R.CCG[i].g, 'screws');
    else if (n.k === 'ccBarTake' || n.k === 'ccBarTq') run(R.XBG[j].g, 'xb');
    else if (n.k === 'ccLtTake' || n.k === 'ccLtTq') run(R.LTG.g, 'lt');
    else if (n.k === 'ccCover') run(R.CCG[i].cov, 'cover');
    else throw new Error('unknown ' + n.k);
    await new Promise(r => setTimeout(r, 60));
  }
  return { loop: true, seen };
})()"""
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 800}); c.route(re.compile(r"https://cdn\.jsdelivr\.net/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("http://127.0.0.1:8997/rack.html"); pg.wait_for_function("window.__R", timeout=120000); pg.wait_for_timeout(2500); pg.click("#bDesk"); pg.wait_for_timeout(1200)
    pg.evaluate("__R.setModule(__R.FULLG)"); pg.wait_for_timeout(1500)
    st = pg.evaluate("(()=>{const R=__R; return {mode:R.CC.mode, cc:R.CC.cc.map(c=>c.st), yaw:R.S.yawT}})()")
    ok(st['mode'] == 'stage' and all(x == 'stage' for x in st['cc']), f"guided starts with the 4 cartridges on the cart behind the rack {st}")
    OVL = """(()=>{ const R=__R,T=R.THREE; const box=o=>new T.Box3().setFromObject(o); const st=[['screw stand',R.screwStand],['hook stand',R.hookStand],['kit cart',R.kitCart],['step',R.stepPlat],['mainP',R.mainP.mesh],['sideP',R.sideP.mesh],['cart',R.cart],['lift',R.lift]];
      const mine=[...R.CCG.map((c,i)=>['CC'+(i+1),c.g]), ...R.XBG.map((x,j)=>['bar'+(j+1),x.g]), ['leak tray',R.LTG.g]]; const out=[];
      for (const [a,o] of mine) { const b=box(o); for (const [n,g] of st) if (g.visible && b.intersectsBox(box(g))) out.push(a+' x '+n); } return out; })()"""
    pg.wait_for_timeout(4000)
    ov = pg.evaluate(OVL); ok(not ov, f"level 3 guided: cartridges, bars and leak tray do not overlap any stand {ov}")
    pg.evaluate("(()=>{const M=__R.FULLG; M.phase='run'; M.start && M.start(); __R.S.esd.worn = true; })()"); pg.wait_for_timeout(1500)
    n0 = pg.evaluate("(()=>{const n=__R.FULLG.fullNext(); return n && {k:n.k, t:n.t.es, pt:!!n.pt}})()")
    ok(n0 and n0['k'] == 'ccRing' and n0['pt'], f"first guided step after ESD is the crane ring: {n0}")
    pg.evaluate("__R.MODS && 0"); 
    blk = pg.evaluate("(()=>{const R=__R; return R.FULLG.allow('grabSled', {})})()")
    ok(blk is not True and blk is not None, "trays blocked until the cartridges are done")
    # HALT: wrong settings on purpose: the guide must send you back to the right button
    pg.evaluate("(()=>{const R=__R; R.S.tool='ccdrv'; R.CC.tool={bit:'T10', nm:3.5}; })()"); pg.wait_for_timeout(300)
    n1 = pg.evaluate("(()=>{const n=__R.FULLG.fullNext(); return n && n.k})()")
    ok(n1 == 'ccHand', f"tool left on the CC tool: guide points to Hand first ({n1})")
    r = pg.evaluate(STEP, )
    print(r)
    seen = r.get('seen', [])
    for k in ['ccRing', 'ccHandles', 'ccTool', 'ccBit', 'ccNm', 'ccPart', 'ccBarTake', 'ccBarTq', 'ccFull', 'ccLtTake', 'ccLtTq', 'ccCover']:
        ok(k in seen, f"guide shows step {k}")
    ok(not r.get('noPt'), f"every step points somewhere {r.get('noPt')}")
    ok({'tool_ccdrv', 'bit_T25', 'bit_T10', 'nm_0.1', 'nm_3.5', 'nm_0.6'} <= set(r.get('btnSeen', [])), f"guide points at the CC tool, both bits and the 3 torques {sorted(set(r.get('btnSeen', [])))}")
    ok(r.get('done') and not r.get('def'), f"following the guide: rear done with no defect {r.get('def')}")
    pg.wait_for_timeout(1500)
    e = pg.evaluate("(()=>{const R=__R, n=R.FULLG.fullNext(); return {turned:R.CC.turnedBack, tool:R.S.tool, k:n&&n.k, allow:R.FULLG.allow('grabSled',{})}})()")
    ok(e['turned'] and e['tool'] == 'hand' and e['k'] and not e['k'].startswith('cc'), f"rack turns to the front, tool back to Hand, next step is the trays {e}")
    ok(e['allow'] is True or e['allow'] is None, f"trays allowed after the rear {e['allow']}")
    # Level 4 and solo are untouched
    pg.evaluate("__R.setModule(__R.FULL)"); pg.wait_for_timeout(800)
    ok(pg.evaluate("__R.CC.mode") == 'done', "level 3 solo: cartridges already installed (unchanged)")
    pg.evaluate("__R.setModule(__R.FULLT)"); pg.wait_for_timeout(800)
    ok(pg.evaluate("__R.CC.mode") == 'stage', "level 4: cartridges at the rear (unchanged)")
    pg.wait_for_timeout(4000); ov = pg.evaluate(OVL); ok(not ov, f"level 4: no overlap either {ov}")
    sv = pg.evaluate("""(()=>{ const R=__R,T=R.THREE; const box=o=>new T.Box3().setFromObject(o); const b=box(R.stepPlat); return [['screw stand',R.screwStand],['hook stand',R.hookStand],['kit cart',R.kitCart],['cart',R.cart],['lift',R.lift],['mainP',R.mainP.mesh]].filter(([n,g])=>g.visible && b.intersectsBox(box(g))).map(x=>x[0]); })()""")
    ok(not sv, f"level 4: the step platform at its new home touches nothing {sv}")
    miss = pg.evaluate("""(()=>{ const out=[]; for (const L of ['en','es']) for (const x of __R.ALL_SPEECH()) { const t = (x && x[L]) || ''; if (/cartridge|cartucho|cross bar|barra|leak tray|CC torque|Herramienta CC|dust cover|tapas de polvo|punta|the bit|newton/i.test(t) && !(window.VOICE_CLIPS[L] || {})[t.replace(/\s+/g,' ').trim()]) out.push(L + ': ' + t.slice(0, 50)); } return out; })()""")
    ok(not miss, f"every guided cartridge line has its recorded voice (no robot voice) {miss[:4]}")
    ok(not errs, f"no page errors {errs[:3]}")
    br.close()
srv.terminate()
print("FAILS", len(FAILS)); sys.exit(1 if FAILS else 0)
