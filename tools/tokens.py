#!/usr/bin/env python3
"""Draws every token as an original flat cartoon bust. Needs Playwright (Chromium) and Pillow."""
import io, pathlib, sys
from PIL import Image
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "tokens"
CL = dict(ir="#3a3a3a", r="#c8102e", o="#ea7a12", y="#e8c313", g="#2a8a3e", b="#1f55b5", i="#3f2a8c", v="#8a3fb0", u="#f4f4ee", out="#7a6242", bot="#8b98a5")
SK = ["#f2c9a1", "#d9a066", "#a86d43", "#7a4a2b", "#e8b796", "#c98d5e"]
HC = dict(black="#1d1a1a", brown="#5a3a22", red="#a63d1c", blond="#d8b04a", grey="#9a9a9a", white="#ececec", pink="#ef4fa0", green="#46c24a", purple="#8a45d8", blue="#3a8df0", orange="#f08a22")
K = "#141414"
def S(d, f, w=5, extra=""): return f'<path d="{d}" fill="{f}" stroke="{K}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'
def C(x, y, r, f, w=5): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{K}" stroke-width="{w}"/>'
def R(x, y, w, h, f, rx=4, sw=5): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" stroke="{K}" stroke-width="{sw}"/>'
def L(d, c=K, w=5): return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'

def hair(kind, c):
    c = HC.get(c, c)
    return {
      "bald": "", "fringe": S("M146 178q-10 34 4 62l12-4 4-54z", c) + S("M254 178q10 34-4 62l-12-4-4-54z", c),
      "short": S("M144 190q-8-86 56-88 64 2 56 88-14-38-30-44-34 12-60-2-14 14-22 46z", c),
      "side": S("M144 192q-8-90 58-92 62 4 54 90-12-30-24-46-44 6-70-10-10 24-18 58z", c),
      "long": S("M138 270q-18-168 62-172 80 4 62 172l-26 4q12-70-2-116-36-4-60-20-8 60-12 136z", c),
      "bun": C(200, 92, 24, c) + S("M144 190q-6-80 56-82 62 2 56 82-20-44-56-46-36 2-56 46z", c),
      "mohawk": S("M182 134l-14-64 20 14 8-36 14 32 20-24-2 38 18-8-16 48q-24-10-48 0z", c),
      "spikes": S("M142 186l-34-26 30-8-22-38 36 12-8-44 34 28 14-46 20 44 30-34-2 44 40-12-24 38 32 6-32 32q-14-40-30-42-34 8-60 0-14 14-24 46z", c),
      "wild": S("M136 246q-40-30-18-62-22-36 18-52 6-46 50-32 30-28 56 4 44-6 36 40 32 26 4 56 14 30-20 48-2-70-22-96-30 10-70 0-20 30-34 94z", c),
      "flat": S("M146 184l-4-70q58-22 116 0l-4 70q-10-30-20-38-38 8-68 0-12 10-20 38z", c),
      "waves": S("M136 236q-22-20-6-42-18-20 4-40 0-44 40-42 30-22 58 2 38 4 36 42 20 20 2 40 14 22-8 40-4-60-26-88-36 12-70-2-20 20-30 90z", c),
    }[kind]
def eyes(kind):
    base = C(178, 198, 9, "#fff", 4) + C(222, 198, 9, "#fff", 4) + f'<circle cx="180" cy="199" r="4" fill="{K}"/><circle cx="220" cy="199" r="4" fill="{K}"/>'
    return {
      "plain": base + L("M166 180h22M212 180h22"), "stern": base + L("M164 176l26 10M236 176l-26 10", w=7), "worried": base + L("M164 184l24-10M236 184l-24-10"),
      "sleepy": L("M168 200q10 8 20 0M212 200q10 8 20 0") + L("M166 182h22M212 182h22"), "wide": C(176, 198, 15, "#fff", 4) + C(224, 198, 15, "#fff", 4) + f'<circle cx="176" cy="198" r="4" fill="{K}"/><circle cx="224" cy="198" r="4" fill="{K}"/>' + L("M160 172l26-6M240 172l-26-6"),
      "shades": S("M154 186h42v16q-20 18-38 0zM204 186h42l-4 16q-18 18-38 0z", K) + L("M196 190h8M146 188h8M246 188h8", w=6), "slits": S("M148 180q52-14 104 0v26q-52 14-104 0z", "#2b2b33") + L("M158 193h84", "#ff3da4", 6),
      "glasses": base + f'<g fill="none" stroke="{K}" stroke-width="5"><circle cx="178" cy="198" r="17"/><circle cx="222" cy="198" r="17"/><path d="M195 196h10"/></g>', "goggles": R(148, 178, 104, 38, "#5d4a33", 16) + C(178, 197, 15, "#9fe0ea") + C(222, 197, 15, "#9fe0ea"),
      "mirror": S("M146 178q54-16 108 0v28q-26 14-54-2-28 16-54 2z", "#cfe4ee") + L("M160 196l16-12M214 198l16-12", "#fff", 5),
    }[kind]
def mouth(kind):
    return {"flat": L("M182 244h36"), "smile": L("M176 236q24 24 48 0"), "grin": S("M172 234h56q-6 28-28 28t-28-28z", "#fff"), "frown": L("M178 250q22-20 44 0"), "shout": S("M180 232q20-10 40 0l-4 30q-16 10-32 0z", "#5b1220"),
            "wavy": L("M176 244q8-10 16 0t16 0 16 0"), "smirk": L("M180 242q24 8 40-8"), "oh": C(200, 246, 9, "#5b1220")}[kind]
def hat(kind, c="#555"):
    return {"": "",
      "helmet": S("M134 196q-6-110 66-112 72 2 66 112l-16 2q-50-20-100 0z", c) + L("M200 86v88", "#ffffff66", 8),
      "visor": S("M130 206q-8-122 70-124 78 2 70 124l-14 40h-112z", c) + S("M146 172q54-18 108 0v40q-54 16-108 0z", "#c9dbe4") + L("M160 196l22-18", "#fff", 6),
      "fedora": S("M128 150q72 26 144 0l18 10q-90 40-180 0z", "#202020") + S("M150 146q-2-64 28-62 22 12 44 0 30 0 28 62-50 18-100 0z", "#262626") + S("M150 134q50 18 100 0v14q-50 18-100 0z", "#50505a"),
      "ranger": S("M104 158q96 34 192 0l4 10q-100 44-200 0z", "#a88349") + S("M152 154q0-58 26-70 22 16 44 0 26 12 26 70-48 16-96 0z", "#b8935a") + S("M152 142q48 16 96 0v12q-48 16-96 0z", "#4c3318"),
      "cap": S("M142 166q-2-68 58-70 60 2 58 70z", c) + S("M150 160q60-14 120 6 14 12-4 14-60-14-116-6z", c),
      "hood": S("M118 300q-24-216 82-220 106 4 82 220l-30-20q18-124-52-136-70 12-52 136z", c),
      "hardhat": S("M138 172q0-80 62-82 62 2 62 82z", c) + S("M122 168h156v16h-156z", c) + L("M200 92v76", "#ffffff88", 9),
      "band": S("M142 158q58-16 116 0v16q-58-14-116 0z", c),
      "chrome": S("M140 200q-6-104 60-106 66 2 60 106l-20-4q-40-46-80 0z", "#b9c4cc") + C(160, 160, 5, "#5d6870", 3) + C(240, 160, 5, "#5d6870", 3) + C(200, 116, 5, "#5d6870", 3),
      "phones": L("M140 196q-4-92 60-94 64 2 60 94", "#333", 14) + R(124, 180, 26, 44, "#444", 9) + R(250, 180, 26, 44, "#444", 9),
      "antenna": L("M200 104v-38") + C(200, 60, 11, "#e33"), "mitre": S("M146 160l10-70 22 20 22-44 22 44 22-20 10 70z", "#c9a227"),
    }[kind]
def beard(kind, c):
    c = HC.get(c, c)
    return {"": "", "full": S("M144 206q-4 84 56 92 60-8 56-92-10 26-24 26-32-10-64 0-14 0-24-26z", c), "stubble": f'<path d="M150 226q12 52 50 56 38-4 50-56-20 14-50 14t-50-14z" fill="{c}" opacity=".35"/>', "moustache": S("M168 230q16-16 32-4 16-12 32 4-16 10-32 4-16 6-32-4z", c), "goatee": S("M184 256q16-8 32 0l-8 36h-16z", c)}[kind]
def body(kind, c, a):
    sh = S("M88 400q4-84 74-96l38 24 38-24q70 12 74 96z", c)
    ex = {"": "", "suit": S("M172 304l28 40 28-40 14 8-30 88h-24l-30-88z", "#fff") + S("M194 336h12l8 54-14 14-14-14z", a or "#a01020"), "vest": S("M112 400q2-66 48-84l14 84zM288 400q-2-66-48-84l-14 84z", a or "#efe9da") , "stripe": S("M118 344q82 24 164 0v18q-82 24-164 0z", a or "#fff"),
      "armour": S("M116 400q2-60 44-76l40 26 40-26q42 16 44 76z", a or "#59636e") + L("M200 350v50", w=5), "coat": S("M150 306l50 62 50-62 20 10-44 84h-52l-44-84z", "#fff") + L("M200 368v32"), "studs": "".join(C(x, y, 6, "#d8dde2", 3) for x, y in ((130, 352), (150, 330), (270, 352), (250, 330), (200, 380))), "beads": "".join(C(x, y, 6, HC[k], 3) for x, y, k in ((168, 326, "red"), (178, 344, "blond"), (192, 356, "blue"), (208, 356, "green"), (222, 344, "purple"), (232, 326, "orange"))),
      "robe": S("M140 316l60 84 60-84 14 84H126z", a or "#fff"), "manacles": R(120, 352, 60, 20, "#9aa3aa") + R(220, 352, 60, 20, "#9aa3aa") + L("M180 362h40", "#6b747b", 7)}[kind]
    return sh + ex
def person(cl, skin=0, hr=("short", "brown"), ey="plain", mo="flat", ht="", hc="#555", bd="", bc=None, bo="", ba=None, wear=None, extra=""):
    f = SK[skin % 6]
    parts = [body(bo, wear or CL[cl], ba), S("M176 268h48v44q-24 18-48 0z", f)]
    if hr[0] in ("long", "wild", "waves"): parts.append("")
    parts += [C(144, 206, 13, f), C(256, 206, 13, f), S("M146 186q0-68 54-68t54 68q2 92-54 98-56-6-54-98z", f)]
    parts += [beard(bd, bc or hr[1]) if bd else "", eyes(ey), L("M200 204l-7 22h12", w=4), mouth(mo), hair(*hr), hat(ht, hc), extra]
    return CL[cl], "".join(parts)
def bot(kind, c="#aeb9c2", a="#e33"):
    leg = {
      "doc": S("M130 400l14-150h112l14 150z", "#f3f5f5") + R(142, 128, 116, 128, "#f3f5f5", 40) + S("M190 290h20v24h24v20h-24v24h-20v-24h-24v-20h24z", "#d22") + C(178, 190, 14, "#7fd4ff") + C(222, 190, 14, "#7fd4ff") + L("M178 226h44") + L("M130 300l-42 46M270 300l42 46", "#777", 12) + C(200, 116, 14, "#d22"),
      "jacko": R(118, 214, 164, 118, c, 18) + R(100, 324, 200, 50, "#3b3b3b", 24) + "".join(C(x, 349, 13, "#8a8a8a", 4) for x in (128, 164, 200, 236, 272)) + L("M200 214v-52", "#777", 14) + R(156, 104, 88, 66, c, 16) + C(200, 137, 20, "#ffe04a") + L("M118 252l-40 30 6 34M282 252l40 30-6 34", "#777", 12),
      "chain": S("M112 400l18-190h140l18 190z", "#48525c") + R(152, 112, 96, 90, "#59636e", 12) + L("M166 156h68", "#f22", 12) + "".join(S(d, "#d9dee2", 4) for d in ("M124 236l-84-58 10-18 86 52z", "M276 236l84-58-10-18-86 52z", "M122 300l-90 26 6 20 90-22z", "M278 300l90 26-6 20-90-22z")),
      "sleek": S("M126 400q-4-120 40-140h68q44 20 40 140z", "#d8dfe5") + S("M150 188q0-74 50-76 50 2 50 76 0 60-50 72-50-12-50-72z", "#e7edf1") + S("M130 356h140v22H130z", K) + L("M172 188h18M210 188h18", "#111", 8),
      "fire": R(110, 210, 180, 170, "#c92a1e", 20) + R(150, 104, 100, 92, "#e2584d", 14) + S("M132 128h136l-16-34q-52-22-104 0z", "#f0c22a") + C(178, 156, 15, "#fff7c0") + C(222, 156, 15, "#fff7c0") + L("M172 182h56") + R(134, 240, 132, 26, "#f4f1e6", 4) + R(134, 290, 132, 26, "#f4f1e6", 4) + L("M290 250q60 0 54 60-6 40 30 50", "#333", 15) + L("M110 260L54 210M54 210l-14 40M54 210l24-34", "#777", 12),
      "swarm": "".join(f'<g transform="translate({x} {y}) scale({s})">' + S("M-46-18q24-24 40 4M46-18q-24-24-40 4", "#cfe6ef") + R(-20, -16, 40, 34, "#69747e", 10) + C(0, 0, 9, "#f33", 3) + L("M-12 18l-6 18M12 18l6 18") + "</g>" for x, y, s in ((200, 120, 1.2), (110, 190, .9), (292, 200, 1), (180, 250, 1.1), (270, 310, .9), (120, 320, 1))),
      "service": R(116, 190, 168, 170, "#d08a2a", 26) + "".join(S(f"M{x} 190h28l28 28v28z", K, 0) for x in (120, 180, 236)) + C(200, 280, 34, "#fffbe0") + C(200, 280, 12, K) + C(150, 366, 22, "#333") + C(250, 366, 22, "#333") + L("M200 190v-50") + C(200, 130, 14, "#fd3"),
      "copter": L("M200 180v-50M120 130h160", "#444", 9) + R(140, 180, 120, 92, "#5f7f95", 40) + C(200, 226, 28, "#111") + C(200, 226, 12, "#f33") + L("M160 272l-24 40M240 272l24 40M116 312h40M244 312h40", "#444", 9),
      "crawler": R(96, 92, 208, 230, "#ecc51a", 22) + R(70, 104, 34, 206, "#333", 12) + R(296, 104, 34, 206, "#333", 12) + S("M118 120h164l-14 40H132z", "#9fd0e0") + C(200, 236, 42, "#c9a50e") + R(188, 118, 24, 112, "#555", 6),
      "tank": S("M92 270q0-110 108-150 108 40 108 150l-34 62H126z", "#59705c", 5, 'stroke-dasharray="14 10" fill-opacity=".72"') + C(200, 232, 44, "#6d8a70") + R(188, 92, 24, 120, "#46584a", 6) + C(186, 236, 8, "#9ff") + C(216, 236, 8, "#9ff") + L("M182 258q18 12 36 0") ,
      "car": S("M84 268q8-60 60-66l24-54h92l34 54q30 6 28 66z", "#2d8f9e") + S("M176 160h40v40h-58zM226 160h28l24 40h-52z", "#c9ecf2") + C(128, 272, 28, "#222") + C(276, 272, 28, "#222") + C(128, 272, 11, "#ddd") + C(276, 272, 11, "#ddd") + "".join(L(f"M{100+x*22} 314h12", c, 8) for x, c in enumerate(["#3c3", "#fc3", "#3c3", "#f33", "#3c3", "#3cf", "#3c3", "#fc3", "#3c3"])),
      "jet": S("M200 60l26 110 104 90v26l-104-26-8 66 32 28v18l-50-12-50 12v-18l32-28-8-66-104 26v-26l104-90z", "#54616e") + S("M190 120h20l4 44h-28z", "#ffc83a"),
    }[kind]
    return CL["bot"], leg
def beast(kind):
    return CL["out"], S("M104 400q-10-130 56-158h80q66 28 56 158z", "#6a4426") + S("M134 200q-6-92 66-94 72 2 66 94-4 74-66 78-62-4-66-78z", "#7b512f") + C(146, 122, 22, "#7b512f") + C(254, 122, 22, "#7b512f") + S("M160 180l26 10-24 12zM240 180l-26 10 24 12z", "#ffdf3a") + S("M164 226h72q0 40-36 42-36-2-36-42z", "#3d0d12") + "".join(S(f"M{x} 226h12l-6 16z", "#fff", 3) for x in (170, 190, 210)) + S("M184 206h32l-16 16z", K)
def box(): return "#111", f'<g transform="translate(0 10)">' + S("M200 90l110 56v124l-110 60-110-60V146z", "#1b1b20") + S("M200 90l110 56-110 58-110-58z", "#34343e") + L("M200 204v126", "#4b4b58", 5) + S("M112 162l70 36v22l-70-36z", "#ffffff18", 0) + "</g>"

P = person
T = {
 # Troubleshooters
 "texun": P("y", 1, ("wild", "purple"), "wide", "smirk", bo="stripe"), "bud": P("y", 0, ("side", "green"), "worried", "frown", bo="stripe"), "welsh": P("y", 4, ("bald", "brown"), "sleepy", "flat", ht="band", hc="#8a3fb0", bo="stripe"),
 "miles": P("y", 5, ("flat", "brown"), "plain", "grin", ht="goggles" if 0 else "", bd="moustache", bo="stripe"), "don": P("y", 2, ("short", "black"), "stern", "flat", ht="phones", bo="stripe"), "epic": P("y", 3, ("mohawk", "orange"), "plain", "grin", bo="stripe"),
 # Briefing room
 "al": P("b", 4, ("short", "grey"), "worried", "frown", bo="suit"), "byre": P("b", 0, ("flat", "red"), "stern", "shout", bo="armour"), "zeno": P("i", 5, ("fringe", "brown"), "glasses", "wavy", bo="stripe"), "doss": P("v", 0, ("fringe", "white"), "sleepy", "smile", bo="robe", ba="#d9b8ea"),
 "staffer": P("g", 1, ("bun", "black"), "glasses", "smirk", bo="suit"), "vulture-blue": P("b", 0, ("bald", "black"), "plain", "flat", ht="visor", hc="#1f55b5", bo="armour"), "vulture-green": P("g", 2, ("bald", "black"), "plain", "frown", ht="visor", hc="#2a8a3e", bo="armour"), "sergeant": P("b", 1, ("flat", "blond"), "stern", "smirk", ht="helmet", hc="#1f55b5", bo="armour"),
 "trainer": P("b", 2, ("bald", "black"), "stern", "shout", ht="cap", hc="#1f55b5", bd="moustache"), "trainee": P("r", 0, ("short", "blond"), "wide", "oh", ht="helmet", hc="#c8102e"), "courier": P("r", 5, ("side", "black"), "worried", "oh", ht="cap", hc="#c8102e"), "clerk": P("g", 4, ("short", "brown"), "sleepy", "frown", bo="suit"),
 "bette": P("u", 3, ("waves", "black"), "plain", "smirk", bo="robe", ba="#e9d9a0"), "philip": P("u", 0, ("side", "blond"), "wide", "smile", bo="robe", ba="#dfe7ff"), "duke": P("u", 1, ("flat", "black"), "shades", "grin", bo="robe", ba="#ffd9d0"),
 # Societies
 "sarah": P("g", 4, ("spikes", "pink"), "slits", "grin", wear="#17171c", bo="studs"), "leopard": P("r", 2, ("mohawk", "green"), "plain", "shout", wear="#17171c", bo="studs"), "rasterman": P("o", 3, ("wild", "black"), "shades", "grin", ht="phones", wear="#17171c"), "tech": P("o", 1, ("short", "brown"), "goggles", "flat", ht="phones", wear="#23232a"),
 "humanist": P("o", 5, ("side", "grey"), "stern", "flat", wear="#7a3b2a", bo="vest", ba="#d8c7a0"), "mystic": P("o", 0, ("long", "brown"), "sleepy", "smile", wear="#7b4fa8", bo="beads", ht="band", hc="#f0c22a"), "purge": P("r", 2, ("bald", "black"), "stern", "shout", ht="hood", hc="#7d1019", wear="#7d1019"), "corpore": P("y", 4, ("bald", "black"), "mirror", "flat", ht="chrome", wear="#7d8a94", bo="armour", ba="#b9c4cc"),
 "romantic": P("y", 1, ("waves", "blond"), "plain", "smile", wear="#35507a", bo="suit", ba="#2f7d4a"), "enterprise": P("o", 0, ("short", "black"), "plain", "smirk", ht="fedora", wear="#2a2d38", bo="suit", ba="#d9c04a"), "sierra": P("g", 5, ("short", "brown"), "plain", "smile", ht="ranger", wear="#4f7a43"), "psion": P("y", 4, ("bald", "black"), "wide", "flat", ht="band", hc="#38c6c6", wear="#2a3f6e"), "antimutant": P("o", 3, ("flat", "grey"), "stern", "frown", wear="#4a4a4a", bo="stripe", ba="#e33"), "fcccp": P("r", 0, ("side", "blond"), "wide", "smile", wear="#f2f2ee", bo="stripe", ba="#3a8df0", extra=L("M200 330v44M184 346h32", "#c9a227", 8)),
 "dancer": P("ir", 1, ("wild", "orange"), "wide", "oh"), "elder": P("o", 0, ("fringe", "white"), "glasses", "smile", bd="full", bc="white"),
 # R&D and the safe house
 "victor": P("i", 4, ("wild", "grey"), "glasses", "worried" if 0 else "wavy", bo="coat", wear="#e9ecee"), "willis": P("g", 2, ("short", "black"), "plain", "grin", bo="coat", wear="#e9ecee"), "neddy": P("g", 0, ("spikes", "blond"), "goggles", "grin", bo="coat", wear="#e9ecee"),
 "warbler": P("out", 1, ("long", "brown"), "stern", "smirk", bd="full", wear="#2c2c2c", bo="vest"), "thug": P("o", 5, ("flat", "black"), "stern", "frown", bd="stubble"), "gunman": P("o", 3, ("short", "black"), "shades", "smirk", wear="#30323c", bo="suit", ba="#6a1e7a"), "rifleman": P("o", 0, ("side", "red"), "plain", "grin", wear="#30323c", bo="suit", ba="#1d6d8a"),
 # The secret exit
 "ambusher": P("out", 2, ("wild", "brown"), "stern", "shout", ht="band", hc="#4f7a43", wear="#4f5d33"), "cub": P("r", 0, ("short", "blond"), "wide", "smile", ht="cap", hc="#4f7a43", wear="#8a7b4a"), "scout": P("o", 5, ("side", "brown"), "plain", "flat", ht="ranger", wear="#8a7b4a"), "ranger-sir": P("g", 1, ("short", "grey"), "stern", "frown", ht="ranger", bd="moustache", bc="grey", wear="#4f7a43", bo="stripe", ba="#d9c04a"), "dome": P("g", 3, ("bald", "black"), "goggles", "shout", ht="helmet", hc="#4f7a43", wear="#4f7a43", bo="armour"), "outsider": P("out", 4, ("long", "black"), "plain", "flat", bd="full", wear="#6b4a2c", bo="vest", ba="#a88a5c"), "priest": P("u", 0, ("wild", "white"), "wide", "shout", ht="mitre", bd="full", bc="white", wear="#5d1b6e"),
 # Outside
 "punk": P("out", 0, ("mohawk", "purple"), "stern", "smirk", wear="#17171c", bo="studs"), "jake": P("out", 2, ("spikes", "red"), "goggles", "flat", wear="#17171c", bo="armour", ba="#b9c4cc"), "elwood": P("out", 1, ("side", "blue"), "plain", "grin", wear="#17171c", bo="studs", ht="band", hc="#b9c4cc"), "vaguer": P("out", 5, ("long", "red"), "sleepy", "smile", wear="#a9793b", bo="beads", ht="band", hc="#46c24a"), "guru": P("out", 3, ("fringe", "white"), "sleepy", "smile", bd="full", bc="white", wear="#e0a030", bo="beads"),
 "engineer": P("out", 1, ("side", "brown"), "plain", "smile", ht="phones", wear="#dfe6e8", bo="stripe", ba="#3a8df0"), "producer": P("out", 4, ("waves", "blond"), "shades", "grin", wear="#dfe6e8", bo="stripe", ba="#8a45d8"), "honcho": P("out", 0, ("fringe", "grey"), "shades", "grin", wear="#e7e0c8", bo="beads", extra=L("M218 246l34 10", "#6b3d1c", 11) + C(254, 257, 5, "#f63", 2)), "goon": P("out", 2, ("bald", "black"), "mirror", "flat", wear="#23232a", bo="suit", ba="#111"), "native": P("out", 3, ("wild", "black"), "stern", "shout", bd="stubble", wear="#7a5a34", bo="vest", ba="#c9a56b"),
 # Machines
 "combot": bot("chain"), "sleekbot": bot("sleek"), "jackobot": bot("jacko"), "docbot": bot("doc"), "firebot": bot("fire"), "batbots": bot("swarm"), "servicebot": bot("service"), "reconbot": bot("copter"), "crawler": bot("crawler"), "harve": bot("tank"), "elwood3610": bot("car"), "vulture720": bot("jet"), "beast": beast("bear"), "black-box": box(),
}
def svg(ring, art, i):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" width="400" height="400"><defs><clipPath id="c{i}"><circle cx="200" cy="200" r="180"/></clipPath><radialGradient id="g{i}" cx=".5" cy=".35"><stop offset="0" stop-color="#e9e6da"/><stop offset="1" stop-color="#a9a698"/></radialGradient></defs>
<circle cx="200" cy="200" r="194" fill="{K}"/><circle cx="200" cy="200" r="180" fill="url(#g{i})"/><g clip-path="url(#c{i})"><path d="M0 260L400 120V160L0 300z" fill="#fff" opacity=".22"/>{art}</g><circle cx="200" cy="200" r="184" fill="none" stroke="{ring}" stroke-width="17"/><circle cx="200" cy="200" r="174" fill="none" stroke="{K}" stroke-width="4"/></svg>'''
def main():
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport=dict(width=400, height=400))
        for i, (n, (ring, art)) in enumerate(T.items()):
            pg.set_content(f'<body style="margin:0;background:transparent">{svg(ring, art, i)}</body>')
            Image.open(io.BytesIO(pg.screenshot(omit_background=True))).resize((280, 280), Image.LANCZOS).save(OUT / f"{n}.webp", quality=86, method=6)
        b.close()
    print(len(T), "tokens")
if __name__ == "__main__": main()
