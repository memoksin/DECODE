"""DEC-76: SDD 3.1 class diagram (Logical View).

One class list -> docs/sdd/class-diagram.drawio (edit in draw.io)
               -> class-diagram.svg (rendered to PNG with Chromium/Playwright).
Names follow the SRS ERD (docs/srs/erd.drawio). Stdlib only.

Run: python3 experiments/dec-76/classes.py  (self-check: --test)
"""

import html
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "sdd")
FONT = "Arial"
FS = 20  # font size
LH = 26  # line height
HEAD = 36  # name compartment
ST = 24  # extra height for a stereotype line
CW = 11.0  # approx char width at FS
GAPX = 230
GAPY = 110
X0, Y0 = 20, 20

# name: (col, row, stereotype, attributes, methods)
CLASSES = {
    "GazeModel": (
        0,
        0,
        "",
        [
            "-weights : float[]",
            "-error : float",
        ],
        [
            "+fit(samples : List<GazeSample>) : void",
            "+estimate(frame : Frame) : Point",
        ],
    ),
    "Candidate": (
        1,
        0,
        "",
        [
            "-candidateId : int",
            "-name : String",
            "-consentGiven : boolean",
            "-calibrationError : float",
            "-gazeModel : GazeModel",
            "-scanpaths : List<Scanpath>",
        ],
        [
            "+giveConsent(answer : boolean) : void",
            "+calibrate(points : List<Point>) : float",
        ],
    ),
    "Session": (
        2,
        0,
        "",
        [
            "-sessionId : int",
            "-sessionName : String",
            "-startTime : DateTime",
            "-endTime : DateTime",
            "-candidates : List<Candidate>",
            "-stimuli : List<CodeStimulus>",
        ],
        [
            "+addCandidate(c : Candidate) : void",
            "+end() : void",
        ],
    ),
    "Interviewer": (
        3,
        0,
        "",
        [
            "-interviewerId : int",
            "-name : String",
            "-email : String",
            "-sessions : List<Session>",
        ],
        [
            "+openSession(name : String) : Session",
        ],
    ),
    "Fixation": (
        0,
        1,
        "",
        [
            "-x : float",
            "-y : float",
            "-startMs : int",
            "-durationMs : int",
            "-aoiId : String",
        ],
        [],
    ),
    "Scanpath": (
        1,
        1,
        "",
        [
            "-scanpathId : int",
            "-fixations : List<Fixation>",
            "-stimulus : CodeStimulus",
        ],
        [
            "+addFixation(f : Fixation) : void",
            "+aoiSequence() : List<String>",
            "+similarity(t : TrendingPath) : float",
        ],
    ),
    "CodeStimulus": (
        2,
        1,
        "",
        [
            "-stimulusId : int",
            "-title : String",
            "-language : String",
            "-aois : List<AOI>",
        ],
        [
            "+findAOI(p : Point) : AOI",
        ],
    ),
    "AOI": (
        3,
        1,
        "",
        [
            "-aoiId : String",
            "-x : float",
            "-y : float",
            "-width : float",
            "-height : float",
        ],
        [
            "+contains(p : Point) : boolean",
        ],
    ),
    "ExperienceLevel": (
        1.5,
        3,
        "«enumeration»",
        [
            "NOVICE",
            "EXPERIENCED",
        ],
        None,
    ),
    "Classification": (
        1,
        2,
        "",
        [
            "-predictedClass : ExperienceLevel",
            "-noviceSim : float",
            "-experiencedSim : float",
            "-reliable : boolean",
            "-scanpath : Scanpath",
        ],
        [
            "+classify(novice : TrendingPath,",
            "    experienced : TrendingPath) : void",
        ],
    ),
    "TrendingPath": (
        2,
        2,
        "",
        [
            "-level : ExperienceLevel",
            "-aoiSequence : List<String>",
            "-stimulus : CodeStimulus",
        ],
        [],
    ),
    "Dataset": (
        3,
        2,
        "",
        [
            "-datasetId : int",
            "-name : String",
            "-source : String",
        ],
        [
            "+buildTrendingPath(s : CodeStimulus,",
            "    level : ExperienceLevel) : TrendingPath",
        ],
    ),
}

# (a, b, kind, name, mult_a, mult_b)
# kind: assoc | comp (filled diamond at a) | aggr | nav (open arrow a -> b)
EDGES = [
    ("Candidate", "GazeModel", "comp", "", "1", "0..1"),
    ("Session", "Candidate", "assoc", "attends", "1", "0..*"),
    ("Interviewer", "Session", "assoc", "conducts", "1", "0..*"),
    ("Session", "CodeStimulus", "assoc", "shows", "0..*", "1..*"),
    ("Candidate", "Scanpath", "assoc", "reads", "1", "0..*"),
    ("Scanpath", "Fixation", "comp", "", "1", "1..*"),
    ("Scanpath", "CodeStimulus", "assoc", "recorded on", "0..*", "1"),
    ("CodeStimulus", "AOI", "comp", "", "1", "1..*"),
    ("Classification", "Scanpath", "nav", "classifies", "0..1", "1"),
    ("Classification", "TrendingPath", "nav", "compared with", "0..*", "2"),
    ("TrendingPath", "CodeStimulus", "assoc", "built for", "0..*", "1"),
    ("Dataset", "TrendingPath", "assoc", "builds (offline)", "1", "0..*"),
    ("Classification", "ExperienceLevel", "dep", "«use»", "", ""),
    ("TrendingPath", "ExperienceLevel", "dep", "«use»", "", ""),
]


def lines(name):
    """Stereotype, attributes and methods of a class."""
    _, _, st, attrs, meths = CLASSES[name]
    return st, attrs, meths


def height(name):
    """Box height of a class in pixels."""
    st, attrs, meths = lines(name)
    h = HEAD + (ST if st else 0) + len(attrs) * LH + 8
    if meths is not None:
        h += 8 + max(len(meths), 0) * LH + (8 if meths else 0)
    return h


COLW = [
    max(max(len(x) for x in c[3] + (c[4] or []) + [k]) * CW + 24 for k, c in CLASSES.items() if c[0] == col)
    for col in range(4)
]
ROWH = [max(height(n) for n, c in CLASSES.items() if c[1] == r) for r in range(4)]
COLX = [X0 + sum(COLW[:i]) + GAPX * i for i in range(4)]
ROWY = [Y0 + sum(ROWH[:i]) + GAPY * i for i in range(4)]
ENUMW = 260
W = COLX[-1] + COLW[-1] + 20
H = ROWY[-1] + ROWH[-1] + 20


def box(name):
    """Box (x, y, w, h) of a class."""
    col, row = CLASSES[name][:2]
    if col != int(col):  # between two columns (enum)
        c = int(col)
        mid = (COLX[c] + COLW[c] + COLX[c + 1]) / 2
        return mid - ENUMW / 2, ROWY[row], ENUMW, height(name)
    return COLX[col], ROWY[row], COLW[col], height(name)


def anchors(a, b):
    """Facing-side midpoints (grid layout: same row -> sides, same col -> top/bottom)."""
    ax, ay, aw, ah = box(a)
    bx, by, bw, bh = box(b)
    ca, cb = CLASSES[a][:2], CLASSES[b][:2]
    if ca[0] != int(ca[0]) or cb[0] != int(cb[0]):  # enum: bottom-centre -> top
        return (ax + aw / 2, ay + ah), (bx + bw / 2 + (-40 if ax < bx else 40), by)
    if ca[1] == cb[1]:  # same row
        y = min(ay + ah, by + bh) / 2 + max(ay, by) / 2
        y = max(ay, by) + 52
        if ax < bx:
            return (ax + aw, y), (bx, y)
        return (ax, y), (bx + bw, y)
    x = max(ax, bx) + min(aw, bw) / 2
    if ay < by:
        return (x, ay + ah), (x, by)
    return (x, ay), (x, by + bh)


def drawio():
    """Write the editable draw.io file to docs/sdd/."""
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for n in CLASSES:
        st, attrs, meths = lines(n)
        x, y, w, h = box(n)
        title = f"{html.escape(st)}<br><b>{n}</b>" if st else n
        head = HEAD + (ST if st else 0)
        cells.append(
            f'<mxCell id="{n}" value="{html.escape(title, quote=True)}" style="swimlane;'
            f"fontStyle={0 if st else 1};align=center;verticalAlign=top;childLayout=stackLayout;"
            f"horizontal=1;startSize={head};horizontalStack=0;resizeParent=1;resizeParentMax=0;"
            f'resizeLast=0;collapsible=0;marginBottom=0;html=1;fontFamily={FONT};fontSize={FS};" '
            f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" '
            'as="geometry"/></mxCell>'
        )
        txt = (
            "text;strokeColor=none;fillColor=none;align=left;verticalAlign=top;spacingLeft=4;"
            f"spacingRight=4;rotatable=0;html=1;fontFamily={FONT};fontSize={FS};"
        )
        ah = len(attrs) * LH + 8
        val = "<br>".join(html.escape(s).replace(" ", "&nbsp;") for s in attrs)
        cells.append(
            f'<mxCell id="{n}_a" value="{html.escape(val, quote=True)}" style="{txt}" '
            f'vertex="1" parent="{n}"><mxGeometry y="{head}" width="{w}" height="{ah}" '
            'as="geometry"/></mxCell>'
        )
        if meths is not None:
            cells.append(
                f'<mxCell id="{n}_l" value="" style="line;strokeWidth=1;fillColor=none;align=left;'
                "verticalAlign=middle;spacingTop=-1;spacingLeft=3;spacingRight=3;rotatable=0;"
                'labelPosition=right;points=[];portConstraint=eastwest;" vertex="1" '
                f'parent="{n}"><mxGeometry y="{head + ah}" width="{w}" height="8" as="geometry"/></mxCell>'
            )
            mh = h - head - ah - 8
            val = "<br>".join(html.escape(s).replace(" ", "&nbsp;") for s in meths)
            cells.append(
                f'<mxCell id="{n}_m" value="{html.escape(val, quote=True)}" style="{txt}" '
                f'vertex="1" parent="{n}"><mxGeometry y="{head + ah + 8}" width="{w}" '
                f'height="{mh}" as="geometry"/></mxCell>'
            )
    for i, (a, b, kind, name, ma, mb) in enumerate(EDGES):
        (x1, y1), (x2, y2) = anchors(a, b)
        ax, ay, aw, ah = box(a)
        bx, by, bw, bh = box(b)
        ends = {
            "assoc": "startArrow=none;endArrow=none;",
            "comp": "startArrow=diamondThin;startFill=1;startSize=14;endArrow=none;",
            "aggr": "startArrow=diamondThin;startFill=0;startSize=14;endArrow=none;",
            "nav": "startArrow=none;endArrow=open;endSize=10;",
            "dep": "startArrow=none;endArrow=open;endSize=10;dashed=1;",
        }[kind]
        style = (
            ends + "html=1;rounded=0;edgeStyle=none;"
            f"exitX={round((x1 - ax) / aw, 3)};exitY={round((y1 - ay) / ah, 3)};exitDx=0;exitDy=0;"
            f"entryX={round((x2 - bx) / bw, 3)};entryY={round((y2 - by) / bh, 3)};entryDx=0;entryDy=0;"
            f"fontFamily={FONT};fontSize={FS};labelBackgroundColor=#ffffff;"
        )
        cells.append(
            f'<mxCell id="e{i}" value="{html.escape(name)}" style="{style}" edge="1" '
            f'parent="1" source="{a}" target="{b}"><mxGeometry relative="1" '
            'as="geometry"/></mxCell>'
        )
        for j, (m, rx) in enumerate(((ma, -0.75), (mb, 0.75))):
            if not m:
                continue
            horiz = abs(y1 - y2) < 1
            off = (0, -16) if horiz else (22, 0)
            cells.append(
                f'<mxCell id="e{i}_m{j}" value="{m}" style="edgeLabel;resizable=0;html=1;'
                f'fontFamily={FONT};fontSize={FS};labelBackgroundColor=none;" vertex="1" '
                f'connectable="0" parent="e{i}"><mxGeometry x="{rx}" relative="1" as="geometry">'
                f'<mxPoint x="{off[0]}" y="{off[1]}" as="offset"/></mxGeometry></mxCell>'
            )
    xml = (
        '<mxfile><diagram name="Class diagram" id="cls">'
        '<mxGraphModel grid="0" page="0"><root>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n"
    )
    with open(os.path.join(OUT, "class-diagram.drawio"), "w", encoding="utf-8") as f:
        f.write(xml)


def t(x, y, s, anchor="start", bold=False, size=FS):
    """One SVG text element."""
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
        f'font-weight="{"bold" if bold else "normal"}" dominant-baseline="middle" '
        f'xml:space="preserve">{html.escape(s)}</text>'
    )


def svg_class(n, sk):
    """SVG parts for one class box."""
    p = []
    st, attrs, meths = lines(n)
    x, y, w, h = box(n)
    for s in attrs + (meths or []):
        assert len(s) * CW < w - 8, (n, s)
    head = HEAD + (ST if st else 0)
    p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" {sk}/>')
    if st:
        p.append(t(x + w / 2, y + 18, st, "middle"))
        p.append(t(x + w / 2, y + 44, n, "middle", True))
    else:
        p.append(t(x + w / 2, y + HEAD / 2, n, "middle", True))
    p.append(f'<line x1="{x}" y1="{y + head}" x2="{x + w}" y2="{y + head}" {sk}/>')
    yy = y + head + 4 + LH / 2
    for s in attrs:
        p.append(t(x + 6, yy, s))
        yy += LH
    if meths is not None:
        ly = y + head + len(attrs) * LH + 8
        p.append(f'<line x1="{x}" y1="{ly}" x2="{x + w}" y2="{ly}" {sk}/>')
        yy = ly + 8 + LH / 2
        for s in meths:
            p.append(t(x + 6, yy, s))
            yy += LH
    return p


def svg_ends(kind, x1, y1, x2, y2, sk):
    """Diamond (composition/aggregation) or open arrow head for one edge."""
    dx, dy = x2 - x1, y2 - y1
    ln = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / ln, dy / ln
    if kind in ("comp", "aggr"):
        size, half = 22, 8
        pts = [
            (x1, y1),
            (x1 + ux * size / 2 - uy * half, y1 + uy * size / 2 + ux * half),
            (x1 + ux * size, y1 + uy * size),
            (x1 + ux * size / 2 + uy * half, y1 + uy * size / 2 - ux * half),
        ]
        fill = "#333" if kind == "comp" else "#fff"
        return [f'<polygon points="{" ".join(f"{a_},{b_}" for a_, b_ in pts)}" fill="{fill}" {sk}/>']
    if kind in ("nav", "dep"):
        size, half = 15, 8
        head = f"{x2 - ux * size - uy * half},{y2 - uy * size + ux * half} {x2},{y2} "
        tail = f"{x2 - ux * size + uy * half},{y2 - uy * size - ux * half}"
        return [f'<polyline points="{head}{tail}" fill="none" {sk}/>']
    return []


def svg_edge(edge, sk):
    """SVG parts for one relationship: line, ends, name and multiplicities."""
    a, b, kind, name, ma, mb = edge
    (x1, y1), (x2, y2) = anchors(a, b)
    dash = ' stroke-dasharray="6,4"' if kind == "dep" else ""
    p = [f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" {sk}{dash}/>']
    p += svg_ends(kind, x1, y1, x2, y2, sk)
    dx, dy = x2 - x1, y2 - y1
    if name:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        tw = len(name) * CW + 6
        p.append(f'<rect x="{mx - tw / 2}" y="{my - 13}" width="{tw}" height="26" fill="#fff"/>')
        p.append(t(mx, my, name, "middle"))
    for m, f in ((ma, 0.125), (mb, 0.875)):
        if not m:
            continue
        px, py = x1 + dx * f, y1 + dy * f
        if abs(dy) < 1:
            p.append(t(px, py - 16, m, "middle"))
        else:
            p.append(t(px + 10, py, m, "start"))
    return p


def svg():
    """Render the class diagram as SVG next to this script; return path, width, height."""
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
        '<rect width="100%" height="100%" fill="#fff"/>',
    ]
    sk = 'stroke="#333" stroke-width="1.1"'
    for n in CLASSES:
        p += svg_class(n, sk)
    for e in EDGES:
        p += svg_edge(e, sk)
    p.append("</svg>")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "class-diagram.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(p))
    return path, W, H


def self_test():
    """Check that every text line fits its box and every edge joins two known classes."""
    for n in CLASSES:
        _, attrs, meths = lines(n)
        _, _, w, _ = box(n)
        for s in attrs + (meths or []) + [n]:
            assert len(s) * CW < w - 8, (n, s)
    for a, b, kind, *_ in EDGES:
        assert a in CLASSES and b in CLASSES, (a, b)
        assert kind in ("assoc", "comp", "aggr", "nav", "dep"), kind
    print("ok")


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    else:
        drawio()
        print(*svg())
