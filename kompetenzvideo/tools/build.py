#!/usr/bin/env python3
"""Baut die Hyperframes-Komposition des Kompetenzvideos aus Schnittliste + Transkript.

Querformat 1920 x 1080: Hochkant-Video rechts in einem abgerundeten Rahmen,
links Titel, Listen und Untertitel (Split-Layout, in Canva mit Rahmen + Textfeldern nachbaubar).

Erzeugt: index.html, compositions/*.html und SCHNITTPLAN.md (Anleitung zum Nachschneiden in Canva).
Aufruf (im Projektordner): python3 tools/build.py
"""
import json
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TR = json.loads((ROOT / "tools" / "transcript.json").read_text())

NAME = "Elyas"
SUB = "16 Jahre · Stellv. Schulsprecher"
W, H, FPS = 1920, 1080, 30

# Video-Rahmen (9:16) rechts
FX, FY, FW, FH = 1224, 60, 540, 960
LX = 150  # linke Textkante
LW = 960  # Breite der linken Spalte

# ---------------------------------------------------------------- Schnittliste
# (Kapitel, Quelle, In, Out, Zoom)   Zoom: "W" = Totale (100 %), "C" = nah (116 %), "X" = extra nah (124 %)
EDL = [
    ("hook", "c5", 0.50, 3.35, "X"),
    ("intro", "c6", 0.32, 7.24, "W"),
    ("checku", "c7", 0.52, 5.36, "C"),
    ("checku", "c7", 5.84, 8.41, "W"),
    ("checku", "c7", 8.79, 11.54, "C"),
    ("checku", "c7", 11.88, 14.37, "W"),
    ("s1", "c2", 0.60, 4.38, "C"),
    ("s1", "c2", 6.66, 10.53, "W"),
    ("s1", "c2", 10.88, 16.12, "C"),
    ("s1", "c2", 16.51, 18.16, "W"),
    ("s1", "c2", 18.84, 20.11, "C"),
    ("s1", "c2", 20.47, 28.58, "W"),
    ("s2", "c3", 0.56, 6.31, "C"),
    ("s2", "c3", 7.21, 10.05, "W"),
    ("s2", "c3", 10.48, 10.97, "C"),
    ("s2", "c3", 11.29, 17.25, "W"),
    ("s3", "c1", 0.65, 3.25, "C"),
    ("s3", "c1", 3.61, 6.03, "W"),
    ("s3", "c1", 6.35, 9.82, "C"),
    ("s3", "c1", 10.32, 12.25, "W"),
    ("s3", "c4", 0.44, 9.68, "C"),
    ("outro", "c5", 3.62, 8.21, "W"),
]
ZOOM = {"W": 1.0, "C": 1.16, "X": 1.24}
ZOOM_PCT = {"W": "100 %", "C": "116 %", "X": "124 %"}
END_CARD = 3.0

segs = []
t = 0.0
for chap, src, a, b, z in EDL:
    d = round(b - a, 3)
    segs.append(dict(chap=chap, src=src, i=a, o=b, z=z, start=round(t, 3), dur=d))
    t += d
SPEECH_END = round(t, 3)
TOTAL = round(SPEECH_END + END_CARD, 3)

chap_bounds = {}
for s in segs:
    c = chap_bounds.setdefault(s["chap"], [s["start"], s["start"] + s["dur"]])
    c[1] = round(s["start"] + s["dur"], 3)


def out_time(src, t_src):
    for s in segs:
        if s["src"] == src and s["i"] - 0.05 <= t_src <= s["o"] + 0.05:
            return round(s["start"] + max(0.0, t_src - s["i"]), 3)
    return None


# ---------------------------------------------------------------- Wörter
FIX = {"Enias,": "Elyas,", "Chequel": "Check-U", "Plätzees,": "Puzzles,", "Pfeilmotorik": "Feinmotorik",
       "Berufslimit": "Berufsleben"}


def words(src):
    out = []
    for seg in TR[src]:
        for ws, we, wt in seg["w"]:
            wt = FIX.get(wt.strip(), wt.strip())
            if wt == "–":
                continue
            if out and wt.startswith("-"):
                out[-1]["t"] += wt
                out[-1]["e"] = we
                continue
            out.append(dict(t=wt, s=ws, e=we))
    return out


def word_out(src, needle, nth=0):
    hits = [w for w in words(src) if needle.lower() in w["t"].lower()]
    res = []
    for w in hits:
        mid = (w["s"] + w["e"]) / 2
        for sg in segs:
            if sg["src"] == src and sg["i"] - 0.15 <= mid <= sg["o"]:
                res.append(round(sg["start"] + max(0.0, w["s"] - sg["i"]), 3))
    return res[nth]


groups = []
for s in segs:
    if s["chap"] == "hook":
        continue
    ws = [w for w in words(s["src"]) if s["i"] - 0.08 <= (w["s"] + w["e"]) / 2 <= s["o"]]
    cur = []
    for w in ws:
        st = out_time(s["src"], max(w["s"], s["i"]))
        en = out_time(s["src"], min(w["e"], s["o"]))
        item = dict(t=w["t"], s=st, e=en)
        if cur and (len(cur) >= 4 or len(" ".join(x["t"] for x in cur + [item])) > 28
                    or st - cur[-1]["e"] > 0.25):
            groups.append(cur)
            cur = []
        cur.append(item)
        if w["t"][-1] in ".,!?":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)

for k, g in enumerate(groups):
    g_start = max(0.0, g[0]["s"] - 0.06)
    nxt = groups[k + 1][0]["s"] - 0.06 if k + 1 < len(groups) else SPEECH_END
    g_end = min(nxt, g[-1]["e"] + 0.4, SPEECH_END)
    g_end = max(g_end, g_start + 0.35)
    groups[k] = dict(words=g, start=round(g_start, 3), end=round(g_end, 3))
for k in range(len(groups) - 1):
    if groups[k]["end"] > groups[k + 1]["start"]:
        groups[k]["end"] = groups[k + 1]["start"]

# ---------------------------------------------------------------- gemeinsame Bausteine
FONT_FACE = "\n".join(
    f"""@font-face {{ font-family: "Montserrat"; font-weight: {w}; font-style: normal;
      src: url("assets/fonts/montserrat-latin-{w}-normal.woff2") format("woff2"); }}"""
    for w in (500, 700, 800, 900)
)
TOKENS = """
  --ink: #ffffff;
  --accent: #2f6bff;
  --dark: #0e0f13;
"""


def scene(cid, dur, body, script, extra_css=""):
    return f"""<template>
  <style>
    {FONT_FACE}
    #root {{
      position: absolute;
      inset: 0;
      {TOKENS}
      font-family: "Montserrat", sans-serif;
      color: var(--ink);
      background: transparent;
    }}
    #root .chip {{
      position: absolute;
      display: inline-block;
      padding: 11px 20px 10px;
      background: var(--accent);
      color: var(--ink);
      font-weight: 800;
      font-size: 30px;
      letter-spacing: 0.12em;
      border-radius: 9px;
      white-space: nowrap;
    }}
    #root .title {{
      position: absolute;
      font-weight: 900;
      font-size: 100px;
      line-height: 1.02;
      letter-spacing: -0.02em;
      white-space: nowrap;
    }}
    #root .bar {{
      position: absolute;
      height: 10px;
      background: var(--accent);
      border-radius: 5px;
      transform-origin: 0 50%;
    }}
    #root .pill {{
      position: absolute;
      display: inline-block;
      padding: 15px 28px 14px;
      background: #ffffff;
      color: var(--dark);
      font-weight: 800;
      font-size: 36px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    {extra_css}
  </style>
  <div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}" data-duration="{dur}">
{body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{script}
    window.__timelines["{cid}"] = tl;
  </script>
</template>
"""


def pop_in(sel, at, dur=0.35, scale=0.82):
    return (f'    tl.fromTo("{sel}", {{ opacity: 0, scale: {scale} }}, '
            f'{{ opacity: 1, scale: 1, duration: {dur}, ease: "back.out(1.7)" }}, {at:.3f});\n')


def rise_in(sel, at, dur=0.45, y=36):
    return (f'    tl.fromTo("{sel}", {{ opacity: 0, y: {y}, filter: "blur(6px)" }}, '
            f'{{ opacity: 1, y: 0, filter: "blur(0px)", duration: {dur}, ease: "expo.out" }}, {at:.3f});\n')


def bar_in(sel, at, dur=0.4):
    return (f'    tl.fromTo("{sel}", {{ scaleX: 0 }}, '
            f'{{ scaleX: 1, duration: {dur}, ease: "power4.out" }}, {at:.3f});\n')


def fade_out(sel, at, dur=0.25):
    return (f'    tl.fromTo("{sel}", {{ opacity: 1 }}, '
            f'{{ opacity: 0, duration: {dur}, ease: "power2.in", immediateRender: false }}, {at:.3f});\n')


def esc(s):
    return html.escape(s)


def title_html(s):
    return "<br>".join(esc(x) for x in s.split("\n"))


scenes = {}
plan_text = {}


def rel(chap, t_abs):
    return round(t_abs - chap_bounds[chap][0], 3)


# ---------------------------------------------------------------- Hook
c = "hook"
d = round(chap_bounds[c][1] - chap_bounds[c][0], 3)
hw = [("Verantwortung", word_out("c5", "Verantwortung")), ("Engagement", word_out("c5", "Engagement")),
      ("Interesse", word_out("c5", "Interesse")), ("Kreativität", word_out("c5", "Kreativität"))]
body = f'    <div id="hook-chip" class="chip" style="left: {LX}px; top: 190px;">KOMPETENZVIDEO</div>\n'
script = '    tl.set("#hook-chip", { opacity: 1 }, 0);\n'
plan_text[c] = [(0.0, "Chip „KOMPETENZVIDEO“ (sofort sichtbar)", "keine")]
for k, (wd, ta) in enumerate(hw):
    y = 270 + k * 140
    tr = max(0.04, rel(c, ta) - 0.05)
    body += f'    <div id="hook-w{k}" class="hookword" style="left: {LX - 22}px; top: {y}px;"><span>{wd}</span></div>\n'
    if k == 0:
        tr = 0.0
        script += '    tl.set("#hook-w0", { opacity: 1 }, 0);\n'
    else:
        script += pop_in(f"#hook-w{k}", tr, 0.32, 0.6)
        script += f'    tl.to("#hook-w{k-1} span", {{ backgroundColor: "rgba(47,107,255,0)", duration: 0.12 }}, {tr:.3f});\n'
    script += f'    tl.fromTo("#hook-w{k} span", {{ backgroundColor: "rgba(47,107,255,0)" }}, {{ backgroundColor: "rgba(47,107,255,1)", duration: 0.12 }}, {tr:.3f});\n'
    plan_text[c].append((tr, f"„{wd}“ (112 px, gestapelt, aktives Wort blau hinterlegt)", "Pop" if k else "keine"))
extra = """
    #root .hookword { position: absolute; transform-origin: 0 50%; }
    #root .hookword span { display: inline-block; font-weight: 900; font-size: 112px; letter-spacing: -0.02em;
      padding: 4px 22px 10px; border-radius: 16px; }
"""
scenes[c] = scene(c, d, body, script, extra)

# ---------------------------------------------------------------- Intro
c = "intro"
d = round(chap_bounds[c][1] - chap_bounds[c][0], 3)
t_name = max(0.25, rel(c, word_out("c6", "Elyas")) - 0.2)
t_amb = rel(c, word_out("c6", "ambitioniert")) - 0.1
body = f"""    <div id="intro-hi" class="hi" style="left: {LX}px; top: 250px;">Hallo, ich bin</div>
    <div id="intro-name" class="title" style="left: {LX - 6}px; top: 310px; font-size: 170px;">{esc(NAME)}</div>
    <div id="intro-bar" class="bar" style="left: {LX}px; top: 500px; width: 180px;"></div>
    <div id="intro-sub" class="chip" style="left: {LX}px; top: 548px;">{esc(SUB.upper())}</div>
    <div id="intro-amb" class="pill" style="left: {LX}px; top: 640px;">Ziel: Beruf &amp; Studium</div>
"""
script = rise_in("#intro-hi", max(0.0, t_name - 0.5), 0.4, 20)
script += rise_in("#intro-name", t_name)
script += bar_in("#intro-bar", t_name + 0.15)
script += rise_in("#intro-sub", t_name + 0.25, 0.4, 20)
script += pop_in("#intro-amb", t_amb)
script += fade_out("#intro-hi, #intro-bar, #intro-name, #intro-sub, #intro-amb", d - 0.35, 0.25)
extra = "    #root .hi { position: absolute; font-weight: 700; font-size: 44px; color: rgba(255,255,255,0.7); white-space: nowrap; }\n"
plan_text[c] = [(max(0.0, t_name - 0.5), "„Hallo, ich bin“ (44 px, 70 % Weiß)", "Aufsteigen / Rise"),
                (t_name, f"Name „{NAME}“ (170 px, Black) + blauer Balken + Chip „{SUB}“", "Aufsteigen / Rise"),
                (t_amb, "Pille „Ziel: Beruf & Studium“", "Pop")]
scenes[c] = scene(c, d, body, script, extra)

# ---------------------------------------------------------------- Check-U
c = "checku"
d = round(chap_bounds[c][1] - chap_bounds[c][0], 3)
t_test = rel(c, word_out("c7", "Check-U")) - 0.1
items = [("Verantwortungsbereitschaft", "Verantwortungsbereitschaft"), ("Kommunikationsfähigkeit", "Kommunikationsfähigkeit"),
         ("Kreatives Denken", "kreatives"), ("Feinmotorik", "Feinmotorik")]
body = f"""    <div id="cu-chip" class="chip" style="left: {LX}px; top: 150px;">CHECK-U-TEST</div>
    <div id="cu-title" class="title" style="left: {LX - 4}px; top: 210px; font-size: 76px;">Meine Stärken</div>
"""
script = pop_in("#cu-chip", t_test)
script += rise_in("#cu-title", t_test + 0.1)
plan_text[c] = [(t_test, "Chip „CHECK-U-TEST“ + Titel „Meine Stärken“ (76 px)", "Pop / Aufsteigen")]
for k, (label, needle) in enumerate(items):
    ta = rel(c, word_out("c7", needle)) - 0.08
    y = 340 + k * 104
    body += f'    <div id="cu-i{k}" class="cu-row" style="top: {y}px;"><b>{k+1}</b><span>{esc(label)}</span></div>\n'
    script += rise_in(f"#cu-i{k}", ta, 0.4, 28)
    plan_text[c].append((ta, f"Listenpunkt {k+1}: „{label}“ (weiße Box, blaue Nummer)", "Aufsteigen / Rise"))
script += fade_out("#cu-chip, #cu-title, .cu-row", d - 0.3, 0.22)
extra = f"""
    #root .cu-row {{ position: absolute; left: {LX}px; height: 84px; display: flex; align-items: center; gap: 22px;
      padding: 0 32px 0 13px; background: #ffffff; border-radius: 16px; color: var(--dark); }}
    #root .cu-row b {{ display: inline-flex; width: 58px; height: 58px; border-radius: 12px; background: var(--accent);
      color: #fff; font-weight: 900; font-size: 34px; align-items: center; justify-content: center; }}
    #root .cu-row span {{ font-weight: 800; font-size: 40px; white-space: nowrap; }}
"""
scenes[c] = scene(c, d, body, script, extra)


# ---------------------------------------------------------------- Stärke-Kapitel
def chapter(c, num, title, extras):
    d = round(chap_bounds[c][1] - chap_bounds[c][0], 3)
    lines = title.count("\n") + 1
    size = 100
    bar_y = 210 + int(lines * size * 1.02) + 18
    body = (f'    <div id="{c}-num" class="num" style="left: {LX - 6}px; top: 60px;">{num:02d}</div>\n'
            f'    <div id="{c}-chip" class="chip" style="left: {LX}px; top: 150px;">STÄRKE {num:02d}</div>\n'
            f'    <div id="{c}-title" class="title" style="left: {LX - 4}px; top: 210px; font-size: {size}px;">{title_html(title)}</div>\n'
            f'    <div id="{c}-bar" class="bar" style="left: {LX}px; top: {bar_y}px; width: 180px;"></div>\n')
    script = pop_in(f"#{c}-chip", 0.32)
    script += rise_in(f"#{c}-title", 0.42)
    script += bar_in(f"#{c}-bar", 0.6)
    plan_text[c] = [(0.32, f"Chip „STÄRKE {num:02d}“ + Titel „{title.replace(chr(10), ' ')}“ (100 px, Black) + blauer Balken – bleibt das ganze Kapitel stehen", "Pop / Aufsteigen")]
    base_y = bar_y + 44
    for eid, label, t_in, t_out, row, x in extras:
        y = base_y + row * 92
        cls = "pill"
        body += f'    <div id="{eid}" class="{cls}" style="left: {x}px; top: {y}px;">{esc(label)}</div>\n'
        script += pop_in(f"#{eid}", t_in)
        if t_out < d - 0.3:
            script += fade_out(f"#{eid}", t_out, 0.22)
        plan_text[c].append((t_in, f"Pille „{label}“ (Zeile {row + 1})", "Pop"))
    script += fade_out(f"#{c}-chip, #{c}-title, #{c}-bar, #{c} .pill", d - 0.3, 0.22)
    extra = (f"    #root .num {{ position: absolute; font-weight: 900; font-size: 0px; }}\n")
    return scene(c, d, body.replace(f'    <div id="{c}-num" class="num" style="left: {LX - 6}px; top: 60px;">{num:02d}</div>\n', ""), script)


def tw(c, src, needle, nth=0, off=-0.08):
    return round(rel(c, word_out(src, needle, nth)) + off, 3)


c = "s1"
scenes[c] = chapter(c, 1, "Verantwortung", [
    ("s1-p1", "Stellv. Schulsprecher", tw(c, "c2", "stellvertretender"), 999, 0, LX),
    ("s1-p2", "Eine Stimme für Schüler & Lehrkräfte", tw(c, "c2", "Stimme"), 999, 1, LX),
    ("s1-p3", "Schulgemeinschaft stärken", tw(c, "c2", "Gemeinschaft", 1), 999, 2, LX),
])
c = "s2"
scenes[c] = chapter(c, 2, "Interesse &\nEngagement", [
    ("s2-p0", "Außerschulische Kurse", tw(c, "c3", "außerschulische"), 999, 0, LX),
    ("s2-p1", "Chemie", tw(c, "c3", "Chemie"), 999, 1, LX),
    ("s2-p2", "Biologie", tw(c, "c3", "Biologie"), 999, 1, LX + 210),
    ("s2-p3", "Technik", tw(c, "c3", "Technik"), 999, 1, LX + 442),
])
c = "s3"
scenes[c] = chapter(c, 3, "Kreativität", [
    ("s3-p1", "Videospiele", tw(c, "c1", "Videospiele"), 999, 0, LX),
    ("s3-p2", "Puzzles", tw(c, "c1", "Puzzles"), 999, 0, LX + 300),
    ("s3-p3", "Feinmotorik", tw(c, "c1", "Feinmotorik"), 999, 1, LX),
    ("s3-p4", "Kreatives Denken", tw(c, "c1", "kreativen"), 999, 1, LX + 300),
    ("s3-p5", "Eigenes Videospiel: gestalten & programmieren", tw(c, "c4", "gestalte"), 999, 2, LX),
])

# ---------------------------------------------------------------- Outro
c = "outro"
d = round(chap_bounds[c][1] - chap_bounds[c][0], 3)
labels = ["Verantwortung", "Engagement", "Interesse", "Kreativität"]
body = f"""    <div id="out-chip" class="chip" style="left: {LX}px; top: 150px;">DAS BRINGE ICH MIT</div>
"""
script = pop_in("#out-chip", 0.1)
for k, lab in enumerate(labels):
    y = 220 + k * 116
    body += f'    <div id="out-w{k}" class="title" style="left: {LX - 4}px; top: {y}px; font-size: 92px;">{lab}</div>\n'
    script += rise_in(f"#out-w{k}", 0.18 + k * 0.1, 0.45, 28)
plan_text[c] = [(0.1, "Chip „DAS BRINGE ICH MIT“ + die 4 Stärken groß untereinander (92 px), kurz nacheinander", "Aufsteigen / Rise")]
scenes[c] = scene(c, d, body, script)

# ---------------------------------------------------------------- Endkarte
c = "endcard"
body = f"""    <div id="end-bg" class="endbg"></div>
    <div id="end-chip" class="chip" style="left: {LX}px; top: 330px;">KOMPETENZVIDEO</div>
    <div id="end-name" class="title" style="left: {LX - 6}px; top: 390px; font-size: 170px;">{esc(NAME)}</div>
    <div id="end-bar" class="bar" style="left: {LX}px; top: 580px; width: 200px;"></div>
    <div id="end-line" class="endline" style="left: {LX}px; top: 630px;">Verantwortung · Engagement · Interesse · Kreativität</div>
    <div id="end-thx" class="endthx" style="left: {LX}px; top: 710px;">Danke fürs Zuschauen!</div>
"""
script = '    tl.fromTo("#end-bg", { opacity: 0 }, { opacity: 1, duration: 0.35, ease: "power2.inOut" }, 0);\n'
script += pop_in("#end-chip", 0.25)
script += rise_in("#end-name", 0.32)
script += bar_in("#end-bar", 0.5)
script += rise_in("#end-line", 0.62, 0.45, 24)
script += rise_in("#end-thx", 0.9, 0.45, 24)
extra = """
    #root .endbg { position: absolute; inset: 0; background: var(--dark); }
    #root .endline { position: absolute; font-weight: 700; font-size: 46px; color: rgba(255,255,255,0.88); white-space: nowrap; }
    #root .endthx { position: absolute; font-weight: 500; font-size: 38px; color: rgba(255,255,255,0.6); white-space: nowrap; }
"""
scenes[c] = scene(c, END_CARD, body, script, extra)
plan_text["endcard"] = [(0.0, "Neue Seite, Hintergrund #0E0F13", "Übergang „Auflösen“"),
                        (0.25, f"Chip „KOMPETENZVIDEO“, Name „{NAME}“ (170 px), Balken, Stärken-Zeile, „Danke fürs Zuschauen!“", "Aufsteigen / Rise")]

# ---------------------------------------------------------------- Untertitel (links unten)
cap_body = ""
cap_script = ""
for k, g in enumerate(groups):
    txt = " ".join(w["t"] for w in g["words"])
    size = min(54, int(LW / max(1, len(txt) * 0.63)))
    spans = "".join(f'<span id="cw{k}-{j}" class="w">{esc(w["t"])}</span> ' for j, w in enumerate(g["words"]))
    cap_body += f'    <div id="cg{k}" class="cg" style="font-size: {size}px;">{spans.strip()}</div>\n'
    st, en = g["start"], g["end"]
    cap_script += f'    tl.set("#cg{k}", {{ opacity: 1, visibility: "visible" }}, {st:.3f});\n'
    cap_script += f'    tl.fromTo("#cg{k}", {{ y: 10 }}, {{ y: 0, duration: 0.14, ease: "power2.out" }}, {st:.3f});\n'
    for j, w in enumerate(g["words"]):
        ws = max(st, w["s"] - 0.03)
        we = g["words"][j + 1]["s"] - 0.03 if j + 1 < len(g["words"]) else en
        if we <= ws:
            continue
        cap_script += f'    tl.set("#cw{k}-{j}", {{ backgroundColor: "rgba(47,107,255,1)" }}, {ws:.3f});\n'
        cap_script += f'    tl.set("#cw{k}-{j}", {{ backgroundColor: "rgba(47,107,255,0)" }}, {we:.3f});\n'
    cap_script += f'    tl.set("#cg{k}", {{ opacity: 0, visibility: "hidden" }}, {en:.3f});\n'
cap_extra = f"""
    #root .cg {{ position: absolute; left: {LX - 12}px; top: 878px; width: {LW + 40}px; text-align: left; opacity: 0; visibility: hidden;
      font-weight: 800; line-height: 1.25; white-space: nowrap; overflow: visible; }}
    #root .cg .w {{ display: inline-block; padding: 2px 12px 6px; border-radius: 10px; color: #fff;
      background-color: rgba(47,107,255,0); }}
"""
scenes["captions"] = scene("captions", SPEECH_END, cap_body, cap_script, cap_extra)

# ---------------------------------------------------------------- Übergänge (Farbwischer bei den Stärke-Kapiteln)
wipe_at = [chap_bounds[k][0] for k in ("s1", "s2", "s3")]
wb, ws_ = "", ""
for k, t0 in enumerate(wipe_at):
    wb += f'    <div id="wipe{k}" class="wipe"></div>\n'
    ws_ += (f'    tl.fromTo("#wipe{k}", {{ x: {W + 40} }}, {{ x: 0, duration: 0.22, ease: "power3.in" }}, {t0 - 0.22:.3f});\n'
            f'    tl.to("#wipe{k}", {{ x: -{W + 40}, duration: 0.28, ease: "power3.out" }}, {t0:.3f});\n')
wipe_extra = f"    #root .wipe {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; background: var(--accent); }}\n"
scenes["wipes"] = scene("wipes", SPEECH_END, wb, ws_, wipe_extra)

# ---------------------------------------------------------------- Dateien schreiben
(ROOT / "compositions").mkdir(exist_ok=True)
for cid, src in scenes.items():
    (ROOT / "compositions" / f"{cid}.html").write_text(src)

videos = ""
for k, s in enumerate(segs):
    z = ZOOM[s["z"]]
    videos += f"""        <div class="frame" style="transform: scale({z}); transform-origin: 50% 24%;">
          <video id="v{k+1:02d}" class="clip" src="assets/{s['src']}.mp4" data-start="{s['start']}" data-duration="{s['dur']}"
            data-media-start="{s['i']}" data-has-audio="true" data-volume="1" data-fade-in="0.03" data-fade-out="0.04"
            data-track-index="0" playsinline></video>
        </div>
"""

hosts = ""
for cid in ("hook", "intro", "checku", "s1", "s2", "s3", "outro"):
    a, b = chap_bounds[cid]
    hosts += (f'      <div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" '
              f'data-start="{a}" data-duration="{round(b - a, 3)}" data-track-index="1" data-track-kind="graphics" '
              f'data-width="{W}" data-height="{H}" style="z-index: 5;"></div>\n')
hosts += (f'      <div id="endcard" data-composition-id="endcard" data-composition-src="compositions/endcard.html" '
          f'data-start="{SPEECH_END}" data-duration="{END_CARD}" data-track-index="1" data-track-kind="graphics" '
          f'data-width="{W}" data-height="{H}" style="z-index: 9;"></div>\n')
hosts += (f'      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" '
          f'data-start="0" data-duration="{SPEECH_END}" data-track-index="2" data-track-kind="captions" '
          f'data-width="{W}" data-height="{H}" style="z-index: 6;"></div>\n')
hosts += (f'      <div id="wipes" data-composition-id="wipes" data-composition-src="compositions/wipes.html" '
          f'data-start="0" data-duration="{SPEECH_END}" data-track-index="3" data-track-kind="graphics" '
          f'data-width="{W}" data-height="{H}" style="z-index: 8;"></div>\n')

index = f"""<!doctype html>
<html lang="de">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
      {FONT_FACE}
      :root {{{TOKENS}}}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: var(--dark); }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; background: var(--dark); font-family: "Montserrat", sans-serif; }}
      #backplate {{ position: absolute; left: {FX + 26}px; top: {FY + 26}px; width: {FW}px; height: {FH}px; border-radius: 28px; background: var(--accent); z-index: 1; }}
      #window {{ position: absolute; left: {FX}px; top: {FY}px; width: {FW}px; height: {FH}px; border-radius: 28px; overflow: hidden; background: #000; z-index: 2; }}
      .frame {{ position: absolute; left: 0; top: 0; width: {FW}px; height: {FH}px; }}
      .frame video {{ position: absolute; left: 0; top: 0; width: {FW}px; height: {FH}px; object-fit: cover; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
      <div id="backplate"></div>
      <div id="window" data-layout-allow-overflow>
{videos}      </div>
{hosts}    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
(ROOT / "index.html").write_text(index)


# ---------------------------------------------------------------- Schnittplan für Canva
def ts(x):
    m = int(x // 60)
    return f"{m}:{x - 60 * m:05.2f}"


SRC_NAMES = {"c1": "Clip „Freizeit / Puzzles“", "c2": "Clip „Verantwortung“", "c3": "Clip „Naturwissenschaften“",
             "c4": "Clip „Videospiel programmieren“", "c5": "Clip „Abschluss (Verantwortung, Engagement …)“",
             "c6": "Clip „Hallo, ich bin …“", "c7": "Clip „Check-U-Test“"}
CHAP_NAMES = {"hook": "Hook", "intro": "Vorstellung", "checku": "Check-U-Test", "s1": "Stärke 01 – Verantwortung",
              "s2": "Stärke 02 – Interesse & Engagement", "s3": "Stärke 03 – Kreativität", "outro": "Abschluss",
              "endcard": "Endkarte"}
md = ["# Schnittplan Kompetenzvideo (für Canva)\n",
      f"Gesamtlänge: **{TOTAL:.1f} s** · Querformat 1920 × 1080 (16:9) · 30 fps\n",
      "## Layout\n",
      "1. Design „Video (1920 × 1080)“ anlegen, Hintergrundfarbe `#0E0F13`, alle 7 Rohclips hochladen.",
      f"2. **Rahmen rechts**: Rechteck-Rahmen 540 × 960 px, Position x {FX} / y {FY}, Eckenradius 28. "
      "Dahinter ein blaues Rechteck (`#2F6BFF`, gleiche Größe und Rundung), 26 px nach rechts unten versetzt.",
      "3. Die Clips kommen in den Rahmen (Clip in den Rahmen ziehen). Zoom = im Rahmen doppelklicken und vergrößern, "
      "Gesicht bleibt auf gleicher Höhe: „Totale“ = 100 %, „Nah“ = 116 %, „Extra nah“ = 124 %. "
      "Der Wechsel Totale ↔ Nah bei jedem Schnitt ist der Jump-Cut-Stil.",
      f"4. **Linke Spalte** (ab x {LX}): alle Titel, Listen und Untertitel, linksbündig.",
      "5. Bei jedem Clip: *Bearbeiten → Anpassen*: Kontrast +6, Helligkeit +2, Sättigung +8 (dezent).",
      "6. Schrift überall **Montserrat** (Black = 900, ExtraBold = 800). Farben: Blau `#2F6BFF`, Weiß `#FFFFFF`, Dunkel `#0E0F13`.",
      "7. Untertitel: *Text → Automatische Untertitel* (Deutsch), Stil mit Wort-Hervorhebung in `#2F6BFF`, "
      "linksbündig unten links (y ≈ 880), ExtraBold ca. 54 px. Im Hook (erste 3 s) Untertitel löschen.",
      "8. Musik (optional): ruhiger Lo-Fi/Corporate-Beat aus der Canva-Bibliothek, Lautstärke 10–15 %.\n",
      "## Clips in Reihenfolge\n",
      "| # | Kapitel | Start im Video | Länge | Quelle | Zuschnitt (von – bis im Rohclip) | Zoom |",
      "|---|---|---|---|---|---|---|"]
for k, s in enumerate(segs):
    md.append(f"| {k+1} | {CHAP_NAMES[s['chap']]} | {ts(s['start'])} | {s['dur']:.2f} s | {SRC_NAMES[s['src']]} | "
              f"{s['i']:.2f} s – {s['o']:.2f} s | {ZOOM_PCT[s['z']]} |")
md.append(f"| {len(segs)+1} | Endkarte | {ts(SPEECH_END)} | {END_CARD:.2f} s | – (Hintergrund #0E0F13) | – | – |\n")
md.append("## Übergänge\n")
md.append("1. Zwischen den Clips innerhalb eines Kapitels: **kein Übergang** (harter Schnitt + Zoomwechsel).")
md.append("2. Vor Stärke 01, 02 und 03: Übergang **„Farbwischen“ / Color wipe** in Blau `#2F6BFF`, von rechts nach links, ca. 0,5 s.")
md.append("3. Vor der Endkarte: Übergang **„Auflösen“ / Dissolve**, ca. 0,35 s.\n")
md.append("## Texteinblendungen\n")
md.append("Zeiten sind Zeitpunkte im fertigen Video. Animationen sind die Canva-Animationen mit dem gleichen Namen. "
          "Jede Einblendung verschwindet zum Kapitelende mit *Ausblenden*.\n")
for chap in ("hook", "intro", "checku", "s1", "s2", "s3", "outro", "endcard"):
    md.append(f"### {CHAP_NAMES[chap]}\n")
    base = chap_bounds[chap][0] if chap in chap_bounds else SPEECH_END
    for k, (tt, txt, anim) in enumerate(sorted(plan_text.get(chap, []))):
        md.append(f"{k+1}. ab {ts(base + tt)} – {txt} – Animation: *{anim}*")
    md.append("")
md.append("## Gestaltung der Elemente\n")
md.append("1. **Chip**: Rechteck mit abgerundeten Ecken (Radius 9), Blau, Text Weiß, ExtraBold 30 px, Großbuchstaben, Laufweite +120.")
md.append("2. **Pille**: Rechteck mit voller Rundung, Weiß, Text Dunkel, ExtraBold 36 px; mehrere Pillen stapeln sich zeilenweise (92 px Abstand).")
md.append("3. **Titel**: Montserrat Black 100 px, Weiß; darunter blauer Balken (180 × 10 px, abgerundet).")
(ROOT / "SCHNITTPLAN.md").write_text("\n".join(md) + "\n")

print(f"Gesamt {TOTAL:.2f} s (Sprache {SPEECH_END:.2f} s), {len(segs)} Clips, {len(groups)} Untertitel-Gruppen")
