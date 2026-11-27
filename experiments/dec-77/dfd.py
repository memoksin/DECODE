"""DEC-77: SDD 3.2.3 level-0 DFD.

One element list -> docs/sdd/dfd-level-0.drawio (edit in draw.io)
                 -> dfd-level-0.svg (rendered to PNG with Chromium/Playwright).
Layout: Sude's vertical draft (27 Nov 2026): processes in one centre column,
entities and stores on both sides, orthogonal flows, font 20 for the report.
Notation: Gane-Sarson style boxes. Stdlib only.

Run: python3 experiments/dec-77/dfd.py
"""
import html
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "sdd")
FONT = "Arial"
FS = 20
PFILL = "#E3EAF5"

# columns (centre x) and rows (centre y)
LX, PX, RX = 205, 700, 1205
ROW = {k: v for k, v in zip(["int", 1, 2, 3, 4, 5, 6, 7], [50, 220, 390, 560, 730, 900, 1070, 1240])}
L1, L2, R1, R2 = 22, 58, 1370, 1408      # outer lanes
PW, PH = 300, 110                         # process box
W, H = 1430, 1320

# id: (kind, label, cx, cy, w, h)
NODES = {
    "int": ("ent", "INTERVIEWER", PX, ROW["int"], 250, 60),
    "p1": ("proc", "1.0|OPEN SESSION", PX, ROW[1], PW, PH),
    "p2": ("proc", "2.0|GET CONSENT & CALIBRATE", PX, ROW[2], PW, PH),
    "p3": ("proc", "3.0|ESTIMATE GAZE", PX, ROW[3], PW, PH),
    "p4": ("proc", "4.0|GENERATE SCANPATH", PX, ROW[4], PW, PH),
    "p5": ("proc", "5.0|CLASSIFY EXPERIENCE", PX, ROW[5], PW, PH),
    "p6": ("proc", "6.0|REPORT RESULTS", PX, ROW[6], PW, PH),
    "p7": ("proc", "7.0|BUILD TRENDING PATHS (OFFLINE)", PX, ROW[7], PW, PH),
    "d1": ("store", "D1 | SESSIONS", LX, ROW[1], 230, 60),
    "can": ("ent", "CANDIDATE", LX, ROW[2], 230, 60),
    "mir": ("ent", "MIROTALK", LX, ROW[3], 230, 60),
    "d4": ("store", "D4 | TRENDING PATHS", LX, ROW[5], 250, 60),
    "d2": ("store", "D2 | CANDIDATES", RX, ROW[2], 250, 60),
    "d5": ("store", "D5 | GAZE DATA", RX, ROW[3], 250, 60),
    "d3": ("store", "D3 | CODE STIMULI", RX, ROW[4], 250, 60),
    "ds": ("ent", "EYE-TRACKING DATASET", RX, ROW[7], 270, 60),
}


def L(n):  # left edge x
    return NODES[n][2] - NODES[n][4] / 2


def R(n):
    return NODES[n][2] + NODES[n][4] / 2


def T(n):
    return NODES[n][3] - NODES[n][5] / 2


def B(n):
    return NODES[n][3] + NODES[n][5] / 2


def Y(n, d=0):
    return NODES[n][3] + d


# (src, dst, label, [points...], label_frac, (dx, dy), anchor)
# points: full polyline from src boundary to dst boundary.
EDGES = [
    ("p1", "int", "Join Link", [(PX - 60, T("p1")), (PX - 60, B("int"))], 0.5, (-10, 0), "end"),
    ("int", "p1", "Session Details", [(PX + 60, B("int")), (PX + 60, T("p1"))], 0.5, (10, 0), "start"),
    ("p1", "d1", "Session Info", [(L("p1"), Y("p1")), (R("d1"), Y("d1"))], 0.5, (0, -16), "middle"),
    ("p1", "p2", "Session Info", [(PX, B("p1")), (PX, T("p2"))], 0.5, (10, 0), "start"),
    ("p2", "can", "Calibration\nPoints", [(L("p2"), Y("p2", -20)), (R("can"), Y("can", -20))], 0.5, (0, -30), "middle"),
    ("can", "p2", "Consent,\nCalibration Frames", [(R("can"), Y("can", 20)), (L("p2"), Y("p2", 20))], 0.5, (0, 32), "middle"),
    ("p2", "d2", "Consent,\nCalibration Error", [(R("p2"), Y("p2")), (L("d2"), Y("d2"))], 0.5, (0, -30), "middle"),
    ("p2", "p3", "Gaze Model", [(PX, B("p2")), (PX, T("p3"))], 0.5, (10, 0), "start"),
    ("mir", "p3", "Webcam\nRecording", [(R("mir"), Y("mir")), (L("p3"), Y("p3"))], 0.5, (0, -30), "middle"),
    ("p3", "d5", "Gaze Points", [(R("p3"), Y("p3")), (L("d5"), Y("d5"))], 0.5, (0, -16), "middle"),
    ("p3", "p4", "Gaze Points", [(PX, B("p3")), (PX, T("p4"))], 0.5, (10, 0), "start"),
    ("d3", "p4", "Code AOIs", [(L("d3"), Y("d3", -12)), (R("p4"), Y("p4", -12))], 0.5, (0, -16), "middle"),
    ("p4", "p5", "Scanpath", [(PX, B("p4")), (PX, T("p5"))], 0.5, (10, 0), "start"),
    ("d4", "p5", "Trending Paths", [(R("d4"), Y("d4")), (L("p5"), Y("p5"))], 0.5, (0, -16), "middle"),
    ("p5", "d2", "Scanpath, Result",
     [(R("p5"), Y("p5")), (R1, Y("p5")), (R1, Y("d2", 15)), (R("d2"), Y("d2", 15))], 0.37, (0, -16), "middle"),
    ("d2", "p6", "Candidate Results",
     [(R("d2"), Y("d2", -15)), (R2, Y("d2", -15)), (R2, Y("p6", 20)), (R("p6"), Y("p6", 20))], 0.70, (0, -16), "middle"),
    ("d1", "p6", "Session Data",
     [(L("d1"), Y("d1")), (L2, Y("d1")), (L2, Y("p6", -20)), (L("p6"), Y("p6", -20))], 0.85, (0, -16), "middle"),
    ("p6", "int", "Classification Report",
     [(L("p6"), Y("p6", 25)), (L1, Y("p6", 25)), (L1, Y("int")), (L("int"), Y("int"))], 0.93, (0, -16), "middle"),
    ("p7", "d4", "Trending Paths",
     [(L("p7"), Y("p7")), (LX, Y("p7")), (LX, B("d4"))], 0.3, (0, -16), "middle"),
    ("p7", "d3", "Code AOIs",
     [(R("p7"), Y("p7", -25)), (895, Y("p7", -25)), (895, Y("d3", 15)), (L("d3"), Y("d3", 15))], 0.5, (10, -40), "start"),
    ("ds", "p7", "Labelled\nScanpaths", [(L("ds"), Y("ds", 15)), (R("p7"), Y("p7", 15))], 0.5, (25, -26), "middle"),
]


def length(pts):
    return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def at(pts, f):
    d = f * length(pts)
    for a, b in zip(pts, pts[1:]):
        seg = abs(b[0] - a[0]) + abs(b[1] - a[1])
        if d <= seg:
            t = d / seg if seg else 0
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        d -= seg
    return pts[-1]


def box(n):
    _, _, cx, cy, w, h = NODES[n]
    return cx - w / 2, cy - h / 2, w, h


def rel(n, p):
    x, y, w, h = box(n)
    return round((p[0] - x) / w, 4), round((p[1] - y) / h, 4)


def drawio():
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for nid, (kind, label, cx, cy, w, h) in NODES.items():
        x, y = cx - w / 2, cy - h / 2
        if kind == "proc":
            num, name = label.split("|")
            val = f"{num}<hr>{name}"
            style = (f"rounded=1;arcSize=8;whiteSpace=wrap;html=1;fillColor={PFILL};"
                     "verticalAlign=top;spacingTop=2;")
        else:
            val = label
            style = "rounded=0;whiteSpace=wrap;html=1;"
        style += f"fontFamily={FONT};fontSize={FS};"
        cells.append(
            f'<mxCell id="{nid}" value="{html.escape(val, quote=True)}" style="{style}" '
            f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" '
            'as="geometry"/></mxCell>')
    for i, (s, t, label, pts, f, (dx, dy), _) in enumerate(EDGES):
        ex, ey = rel(s, pts[0])
        nx, ny = rel(t, pts[-1])
        style = ("endArrow=block;endFill=1;html=1;rounded=0;edgeStyle=none;"
                 f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;"
                 f"entryX={nx};entryY={ny};entryDx=0;entryDy=0;"
                 f"fontFamily={FONT};fontSize={FS};labelBackgroundColor=#ffffff;")
        way = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in pts[1:-1])
        way = f'<Array as="points">{way}</Array>' if way else ""
        val = html.escape(label.replace("\n", "<br>"), quote=True)
        cells.append(
            f'<mxCell id="e{i}" value="{val}" style="{style}" edge="1" parent="1" '
            f'source="{s}" target="{t}"><mxGeometry x="{round(2 * f - 1, 3)}" relative="1" '
            f'as="geometry"><mxPoint x="{dx}" y="{dy}" as="offset"/>{way}</mxGeometry></mxCell>')
    xml = ('<mxfile><diagram name="DFD level 0" id="dfd0">'
           '<mxGraphModel grid="0" page="0"><root>' + "".join(cells) +
           '</root></mxGraphModel></diagram></mxfile>\n')
    with open(os.path.join(OUT, "dfd-level-0.drawio"), "w", encoding="utf-8") as fh:
        fh.write(xml)


def text(x, y, s, anchor="middle", size=FS, bg=False):
    lines = s.split("\n")
    lh = size * 1.2
    y0 = y - (len(lines) - 1) * lh / 2
    out = []
    for k, ln in enumerate(lines):
        yy = y0 + k * lh
        if bg:
            tw = len(ln) * size * 0.52 + 8
            bx = {"middle": x - tw / 2, "start": x - 4, "end": x - tw + 4}[anchor]
            out.append(f'<rect x="{bx}" y="{yy - lh / 2}" width="{tw}" height="{lh}" fill="#fff"/>')
        out.append(f'<text x="{x}" y="{yy}" font-size="{size}" text-anchor="{anchor}" '
                   f'dominant-baseline="central">{html.escape(ln)}</text>')
    return "".join(out)


def wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        if cur and len(cur) + 1 + len(wd) > n:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    return lines + [cur]


def svg():
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" font-family="{FONT}">',
         '<rect width="100%" height="100%" fill="#fff"/>',
         '<defs><marker id="a" markerWidth="12" markerHeight="10" refX="11" refY="5" '
         'orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L12,5 L0,10 z"/></marker></defs>']
    sk = 'stroke="#222" stroke-width="1.6"'
    for e in EDGES:
        pts = e[3]
        p.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" '
                 f'{sk} marker-end="url(#a)"/>')
    for nid, (kind, label, cx, cy, w, h) in NODES.items():
        x, y, _, _ = box(nid)
        if kind == "proc":
            num, name = label.split("|")
            p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{PFILL}" {sk}/>')
            p.append(text(cx, y + 18, num))
            p.append(f'<line x1="{x + 30}" y1="{y + 36}" x2="{x + w - 30}" y2="{y + 36}" '
                     'stroke="#666" stroke-width="1"/>')
            p.append(text(cx, y + 36 + (h - 36) / 2, "\n".join(wrap(name, 24))))
        else:
            p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" {sk}/>')
            p.append(text(cx, cy, label))
    for s, t, label, pts, f, (dx, dy), anchor in EDGES:
        lx, ly = at(pts, f)
        p.append(text(lx + dx, ly + dy, label, anchor, bg=True))
    p.append("</svg>")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dfd-level-0.svg")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(p))
    return path


if __name__ == "__main__":
    drawio()
    print(svg(), W, H)
