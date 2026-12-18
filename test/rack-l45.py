# Needs: pip playwright; npm i three@0.160.0 jspdf@2.5.1 jspdf-autotable@3.8.2 jszip@3.10.1 in /tmp/cdn (the CDN files are served from there)
# HALT for rack.html level 4 (cable cartridges with the hands) and level 5 (repair with random faults), desktop preview.
# Level 4: the right sequence passes every cartridge check; wrong bit, wrong torque, full before partial, cover too early and servers before the cartridges are caught.
# Level 5: many random racks repaired by a solver that follows the SOP must score every check; wrong repairs (no test, good part, power on, no retest) must be caught.
from playwright.sync_api import sync_playwright
import subprocess, time, sys, os, re, json
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NM = "/tmp/cdn/node_modules"
LIB = {"three@0.160.0/": NM + "/three/", "jspdf@2.5.1/": NM + "/jspdf/", "jspdf-autotable@3.8.2/": NM + "/jspdf-autotable/", "jszip@3.10.1/": NM + "/jszip/"}
RUNS = int(os.environ.get("L5_RUNS", "30"))
def cdn(route):
    u = route.request.url.split("/npm/", 1)[1]
    for k, v in LIB.items():
        if u.startswith(k) and os.path.isfile(v + u[len(k):]): return route.fulfill(path=v + u[len(k):], content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"})
    route.abort()
srv = subprocess.Popen(["python3", "-m", "http.server", "8963"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
chk = []
def ok(n, c): chk.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n, flush=True)
H = r"""
window.__H = (() => {
  const R = __R, T = R.THREE, w = ms => new Promise(r => setTimeout(r, ms)), m = R.mouse;
  const until = async (f, ms = 15000) => { const t0 = Date.now(); while (!f()) { if (Date.now() - t0 > ms) throw new Error('timeout ' + f); await w(50); } };
  const act = (name, pred) => R.ACTS.find(a => a.userData.act.name === name && pred(a));
  const run = a => { if (!a) throw new Error('no act'); if (!R.canTake(a, m)) return false; R.deskHit({ kind: 'act', obj: a }); return true; };
  const ccAct = (i, name) => act(name, a => { let q = a; while (q && q !== R.CCG[i].g) q = q.parent; return !!q; });
  const tool = (t, bit, nm) => { R.toolClick('tool_' + t); if (bit) R.toolClick('bit_' + bit); if (nm != null) R.toolClick('nm_' + nm); };
  const esd = () => { if (!R.S.esd.worn) R.deskHit({ kind: 'strap' }); };
  const unplug = pl => { const u = pl.userData, P = u.port; if (!P) return; P.occupant = null; u.port = null; R.setLed(P); u.tugged = false; if (u.jumper) { u.state = 'dangle'; } else R.plugHome(pl); };
  const plug = (pl, P) => { R.latchPlug(pl, P); pl.userData.tugged = true; };
  const home = (pl) => R.portOf(pl.userData.slotId, pl.userData.want);
  // level 4: cartridges with the right sequence (errors: list of mistakes to make on purpose)
  async function l4(errs = []) {
    esd(); const E = new Set(errs);
    if (E.has('serverFirst')) { const r = R.MODS.FULLT.allow('grabSled', {}); window.__l4block = r !== true; }
    for (let i = 0; i < 4; i++) { tool('hand'); run(ccAct(i, 'ring')); await until(() => R.CC.cc[i].st === 'hung'); run(ccAct(i, 'handle')); await until(() => R.CC.cc[i].st === 'bay'); }
    if (E.has('coverEarly')) { tool('hand'); run(ccAct(0, 'cover')); }
    if (E.has('wrongBit')) { tool('ccdrv', 'T10', 0.1); run(ccAct(0, 'screws')); }
    if (E.has('fullFirst')) { tool('ccdrv', 'T25', 3.5); run(ccAct(1, 'screws')); }
    tool('ccdrv', 'T25', 0.1); for (let i = 0; i < 4; i++) run(ccAct(i, 'screws'));
    tool('hand'); for (let j = 0; j < 3; j++) { run(R.ACTS.find(a => a.userData.act.name === 'xb' && a.parent === R.XBG[j].g)); await until(() => R.CC.xb[j].st === 'on'); }
    if (E.has('xbWrongNm')) { tool('ccdrv', 'T10', 0.6); run(R.ACTS.find(a => a.userData.act.name === 'xb' && a.parent === R.XBG[0].g)); }
    tool('ccdrv', 'T10', 3.5); for (let j = 0; j < 3; j++) run(R.ACTS.find(a => a.userData.act.name === 'xb' && a.parent === R.XBG[j].g));
    tool('ccdrv', 'T25', 3.5); for (let i = 0; i < 4; i++) run(ccAct(i, 'screws'));
    tool('hand'); run(act('lt', () => true)); await until(() => R.CC.lt.st === 'on');
    tool('ccdrv', 'T10', 0.6); run(act('lt', () => true));
    tool('hand'); for (let i = 0; i < 4; i++) if (R.CC.cc[i].cover) run(ccAct(i, 'cover'));
    return { done: R.ccDone(), allowSlot: R.MODS.FULLT.allow('slot', {}) === true, checks: R.MODS.FULLT.checks().filter(c => c[0].startsWith('cc')).map(c => [c[0], c[1]]), def: R.CC.def.map(d => d.k) };
  }
  // level 5: a solver that follows the SOP; mist = mistakes to make on purpose
  const trays = () => R.sleds;
  const pwrOff = T => R.plugsOf(T).filter(p => p.userData.fam === 'pwr' && p.userData.state === 'latched').map(p => { unplug(p); return p; });
  const pwrBack = L => L.forEach(p => plug(p, home(p)));
  const lever = s => run(R.ACTS.find(a => a.userData.act.name === 'lever' && a.parent === s));
  const trayAct = s => R.ACTS.find(a => a.userData.act.name === 'tray' && a.parent === s);
  const hit = (t, o) => { tool(t); return R.MODS.REPAIR.toolHit(o); };
  async function allOut() { tool('hand'); const L = []; for (const s of trays()) { L.push(...pwrOff(s.userData.tag)); if (s.userData.half) lever(s); if (!s.userData.diseng) lever(s); } return L; }
  async function allIn(L) { tool('hand'); for (const s of trays()) if (s.userData.diseng) lever(s); pwrBack(L); }
  async function ccWork(i, replace) {
    const L = await allOut(); tool('hand');
    for (let j = 0; j < 3; j++) { run(R.ACTS.find(a => a.userData.act.name === 'xb' && a.parent === R.XBG[j].g)); await until(() => R.CC.xb[j].st === 'stage'); }
    tool('loupe'); run(ccAct(i, 'ccBody'));
    if (replace) { tool('hand'); run(ccAct(i, 'ring')); tool('replace'); run(ccAct(i, 'ccBody')); await until(() => R.CC.cc[i].st === 'hung', 20000); tool('hand'); run(ccAct(i, 'handle')); await until(() => R.CC.cc[i].st === 'bay'); }
    tool('ccdrv', 'T25', 0.1); run(ccAct(i, 'screws'));
    tool('hand'); for (let j = 0; j < 3; j++) { run(R.ACTS.find(a => a.userData.act.name === 'xb' && a.parent === R.XBG[j].g)); await until(() => R.CC.xb[j].st === 'on'); }
    tool('ccdrv', 'T10', 3.5); for (let j = 0; j < 3; j++) run(R.ACTS.find(a => a.userData.act.name === 'xb' && a.parent === R.XBG[j].g));
    tool('ccdrv', 'T25', 3.5); run(ccAct(i, 'screws'));
    tool('hand'); if (R.CC.cc[i].cover) run(ccAct(i, 'cover'));
    await allIn(L);
  }
  async function screwFix(sc) {
    const bin = R.SCREWBINS.find(b => b.userData.type === sc.sled.userData.screwType);
    if (sc.driven && sc.res && !sc.res.ok) { R.deskHit({ kind: 'driver' }); R.deskHit({ kind: 'screw', screw: sc }); await until(() => !R.DRV.drive, 20000); R.deskHit(null); }
    if (sc.removed) { R.deskHit({ kind: 'screwBin', obj: bin }); R.deskHit({ kind: 'screw', screw: sc }); }
    if (!sc.driven || (sc.res && !sc.res.ok)) { R.deskHit({ kind: 'driver' }); R.deskHit({ kind: 'screw', screw: sc }); await until(() => !R.DRV.drive, 20000); R.deskHit(null); }
  }
  async function fix(f, mist) {
    const R5 = R.R5, tg = f.tgt;
    const plugL = L => R.plugs.find(p => p.userData.label === L);
    switch (f.k) {
      case 'qdOpen': case 'cableOpen': case 'pwrOpen': { const p = plugL(tg); tool('loupe'); R.MODS.REPAIR.toolHit(p); plug(p, p.userData.port); break; }
      case 'hoseSwap': case 'dataSwap': { const n = f.k === 'hoseSwap' ? ['QB', 'QR'] : ['P1', 'P2']; const L = f.k === 'hoseSwap' ? pwrOff(tg) : []; const ps = R.plugsOf(tg).filter(p => n.includes(p.userData.want)); ps.forEach(unplug); ps.forEach(p => plug(p, home(p))); pwrBack(L); break; }
      case 'jmpColor': { const [T, n] = tg.split(' '), P = R.portOf(T, n), j = P.occupant, mt = j.userData.mate, Pb = mt.userData.port, col = R.S.plan[tg].color; unplug(j); unplug(mt); R.rackRoot.remove(j); R.rackRoot.remove(mt); if (j.userData.cable) R.rackRoot.remove(j.userData.cable); R.plugs.splice(R.plugs.indexOf(j), 1); R.plugs.splice(R.plugs.indexOf(mt), 1);
        const A = R.makeJumper(col, R.HOOKS.find(h => h.userData.color === col)); plug(A, P); plug(A.userData.mate, Pb); break; }
      case 'cableBad': { const p = plugL(tg); if (!mist.has('noEvidence')) hit('tester', p); unplug(p); hit('replace', p); plug(p, home(p)); break; }
      case 'hoseLeak': { const p = plugL(tg), T = p.userData.slotId; if (!mist.has('noEvidence')) hit('leak', p); const L = mist.has('hotWork') ? [] : pwrOff(T); unplug(p); hit('replace', p); plug(p, home(p)); pwrBack(L); break; }
      case 'maniLeak': { const sd = /Supply/.test(tg) ? 'L' : 'R', ma = R.ACTS.find(a => a.userData.act.name === 'mani' && Math.sign(a.position.x) === (sd === 'L' ? -1 : 1)), va = R.ACTS.find(a => a.userData.act.name === 'valve' && Math.sign(a.position.x) === (sd === 'L' ? -1 : 1));
        if (!mist.has('noEvidence')) { tool('leak'); run(ma); } tool('hand'); run(va); tool('replace'); run(ma); tool('hand'); run(va); break; }
      case 'trayLeak': { const s = R.trayOf(tg); tool('leak'); if (!mist.has('noEvidence')) run(trayAct(s)); const all = R.plugs.filter(p => p.userData.port && p.userData.port.sled === s), back = all.map(p => [p, p.userData.port]); all.forEach(unplug);
        tool('replace'); run(trayAct(s)); await until(() => !R.R5.bad.has('tray:' + tg) && Math.abs(s.position.z - R.SEAT_Z) < 1e-4, 20000); back.forEach(([p, P]) => plug(p, P)); R.MODS.REPAIR.onClick('cu_' + tg); break; }
      case 'seat': { const s = R.trayOf(tg); tool('loupe'); run(trayAct(s)); tool('hand'); lever(s); break; }
      case 'pins': await ccWork(+tg.slice(2) - 1, true); break;
      case 'cover': await ccWork(+tg.slice(2) - 1, false); break;
      case 'screwOut': case 'screwNok': { const [T, n] = tg.replace('#', '').split(' '), sc = R.trayOf(T).userData.screws.find(x => x.seq === +n); await screwFix(sc); break; }
      case 'xbLoose': tool('ccdrv', 'T10', 3.5); run(R.ACTS.find(a => a.userData.act.name === 'xb' && a.parent === R.XBG[+tg.slice(2) - 1].g)); break;
      case 'ltLoose': tool('ccdrv', 'T10', 0.6); run(R.ACTS.find(a => a.userData.act.name === 'lt')); break;
      case 'fwOld': R.MODS.REPAIR.onClick('cu_' + tg); break;
      case 'bios': R.MODS.REPAIR.onClick('cf_' + tg); break;
      case 'profile': R.MODS.REPAIR.onClick('cp_' + tg); break;
    }
  }
  async function l5(mistakes = [], keep) {
    const mist = new Set(mistakes), M = R.MODS.REPAIR; R.S.operator = R.S.operator || 'Halt Test'; if (!keep) R.setModule(M); M.onClick('fstart'); esd();
    const F = M === R.S.module ? R.R5.faults.slice() : []; const order = F.slice().sort((a, b) => (['pins', 'cover'].includes(a.k) ? 1 : 0) - (['pins', 'cover'].includes(b.k) ? 1 : 0));
    if (mist.has('nff')) { const p = R.plugs.find(q => q.userData.fam === 'fib' && q.userData.state === 'latched' && !R.R5.bad.has('cable:' + q.userData.label)); hit('tester', p); unplug(p); hit('replace', p); plug(p, home(p)); }
    if (mist.has('hotPull')) { const s = R.sleds.find(x => R.plugsOf(x.userData.tag).some(p => p.userData.fam === 'pwr' && p.userData.state === 'latched') && !x.userData.half); tool('hand'); lever(s); lever(s); }
    for (const f of order) await fix(f, mist);
    if (!mist.has('noRetest')) { M.onClick('rt_script'); M.onClick('rdiag'); await until(() => M.diagT == null, 20000); R.startPressure(); await until(() => R.S.press.state !== 'run', 20000); R.startLink(); await until(() => R.S.link.state !== 'run', 20000); }
    const script = R.R5.script.filter(l => l.bad).map(l => l.sys + ' ' + l.txt.en), press = R.S.press.res.map(r => r.en), link = R.S.link.res.map(r => r.en);
    M.finish(); return { faults: F.map(f => f.k + ':' + f.tgt), unfixed: F.filter(f => !f.fixed()).map(f => f.k + ':' + f.tgt), C: M.res.C.map(c => [c[0], c[1], c[2].en]), script, press, link, parts: R.R5.parts.length };
  }
  return { l4, l5, until, w };
})();
"""
with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    c = br.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True); c.route(re.compile(r"https://cdn\.jsdelivr\.net/npm/.*"), cdn)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("console", lambda m: errs.append("console: " + m.text[:200]) if m.type == "error" and "net::ERR" not in m.text else None)
    pg.goto("http://127.0.0.1:8963/rack.html", wait_until="load", timeout=180000); pg.wait_for_timeout(3000); pg.click("#bDesk"); pg.wait_for_timeout(2500)
    pg.evaluate("__R.S.operator = 'Halt Test'"); pg.add_script_tag(content=H)
    # ---------- level 4 ----------
    pg.evaluate("__R.setModule(__R.MODS.FULLT); __R.MODS.FULLT.start()"); pg.wait_for_timeout(800)
    blocked = pg.evaluate("__R.MODS.FULLT.allow('slot', {}) !== true && __R.MODS.FULLT.allow('grabSled', {}) !== true")
    ok("L4: servers cannot go in before the cable cartridges", blocked)
    r = pg.evaluate("__H.l4([])"); print("L4 right:", r)
    ok("L4: right sequence completes the cartridges and opens the slots", r["done"] and r["allowSlot"])
    ok("L4: right sequence passes every cartridge check", all(x[1] for x in r["checks"]) and not r["def"])
    pages = pg.evaluate("(()=>{const M=__R.MODS.FULLT; M.pages=null; M.side(__R.sideP); return [M.pages.length, M.pages.slice(0,10).filter(p=>__R.pageDone(p)).length]})()")
    ok(f"L4: the work instruction has the 10 cartridge pages first, all done ({pages})", pages[1] == 10)
    pg.evaluate("__R.setModule(__R.MODS.FULLT); __R.MODS.FULLT.start()"); pg.wait_for_timeout(800)
    r = pg.evaluate("__H.l4(['coverEarly','wrongBit','fullFirst','xbWrongNm'])"); print("L4 wrong:", r)
    d = dict((k, v) for k, v in r["checks"])
    ok("L4: wrong bit and wrong torque caught", d["ccTool"] is False and r["def"].count("tool") >= 2)
    ok("L4: full torque before partial caught", d["ccSeq"] is False)
    ok("L4: dust cover off too early caught", d["ccCover"] is False)
    ok("L4: no errors", not errs); print(errs[:4])
    # ---------- level 5: random racks, repaired right ----------
    seen, bad = {}, []
    for k in range(RUNS):
        t0 = time.time(); r = pg.evaluate("__H.l5([])"); print(f"run {k+1}: {time.time()-t0:.0f}s {r['faults']} fails={[c[0] for c in r['C'] if not c[1]]}", flush=True)
        for f in r["faults"]: seen[f.split(":")[0]] = seen.get(f.split(":")[0], 0) + 1
        fails = [c for c in r["C"] if not c[1]]
        if fails or r["unfixed"]: bad.append({"faults": r["faults"], "unfixed": r["unfixed"], "fails": fails, "script": r["script"][:4], "press": r["press"][:3], "link": r["link"][:3]})
    print("fault types seen:", json.dumps(seen, sort_keys=True))
    for b in bad[:6]: print("BAD RUN:", json.dumps(b))
    ok(f"L5: {RUNS} random racks (1-5 faults) repaired by the SOP pass every check", not bad)
    ok(f"L5: the catalog shows up ({len(seen)} of 20 fault types in {RUNS} runs)", len(seen) >= min(20, RUNS // 2))
    # the script names symptoms, not causes
    leak = pg.evaluate("(()=>{ const M=__R.MODS.REPAIR; let words=0; for(let i=0;i<25;i++){ __R.setModule(M); const txt=__R.R5.script.map(l=>l.txt.en).join(' '); if(/bent|crack|cover|weld|stripped|swapped|crossed|not clicked|loose/i.test(txt)) words++; } return words; })()")
    ok("L5: the test script never names the cause (25 racks)", leak == 0)
    # ---------- level 5: wrong repairs are caught ----------
    def wrong(m, check, pre):
        r = pg.evaluate(f"""(async()=>{{ const R=__R, M=R.MODS.REPAIR; let n=0; R.setModule(M); while(!({pre}) && n++<80) R.setModule(M); return __H.l5({json.dumps(m)}, true); }})()""")
        d = dict((c[0], c[1]) for c in r["C"]); print("WRONG", m, r["faults"], [c for c in r["C"] if not c[1]])
        return d.get(check) is False
    ok("L5: a good part replaced is caught (no fault found, cost)", wrong(["nff"], "nff", "true"))
    ok("L5: a server pulled with power on is caught (safety)", wrong(["hotPull"], "safe", "true"))
    ok("L5: a spare with no test first is caught (evidence)", wrong(["noEvidence"], "evid", "__R.R5.faults.some(f=>['cableBad','hoseLeak','maniLeak','trayLeak'].includes(f.k))"))
    ok("L5: a hose changed with the server powered is caught (safety)", wrong(["hotWork"], "safe", "__R.R5.faults.some(f=>f.k==='hoseLeak')"))
    ok("L5: no retest after the last change is caught", wrong(["noRetest"], "retest", "true"))
    # report
    try:
        with pg.expect_download(timeout=60000) as dl: pg.evaluate("__R.r5Report()")
        f = dl.value.path(); import zipfile; z = zipfile.ZipFile(f); names = z.namelist(); js = json.loads(z.read([n for n in names if n.endswith('.json')][0]))
        ok(f"L5: report ZIP with PDF and JSON ({names})", any(n.endswith('.pdf') for n in names) and js["kind"] == "rack_repair" and len(js["faults"]) >= 1)
    except Exception as e: ok("L5: report ZIP (" + str(e)[:80] + ")", False)
    # stress: switch levels many times, language
    pg.evaluate("for(let i=0;i<20;i++){ __R.setModule([__R.MODS.REPAIR,__R.MODS.FULLT,__R.MODS.HOME,__R.MODS.FULL][i%4]); }"); pg.wait_for_timeout(500)
    pg.evaluate("__R.setLang('es'); __R.setModule(__R.MODS.REPAIR); __R.MODS.REPAIR.onClick('fstart'); ['script','cons','tests','find'].forEach(t=>{__R.MODS.REPAIR.onClick('rt_'+t); __R.sideP.draw();}); __R.mainP.draw(); __R.setLang('en')")
    ok("L4/L5: no errors after 20 level switches and Spanish panels", not errs); print(errs[:5])
    br.close()
srv.terminate()
print("FAILS", sum(1 for n, c in chk if not c))
