#!/usr/bin/env python3
"""Builds data/*.json from cast.py, journals.py and geometry.json. Reads weapons, armour, powers and societies from the
paranoia-gmj system: set PARANOIA_GMJ to its folder, or keep it next to this repo."""
import hashlib, json, os, pathlib, re, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE))
import cast, journals
SYS = pathlib.Path(os.environ.get("PARANOIA_GMJ", ROOT.parent / "paranoia-gmj")); MID = "paranoia-ycbbb"
load = lambda n: json.loads((SYS / "data" / f"{n}.json").read_text())
LIB = {d["name"]: d for f in ("weapons", "armour", "gear") for d in load(f)}; POW = load("powers"); SOC = {d["name"]: d for d in load("societies")}
A62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
def ID(*k):
    n = int(hashlib.sha256("/".join(map(str, k)).encode()).hexdigest(), 16); s = ""
    for _ in range(16): n, r = divmod(n, 62); s += A62[r]
    return s
P = cast.P; ICON = lambda n: f"systems/paranoia-gmj/assets/{n}.svg"; TOK = lambda t: f"modules/{MID}/assets/tokens/{t}.webp"
split = lambda d: (d.split("\n<strong>GM:</strong> ") + [""])[:2]

# ---------------------------------------------------------------- items
ITEMS = {}
for i in cast.I:
    pub, gm = split(i["desc"]); t = i["type"]; s = dict(i["sys"])
    img = TOK("black-box") if i["key"] in ("box", "tapes") else ICON("weapon-" + {"projectile": "gun", "vehicular": "gun", "unarmed": "hand"}.get(s["weaponType"], s["weaponType"])) if t == "weapon" else ICON("gear")
    s.setdefault("quantity", 1); s.setdefault("ownership", "personal")
    ITEMS[i["key"]] = dict(_id=ID("item", i["key"]), name=i["name"], type=t, img=img, folder=i["folder"], system=dict(description=P(pub), **s), _gm=gm)
def embed(ref, owner, n):
    if ref.startswith("+"):
        nm = ref[1:]; d = next((x for x in POW if x["name"] == nm and x["system"].get("table") != "programmer"), None) or next(x for x in POW if x["name"] == nm)
    elif ref.startswith("@") or ref in ITEMS: d = ITEMS[ref.lstrip("@")]
    else: d = LIB[ref]
    d = json.loads(json.dumps(d)); out = dict(_id=ID(owner, ref, n), name=d["name"], type=d["type"], img=d["img"], system=d["system"]); return out

# ---------------------------------------------------------------- actors
SK = cast.SK
SPEC = {}
for m in re.finditer(r'S\("(\w+)", "([^"]+)"', (SYS / "module/config.mjs").read_text()): SPEC[m[1]] = m[2]
cfg = (SYS / "module/config.mjs").read_text(); SKILL_OF = {}
for sk, body in re.findall(r"^  (\w+): \[(S\(.*?)\](?:,|\n)", cfg[cfg.index("export const SPECIALTIES"):cfg.index("export const SPEC_INDEX")], re.S | re.M):
    for k in re.findall(r'S\("(\w+)"', body): SKILL_OF[k] = sk
BYLABEL = {v: SKILL_OF[k] for k, v in SPEC.items()}
OTHER = {"Tracking": "stealth", "Wild food identification": "wetware", "Wild animal lore": "wetware"}
def token(name, img, size=1, link=False, disp=0): return dict(name=name, actorLink=link, texture=dict(src=img), width=size, height=size, disposition=disp, displayName=30 if link else 20, displayBars=20, bar1=dict(attribute="health"), sight=dict(enabled=link, range=0))
ACT = {}
for a in cast.N:
    aid = ID("actor", a["key"]); sk = dict(zip(SK, a["sk"])); img = TOK(a["tok"])
    cust = []
    for n, r in a["specs"]:
        assert n in BYLABEL or n in OTHER, n
        cust.append(dict(name=n, skill=BYLABEL.get(n) or OTHER[n], kind="flat", rating=r))
    m = re.match(r"^(.*?)-([ROYGBIVU])-([A-Z]{3})-(\d+)$", a["name"])
    sy = dict(identity=dict(given=m[1] if m else a["name"], clearance=a["clr"], sector=a["sector"], clone=a["clone"]), role=a["role"], skills=sk, custom=cust, armour=a["armour"], expendability=a["exp"], description=P(a["desc"]), gmNotes=P(a["gm"]), power=dict(value=a["power"][1], max=a["power"][1]), access=dict(value=a["access"], max=a["access"]), powerName=a["power"][0], societyName=a["soc"], treason=0)
    if a["type"] == "bot": sy["memory"] = -(-(sum(sk.values()) + sum(c["rating"] for c in cust)) // 10) * 10
    ACT[a["key"]] = dict(_id=aid, name=a["name"], type=a["type"], img=img, folder=a["folder"], system=sy, items=[embed(g, a["key"], n) for n, g in enumerate(a["gear"])], prototypeToken=token(a["name"], img, a["size"], disp=-1 if a["hostile"] else 0))
half = lambda x, y: max(4, -(-(x + y) // 4))
for c in cast.PC:
    S, E, A, D, Mx, Ch, Me, PI = c["at"]; name = f"{c['given']}-Y-{c['sector']}-{c['clone']}"; img = TOK(c["key"]); key = c["key"]
    sk = dict(management=half(Ch, Mx), stealth=half(A, Mx), violence=half(A, D), hardware=max(4, -(-Me // 2)), software=half(Mx, Me), wetware=half(Mx, E))
    specs = {}
    for w, st in ((c["common"], "common"), (c["weak"], "weakness"), (c["service"], "service")):
        for k in w.split(): assert k in SPEC and k not in specs, (key, k); specs[k] = st
    for st in ("common", "weakness"):
        per = [SKILL_OF[k] for k in specs if specs[k] == st]; assert len(per) == 6 and max(map(per.count, per)) <= 3, (key, st, per)
    assert sorted(SKILL_OF[k] for k in specs if specs[k] == "common") == sorted(SKILL_OF[k] for k in specs if specs[k] == "weakness"), (key, "a weakness must match each common specialty")
    so = json.loads(json.dumps(SOC[c["soc"]])); so["system"].update(degree=c["deg"], role="member"); first = lambda t: (t or "").split(",")[0].strip()
    secret = [dict(category=k, name=first(so["system"].get(k)) or "(choose one)", rating=0) for k in ("uncommon", "unlikely", "unhealthy")]
    for n, x in enumerate(secret):
        lab = BYLABEL.get(x["name"]); x["rating"] = sk[lab] + 4 if lab else 8 + int(hashlib.md5((key + str(n)).encode()).hexdigest(), 16) % 9
    kit = ["Reflec overalls (YELLOW)", "Laser pistol (YELLOW barrel)", "Com 2", "Notebook and pen", "Knife"] if key != "bud" else ["Reflec overalls (YELLOW)", "Laser pistol (YELLOW barrel)", "Com 2", "Notebook and pen"]
    items = [embed(g, key, n) for n, g in enumerate(kit + c["gear"] + ["+" + x for x in c["powers"]])]
    items.append(dict(_id=ID(key, "spare"), name="Spare laser barrel (YELLOW)", type="gear", img=ICON("gear"), system=dict(description=P("Fits the pistol. Changing it takes a round."), quantity=1, ownership="assigned", clearance="yellow")))
    items.append(dict(_id=ID(key, "suit"), name="YELLOW jumpsuit, utility belt and flashlight", type="gear", img=ICON("gear"), system=dict(description=P("Standard issue."), quantity=1, ownership="personal", clearance="yellow")))
    for it in items:
        if it["name"] in ("Reflec overalls (YELLOW)", "Laser pistol (YELLOW barrel)", "Com 2"): it["system"]["ownership"] = "assigned"
    items.append(dict(_id=ID(key, "soc"), name=so["name"], type="society", img=so["img"], system=so["system"]))
    ACT[key] = dict(_id=ID("actor", key), name=name, type="troubleshooter", img=img, folder="Yellow Clearance Team", system=dict(identity=dict(given=c["given"], clearance="yellow", sector=c["sector"], clone=c["clone"]), skills=sk, specs=specs, secret=secret, power=dict(value=max(8, PI), max=max(8, PI)), access=dict(value=2, max=2), treason=1, registered=c["reg"], credits=120, creating=False,
        details=dict(group=c["group"], duty=c["duty"], mission=c["post"], goal="Get the Black Box."), biography=P(c["bio"]) + "<h3>Your secret society wants</h3>" + P(c["mission"]), notes="", gmNotes=P("Original attributes: Strength %d, Endurance %d, Agility %d, Manual Dexterity %d, Moxie %d, Chutzpah %d, Mechanical Aptitude %d, Power Index %d." % c["at"]) + P("Mission One contact: " + c["contact"])),
        items=items, prototypeToken=token(name, img, 1, True, 1) | dict(light=dict(dim=9, bright=5, color="#fff3cf", alpha=.2)))

# ---------------------------------------------------------------- journals and links
PAGE = {k: (b, ID("page", k), n) for b, v in journals.J.items() for k, n, _ in v["pages"]}; JID = {b: ID("journal", b) for b in journals.J}
SC = dict(hq="hq", tv="tv-studio", vats="food-vats", safe="safe-house", tunnel="tunnel", nuke="nuke-plant", dome="reactor-dome", pace="pace-studio", ken="service-station", road="the-road")
SNAME = dict(hq="0 Troubleshooter Headquarters", tv="1.1 Rasterman's Studio", vats="1.2 The Food Vats", safe="2.1 The Safe House", tunnel="3.1 The Tunnel", nuke="3.2 The Abandoned Reactor", dome="3.3 The Dome", pace="4.1 PACE Studio", ken="4.2 Uncle Ken's Super Service Station", road="4.3 The Open Road")
def link(m):
    kind, key, lab = m[1], m[2], m[3]
    if kind == "actor": u, n = f"Actor.{ACT[key]['_id']}", ACT[key]["name"]
    elif kind == "item": u, n = f"Item.{ITEMS[key]['_id']}", ITEMS[key]["name"]
    elif kind == "table": u, n = f"RollTable.{ID('table', key)}", journals.T[key][0]
    elif kind == "scene": u, n = f"Scene.{ID('scene', key)}", SNAME[key]
    else: u, n = f"JournalEntry.{JID[PAGE[key][0]]}.JournalEntryPage.{PAGE[key][1]}", PAGE[key][2]
    return f"@UUID[{u}]{{{lab or n}}}"
def fix(t):
    if "@@GEAR@@" in t:
        out = ""
        for f in dict.fromkeys(i["folder"] for i in ITEMS.values()):
            rows = [(k, i) for k, i in ITEMS.items() if i["folder"] == f and i["_gm"]]
            if rows: out += f"<h3>{f}</h3><ul>" + "".join(f"<li><strong>[[item:{k}]]:</strong> {i['_gm']}</li>" for k, i in rows) + "</ul>"
        t = t.replace("@@GEAR@@", out)
    t = t.replace("@@CONTACTS@@", "<ul>" + "".join(f"<li><strong>[[actor:{c['key']}]]:</strong> {c['contact']}</li>" for c in cast.PC) + "</ul>")
    t = re.sub(r"\[\[(\w+):([\w-]+)(?:\|([^\]]+))?\]\]", link, t); assert "[[" not in t and "@@" not in t, t[:200]; return t
JOUR = [dict(_id=JID[b], name=v["name"], sort=(n + 1) * 1000, ownership=dict(default=0), pages=[dict(_id=ID("page", k), name=nm, type="text", title=dict(show=True, level=1), text=dict(format=1, content=fix(body)), sort=(i + 1) * 1000) for i, (k, nm, body) in enumerate(v["pages"])]) for n, (b, v) in enumerate(journals.J.items())]

# ---------------------------------------------------------------- tables
TAB = []
for k, (name, gm, rows) in journals.T.items():
    res = []
    for i, r in enumerate(rows):
        nm, tx = (ITEMS[r]["name"], fix(f"[[item:{r}]]") + (" " + ITEMS[r]["_gm"] if ITEMS[r]["_gm"] else "")) if isinstance(r, str) else r
        res.append(dict(_id=ID("res", k, i), type="text", name=nm, description=P(tx), img="icons/svg/d20-grey.svg", range=[i + 1, i + 1], weight=1, drawn=False))
    TAB.append(dict(_id=ID("table", k), name=name, img="icons/svg/d20-grey.svg", formula=f"1d{len(rows)}", replacement=True, displayRoll=True, description=P("For the GM: roll privately." if gm else "Safe to roll in public."), results=res))

MAC = [dict(_id=ID("macro", k), name=n, type="script", scope="global", img=im, command=f'game.modules.get("{MID}").api.{f}();') for k, n, im, f in (("perv", "YCBBB: Issue Perversity", "icons/svg/dice-target.svg", "issuePerversity"), ("mic", "YCBBB: Bad Microphone", "icons/svg/sound.svg", "badMicrophone"), ("ad", "YCBBB: Pirate Commercial", "icons/svg/video.svg", "commercial"), ("ord", "YCBBB: New Orders", "icons/svg/hazard.svg", "newOrders"))]

# ---------------------------------------------------------------- scenes
GEO = json.loads((HERE / "geometry.json").read_text())
GRID = dict(hq=(50, 1), tv=(100, 1), vats=(100, 2), safe=(80, 1), tunnel=(100, 2), nuke=(70, 1), dome=(70, 1), pace=(70, 1), ken=(60, 1), road=(100, 2))
DARK = dict(tunnel=1, dome=.6, safe=.55, nuke=.6)
PINS = dict(
 hq=[(18, 30, "m1b", "Reception"), (36, 5, "m1b", "Security terminal"), (50.5, 20, "m1c", "Briefing Room AA")],
 tv=[(5, 5, "m1f", "Upper corridor"), (22, 5.6, "m1f", "Studio")], vats=[(36, 6, "m1g", "Control booth"), (8, 21.5, "m1g", "The Food Vats"), (55, 21.5, "m1h", "The boogie begins")],
 safe=[(4, 24.5, "m2e", "Tunnel"), (19, 13, "m2e", "Checkpoint"), (34.4, 5, "m2f", "Apartment"), (28, 3, "m2f", "Exit A: kitchen"), (35, 3.4, "m2f", "Exit B: bedroom")],
 tunnel=[(8.6, 9, "m3e", "Descent shaft"), (28, 12, "m3g", "1. Bridge"), (56, 9, "m3g", "2. Divine wind"), (29, 25.6, "m3g", "3. Spiral"), (46, 12.5, "m3h", "Other traps"), (8, 25.4, "m3h", "Unpleasant puddle"), (14, 35, "m3h", "Cave-in"), (31, 38.5, "m3h", "Ambush"), (51.5, 38, "m3h", "Really nasty puddle"), (66, 34, "m3i", "To the reactor")],
 nuke=[(22, 25.2, "m3i", "Lobby"), (24, 11, "m3i", "Barracks"), (37, 11, "m3i", "Lecture hall"), (14.5, 11.5, "m3i", "Kitchen"), (7.5, 17, "m3i", "Mr. Ranger Sir"), (7.5, 10, "m3i", "Outsiders"), (35, 32, "m3i", "The Vault"), (46, 24, "m3k", "Dome access"), (46, 10, "m3j", "Up to the Dome")],
 dome=[(20, 5.8, "m3j", "The Dome"), (20, 17.6, "m3j", "Platform and exit"), (10, 30, "m3k", "Sealing the exit")],
 pace=[(8, 27.4, "m4g", "Lobby"), (18, 25, "m4g", "Recreation"), (20.6, 18.4, "m4g", "Commissary"), (12, 9.6, "m4g", "Quarters"), (26, 9.8, "m4g", "Studio Head"), (36.4, 13, "m4g", "Concert hall"), (28, 28, "m4g", "Control room"), (38, 26, "m4g", "Performance area"), (50.5, 29.6, "m4g", "Reactor hatch"), (41, 34, "m4g", "Storeroom A"), (50, 36.9, "m4g", "Storeroom B")],
 ken=[(41.6, 16, "m4h", "Uncle Ken's"), (35, 17, "m4h", "ELWOOD 3610"), (41, 33.6, "m4h", "The Corvette"), (10, 38, "m4h", "HARV[E] and the perimeter")], road=[(18, 22.6, "m4e", "Barricade"), (43.5, 27.6, "m4e", "Road out"), (58, 41, "m4f", "Camp"), (66, 9, "m4i", "The way home")])
# (actor, x, y in metres, hidden?)
PUT = dict(
 hq=[("staffer", 24, 7.4, 0), ("vb", 15, 5.6, 0), ("vb", 21, 5.4, 0), ("vg", 34, 5, 0), ("vg", 36.6, 7, 0), ("vg", 34, 11, 0), ("vg", 37, 11, 0), ("vg", 35.6, 7.4, 0), ("al", 47.8, 34.2, 0), ("byre", 49.2, 34.2, 0), ("zeno", 50.6, 34.2, 0), ("doss", 52, 34.2, 0), ("combot", 47.6, 31.4, 0), ("serg", 53.4, 31.4, 0)],
 tv=[("leopard", 5, 5, 0), ("leopard", 4, 6, 0), ("sarah", 5, 7, 0), ("leopard", 4, 4, 0), ("leopard", 6, 4, 0), ("rasterman", 28, 14, 0)] + [("rtech", x, y, 0) for x, y in ((12.5, 12.4), (14, 14.4), (16, 12), (17, 14.8), (15.2, 10.9), (12.2, 14.6), (27, 13), (29, 13), (28, 10.4), (25.4, 13.6))],
 vats=[("sarah", 36, 5.6, 0)] + [(k, x + d, y + e, 1) for k, x, y, d2 in (("humanist", 13, 25.2, 0), ("mystic", 25, 25.2, 0), ("purge", 37, 25.2, 0), ("corpore", 49, 25.2, 0), ("romantic", 61, 25.2, 0), ("enterprise", 2.4, 13, 1), ("sierra", 69.6, 13, 1), ("leopard", 16, 2.6, 0), ("fcccp", 57.4, 2.6, 0)) for d, e in (((0, 0), (0, 2), (0, 4)) if d2 else ((0, 0), (2, 0), (4, 0)))],
 safe=[("gunman", 17, 14, 0), ("gunman", 17, 19.6, 0), ("rifleman", 32.6, 16.6, 0), ("warbler", 31.8, 7.6, 0)] + [("psion", 38 + d, 13 + e, 1) for d, e in ((0, 0), (1, 1), (0, 2))] + [("anti", 38 + d, 1 + e, 1) for d, e in ((0, 0), (1, 1), (0, 2))] + [("enterprise", 1 + d, 24.5, 1) for d in (0, 1, 2)],
 tunnel=[("ambusher", x, y, 1) for x, y in ((25, 11), (27, 11), (31, 11), (27, 5), (25, 19), (27, 19), (29, 19), (31, 19), (33, 19), (23, 33), (23, 35), (33, 31), (35, 33), (33, 36), (26, 35))] + [("batbots", 47, 7, 1), ("lostdoc", 39, 22, 1), ("priest", 41, 35, 1), ("strays", 18, 7, 1)],
 nuke=[("cub", x, y, 1) for x, y in ((21, 10), (23, 12), (26, 11), (28, 14), (22, 14), (12, 11), (33, 14), (37, 14), (22, 26.4), (30, 22.4))] + [("yogi", x, y, 1) for x, y in ((20, 26), (25, 14), (36, 32.6), (38, 22.4), (15, 18))] + [("sir", 7, 17, 1), ("outsider", 6, 11, 1), ("outsider", 8, 11, 1), ("smokey", 41, 18, 1)],
 dome=[("domer", 16.4, 18, 1), ("domer", 23.6, 18, 1), ("domer", 17, 22, 1), ("domer", 22.6, 21.6, 1), ("v720", 20, 2.4, 1)],
 pace=[("engineer", 11.6, 26, 0), ("honcho", 26, 9.6, 1), ("goon", 24, 9.6, 1), ("goon", 28, 9.6, 1), ("goon", 30, 6, 1), ("goon", 24, 5.8, 1)] + [("engineer", x, y, 0) for x, y in ((16, 26.6), (18, 27), (15, 15.6), (19, 15.6), (24, 32), (27, 31), (30, 24.6), (31, 30), (39, 22), (6, 8), (15, 9))] + [("producer", x, y, 0) for x, y in ((29, 26), (12, 12), (30, 20.6))],
 ken=[("e3610", 32.6, 15, 0), ("harve", 9, 23, 1), ("punk", 3, 40, 1), ("punk", 5, 41, 1), ("jake", 4, 38, 1), ("elwood", 6, 39.4, 1), ("vaguer", 56, 41, 1), ("vaguer", 58, 40, 1)],
 road=[("crawler", 8, 29, 0), ("doc5", 13, 26, 0)] + [("native", x, y, 1) for x, y in ((13, 34), (17, 35), (21, 35), (25, 32), (24, 24), (15, 23))] + [("punk", x, y, 1) for x, y in ((64, 16), (67, 15), (69, 17), (66, 18))] + [("vaguer", x, y, 1) for x, y in ((59, 33), (64, 36), (58, 42), (53, 38))] + [("guru", 61, 40, 1), ("beast", 33, 44, 1), ("recon", 40, 15, 1)])
SCN = []
ORDER = list(SC)
for n, k in enumerate(ORDER):
    g = GEO[SC[k]]; p = g["p"]; sid = ID("scene", k); gs, gd = GRID[k]; px = lambda v: int(round(v * p)); lvl = ID("level", k); walls = []
    base = lambda c, **o: dict(_id=ID("wall", k, len(walls)), c=[px(v) for v in c], light=20, move=20, sight=20, sound=20, dir=0, door=0, ds=0, threshold=dict(light=None, sight=None, sound=None, attenuation=False)) | o
    for *c, kind in g["walls"]:
        if kind == "none": continue
        walls.append(base(c, **({"light": 0, "sight": 0, "sound": 0} if kind in ("rail", "window") else {})))
    for x1, y1, x2, y2, kind, secret, locked in g["doors"]: walls.append(base((x1, y1, x2, y2), door=2 if secret else 1, ds=2 if locked else 0, **({"light": 0, "sight": 0} if kind == "glass" else {})))
    W, H = px(g["w"]), px(g["h"])
    notes = [dict(_id=ID("note", k, i), entryId=JID[PAGE[pg][0]], pageId=PAGE[pg][1], x=px(x), y=px(y), text=t, fontSize=max(24, p // 2), iconSize=max(40, gs * 6 // 10 // 2 * 2), texture=dict(src="icons/svg/book.svg", tint="#ffd23f"), textAnchor=1) for i, (x, y, pg, t) in enumerate(PINS[k])]
    toks = []
    for i, (a, x, y, hid) in enumerate(PUT[k]):
        ac = ACT[a]; pt = ac["prototypeToken"]; sz = pt["width"]; half_ = sz * gs / 2
        sx = round((x * p - half_) / gs) * gs; sy = round((y * p - half_) / gs) * gs
        toks.append(dict(_id=ID("tok", k, i), actorId=ac["_id"], hidden=bool(hid), x=max(0, min(W - sz * gs, sx)), y=max(0, min(H - sz * gs, sy)), **{q: pt[q] for q in pt}))
    seen = set()
    for t in toks:  # nobody shares a square
        while (t["x"], t["y"]) in seen: t["x"] += gs if t["x"] + 2 * gs <= W else -gs
        seen.add((t["x"], t["y"]))
    lights = [dict(_id=ID("light", k, i), x=px(l["x"]), y=px(l["y"]), config=dict(dim=l["dim"], bright=l["bright"], color=l["color"], alpha=l["alpha"], animation=dict(type=l["anim"], speed=2, intensity=3))) for i, l in enumerate(g["lights"])]
    dark = DARK.get(k, 0)
    SCN.append(dict(_id=sid, name=SNAME[k], navigation=n == 0, navOrder=n, sort=(n + 1) * 1000, width=W, height=H, padding=.05 if k not in ("ken", "road") else 0, backgroundColor="#17191c", levels=[dict(_id=lvl, name="Map", sort=0, background=dict(src=f"modules/{MID}/assets/maps/{SC[k]}.webp"))], initialLevel=lvl,
        grid=dict(type=1, size=gs, distance=gd, units="m", style="solidLines", thickness=1, color="#000000", alpha=.18), tokenVision=k not in ("ken", "road", "hq"), fog=dict(exploration=k in ("tunnel", "nuke", "safe", "pace")), environment=dict(globalLight=dict(enabled=dark == 0), darknessLevel=dark), walls=walls, notes=notes, tokens=toks, lights=lights, flags={MID: dict(source="Original map drawn for this module")}))

# ---------------------------------------------------------------- handout pictures
HO = ROOT / "assets/handouts"
sq = 'fill="none" stroke="#1c1c22" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"'
tx = lambda x, y, t, s=38, r=0: f'<text x="{x}" y="{y}" font-family="Comic Sans MS, Segoe Print, cursive" font-size="{s}" fill="#1c1c22" transform="rotate({r} {x} {y})">{t}</text>'
(HO / "warbler-map.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 900" width="760" height="900"><rect width="760" height="900" fill="#f0dc6a"/><path d="M0 300l760-8M380 0l6 900" stroke="#c9b23f" stroke-width="3"/><circle cx="610" cy="780" r="70" fill="none" stroke="#8a5a22" stroke-width="12" opacity=".25"/>
<g {sq}><path d="M600 70h50v130h-50z"/><path d="M600 70q25-20 50 0M600 200q25 20 50 0"/><path d="M600 135l-120 6 4 90-6 90"/><path d="M430 200l28 30-28 30M530 200l-28 30 28 30"/><path d="M480 320l4 70-250 6"/><path d="M340 392l6 70"/><path d="M346 510q-40-30-10-50 30 0 10 50 40-30 50 0-10 30-50 0-20 40-50 20-10-30 50-20z"/><path d="M234 396l-110-4M124 392l-8-40"/><path d="M92 296l48 50M140 296l-50 48"/><circle cx="100" cy="366" r="9"/><circle cx="134" cy="366" r="9"/><path d="M200 396l-6 90-34 10 4 80 30 6"/><circle cx="196" cy="640" r="46"/><circle cx="200" cy="640" r="26"/><path d="M60 600l70 24M118 604l14 20-24 8"/><path d="M240 660l90 10-6 60"/><path d="M330 670l210 6M520 660l24 16-22 18"/><circle cx="330" cy="790" r="10" fill="#1c1c22"/><ellipse cx="330" cy="790" rx="62" ry="22" transform="rotate(35 330 790)"/><ellipse cx="330" cy="790" rx="62" ry="22" transform="rotate(-35 330 790)"/></g>
{tx(668,150,"4")}{tx(560,238,"1")}{tx(420,520,"2")}{tx(60,270,"5")}{tx(40,650,"3")}{tx(24,240,"DEATH!!",44,-6)}{tx(562,690,"NO GOOD",40,4)}{tx(410,810,"OUT",46,-4)}</svg>''')
import random; r = random.Random(7)
roads = "".join(f'<path d="M{r.randint(-20,200)} {r.randint(-20,900)}C{r.randint(200,500)} {r.randint(0,900)} {r.randint(400,800)} {r.randint(0,900)} {r.randint(800,1220)} {r.randint(0,900)}" fill="none" stroke="{c}" stroke-width="{w}"/>' for c, w in [("#c98a5a", 4)] * 9 + [("#7a8fb0", 7)] * 3 + [("#c23b3b", 9)] * 3)
towns = "".join(f'<circle cx="{r.randint(60,1140)}" cy="{r.randint(110,840)}" r="6" fill="#fff" stroke="#222" stroke-width="3"/>' for _ in range(28))
(HO / "station-map.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 900" width="1200" height="900"><defs><clipPath id="t"><path d="M20 30l260-14 200 20 300-22 390 16 10 300-22 90 16 240-10 170-70 50-280-10-90 12-210-16-300 10-190-20-6-300 18-180z"/></clipPath></defs><g clip-path="url(#t)"><rect width="1200" height="900" fill="#e9dfbd"/><path d="M0 600q300-120 500 40t700-60v320H0z" fill="#cfd9a8"/><path d="M820 0q-60 200 60 330t320 120V0z" fill="#b7d0d6"/>{roads}{towns}
<path d="M300 0v900M600 0v900M900 0v900M0 450h1200" stroke="#a89a6e" stroke-width="5" opacity=".7"/><circle cx="430" cy="300" r="105" fill="none" stroke="#6b4320" stroke-width="16" opacity=".35"/><path d="M690 620q90-60 150 30t-60 110-120-60z" fill="#6b4320" opacity=".25"/><path d="M560 700C700 560 820 520 1010 540" fill="none" stroke="#f6f03a" stroke-width="26" opacity=".6"/>
<ellipse cx="1000" cy="540" rx="70" ry="48" fill="none" stroke="#d01818" stroke-width="7"/><ellipse cx="250" cy="650" rx="80" ry="52" fill="none" stroke="#d01818" stroke-width="7" transform="rotate(-14 250 650)"/></g><rect x="330" y="42" width="540" height="76" fill="#b3261e"/><text x="600" y="95" text-anchor="middle" font-family="Arial Black, Arial" font-weight="900" font-size="38" fill="#fff">YOUR HAPPY MOTORING MAP</text>
<g transform="rotate(-9 640 470)"><rect x="330" y="420" width="620" height="100" fill="none" stroke="#c01818" stroke-width="9"/><text x="640" y="488" text-anchor="middle" font-family="Arial Black, Arial" font-weight="900" font-size="48" fill="#c01818">COMPUTER PROPERTY</text></g></svg>''')

# ---------------------------------------------------------------- write
for i in ITEMS.values(): i.pop("_gm")
for n, d in dict(items=list(ITEMS.values()), actors=list(ACT.values()), journals=JOUR, tables=TAB, macros=MAC, scenes=SCN).items():
    ids = [x["_id"] for x in d]; assert len(ids) == len(set(ids)); (ROOT / "data" / f"{n}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":"))); print(n, len(d))
print("tokens placed", sum(len(s["tokens"]) for s in SCN), "pins", sum(len(s["notes"]) for s in SCN), "walls", sum(len(s["walls"]) for s in SCN))
