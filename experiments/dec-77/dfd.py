"""DEC-77: SDD 3.2.3 level-0 DFD.

One element list -> docs/sdd/dfd-level-0.drawio (edit in draw.io)
                 -> dfd-level-0.svg (rendered to PNG with Chromium/Playwright).
Layout: Sude's vertical draft (27 Nov 2026): processes in one centre column,
entities and stores on both sides, orthogonal flows, font 20 for the report.
Notation: Gane-Sarson style boxes. Stdlib only.
The drawing functions take a diagram (name, nodes, edges, size), so DEC-95 reuses them.

Run: python3 experiments/dec-77/dfd.py  (self-check: --test)
"""

import html
import itertools
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "sdd")
FONT = "Arial"
FS = 20
PFILL = "#E3EAF5"
STROKE = 'stroke="#222" stroke-width="1.6"'

# columns (centre x) and rows (centre y)
LX, PX, RX = 205, 700, 1205
ROW = {k: v for k, v in zip(["int", 1, 2, 3, 4, 5, 6, 7], [50, 220, 390, 560, 730, 900, 1070, 1240], strict=True)}
L1, L2, R1, R2 = 22, 58, 1370, 1408  # outer lanes
PW, PH = 300, 110  # process box
W, H = 1430, 1350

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


def left(n):
    """Left edge x of a node."""
    return NODES[n][2] - NODES[n][4] / 2


def right(n):
    """Right edge x of a node."""
    return NODES[n][2] + NODES[n][4] / 2


def top(n):
    """Top edge y of a node."""
    return NODES[n][3] - NODES[n][5] / 2


def bottom(n):
    """Bottom edge y of a node."""
    return NODES[n][3] + NODES[n][5] / 2


def mid_y(n, d=0):
    """Centre y of a node, shifted by d."""
    return NODES[n][3] + d


# (src, dst, label, [points...], label_frac, (dx, dy), anchor)
# points: full polyline from src boundary to dst boundary.
EDGES = [
    ("p1", "int", "Join Link", [(PX - 60, top("p1")), (PX - 60, bottom("int"))], 0.5, (-10, 0), "end"),
    ("int", "p1", "Session Details,\nE-mail", [(PX + 60, bottom("int")), (PX + 60, top("p1"))], 0.5, (10, 0), "start"),
    (
        "p1",
        "d1",
        "Session Info,\nE-mail",
        [(left("p1"), mid_y("p1")), (right("d1"), mid_y("d1"))],
        0.5,
        (0, -30),
        "middle",
    ),
    ("p1", "p2", "Session Info", [(PX, bottom("p1")), (PX, top("p2"))], 0.5, (10, 0), "start"),
    (
        "p2",
        "can",
        "Calibration\nPoints",
        [(left("p2"), mid_y("p2", -20)), (right("can"), mid_y("can", -20))],
        0.5,
        (0, -30),
        "middle",
    ),
    (
        "can",
        "p2",
        "Consent,\nCalibration Frames",
        [(right("can"), mid_y("can", 20)), (left("p2"), mid_y("p2", 20))],
        0.5,
        (0, 32),
        "middle",
    ),
    (
        "p2",
        "d2",
        "Consent,\nCalibration Error",
        [(right("p2"), mid_y("p2")), (left("d2"), mid_y("d2"))],
        0.5,
        (0, -30),
        "middle",
    ),
    ("p2", "p3", "Gaze Model", [(PX, bottom("p2")), (PX, top("p3"))], 0.5, (10, 0), "start"),
    (
        "mir",
        "p3",
        "Webcam\nRecording",
        [(right("mir"), mid_y("mir")), (left("p3"), mid_y("p3"))],
        0.5,
        (0, -30),
        "middle",
    ),
    ("p3", "d5", "Gaze Points", [(right("p3"), mid_y("p3")), (left("d5"), mid_y("d5"))], 0.5, (0, -16), "middle"),
    ("p3", "p4", "Gaze Points", [(PX, bottom("p3")), (PX, top("p4"))], 0.5, (10, 0), "start"),
    (
        "d3",
        "p4",
        "Code AOIs",
        [(left("d3"), mid_y("d3", -12)), (right("p4"), mid_y("p4", -12))],
        0.5,
        (0, -16),
        "middle",
    ),
    ("p4", "p5", "Scanpath", [(PX, bottom("p4")), (PX, top("p5"))], 0.5, (10, 0), "start"),
    ("d4", "p5", "Trending Paths", [(right("d4"), mid_y("d4")), (left("p5"), mid_y("p5"))], 0.5, (0, -16), "middle"),
    (
        "p5",
        "d2",
        "Scanpath, Result",
        [(right("p5"), mid_y("p5")), (R1, mid_y("p5")), (R1, mid_y("d2", 15)), (right("d2"), mid_y("d2", 15))],
        0.37,
        (0, -16),
        "middle",
    ),
    (
        "d2",
        "p6",
        "Candidate Results",
        [
            (right("d2"), mid_y("d2", -15)),
            (R2, mid_y("d2", -15)),
            (R2, mid_y("p6", 20)),
            (right("p6"), mid_y("p6", 20)),
        ],
        0.70,
        (0, -16),
        "middle",
    ),
    (
        "d1",
        "p6",
        "Session Data, E-mail",
        [(left("d1"), mid_y("d1")), (L2, mid_y("d1")), (L2, mid_y("p6", -20)), (left("p6"), mid_y("p6", -20))],
        0.85,
        (0, -16),
        "middle",
    ),
    (
        "p6",
        "int",
        "Classification Report (PDF, E-mail)",
        [(left("p6"), mid_y("p6", 25)), (L1, mid_y("p6", 25)), (L1, mid_y("int")), (left("int"), mid_y("int"))],
        0.9,
        (0, -16),
        "middle",
    ),
    (
        "p7",
        "d4",
        "Trending Paths",
        [(left("p7"), mid_y("p7")), (LX, mid_y("p7")), (LX, bottom("d4"))],
        0.3,
        (0, -16),
        "middle",
    ),
    (
        "p7",
        "d3",
        "Code AOIs",
        [
            (right("p7"), mid_y("p7", -25)),
            (895, mid_y("p7", -25)),
            (895, mid_y("d3", 15)),
            (left("d3"), mid_y("d3", 15)),
        ],
        0.5,
        (10, -40),
        "start",
    ),
    (
        "ds",
        "p7",
        "Raw Gaze Data,\nExperience Years,\nCode Images",
        [(left("ds"), mid_y("ds", 15)), (right("p7"), mid_y("p7", 15))],
        0.5,
        (0, 44),
        "middle",
    ),
]


# One diagram = output file name, title, boxes, flows and page size.
LEVEL_0 = {"name": "dfd-level-0", "title": "DFD level 0", "nodes": NODES, "edges": EDGES, "size": (W, H)}


def length(pts):
    """Length of an orthogonal polyline."""
    return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in itertools.pairwise(pts))


def at(pts, f):
    """Point at fraction f along a polyline."""
    d = f * length(pts)
    for a, b in itertools.pairwise(pts):
        seg = abs(b[0] - a[0]) + abs(b[1] - a[1])
        if d <= seg:
            t = d / seg if seg else 0
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        d -= seg
    return pts[-1]


def box(nodes, n):
    """Box (x, y, w, h) of node n."""
    _, _, cx, cy, w, h = nodes[n]
    return cx - w / 2, cy - h / 2, w, h


def rel(nodes, n, p):
    """Point p as 0..1 fractions of node n (draw.io exit/entry)."""
    x, y, w, h = box(nodes, n)
    return round((p[0] - x) / w, 4), round((p[1] - y) / h, 4)


def node_cell(nid, node):
    """Return the draw.io cell of one box."""
    kind, label, cx, cy, w, h = node
    x, y = cx - w / 2, cy - h / 2
    val = label
    if kind == "proc":
        num, name = label.split("|")
        val = f"{num}<hr>{name}"
        style = f"rounded=1;arcSize=8;whiteSpace=wrap;html=1;fillColor={PFILL};verticalAlign=top;spacingTop=2;"
    elif kind == "frame":
        style = (
            "rounded=0;dashed=1;html=1;fillColor=none;strokeColor=#666666;verticalAlign=top;align=left;spacingLeft=6;"
        )
    else:
        style = "rounded=0;whiteSpace=wrap;html=1;"
    style += f"fontFamily={FONT};fontSize={FS};"
    return (
        f'<mxCell id="{nid}" value="{html.escape(val, quote=True)}" style="{style}" '
        f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" '
        'as="geometry"/></mxCell>'
    )


def drawio(diagram):
    """Write the editable draw.io file to docs/sdd/."""
    nodes = diagram["nodes"]
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    cells += [node_cell(nid, node) for nid, node in nodes.items()]
    for i, (s, t, label, pts, f, (dx, dy), _) in enumerate(diagram["edges"]):
        ex, ey = rel(nodes, s, pts[0])
        nx, ny = rel(nodes, t, pts[-1])
        style = (
            "endArrow=block;endFill=1;html=1;rounded=0;edgeStyle=none;"
            f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;"
            f"entryX={nx};entryY={ny};entryDx=0;entryDy=0;"
            f"fontFamily={FONT};fontSize={FS};labelBackgroundColor=#ffffff;"
        )
        way = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in pts[1:-1])
        way = f'<Array as="points">{way}</Array>' if way else ""
        val = html.escape(label.replace("\n", "<br>"), quote=True)
        cells.append(
            f'<mxCell id="e{i}" value="{val}" style="{style}" edge="1" parent="1" '
            f'source="{s}" target="{t}"><mxGeometry x="{round(2 * f - 1, 3)}" relative="1" '
            f'as="geometry"><mxPoint x="{dx}" y="{dy}" as="offset"/>{way}</mxGeometry></mxCell>'
        )
    xml = (
        f'<mxfile><diagram name="{diagram["title"]}" id="{diagram["name"]}">'
        '<mxGraphModel grid="0" page="0"><root>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n"
    )
    with open(os.path.join(OUT, diagram["name"] + ".drawio"), "w", encoding="utf-8") as fh:
        fh.write(xml)


def text(x, y, s, anchor="middle", size=FS, bg=False):
    """SVG text, one element per line, with optional white background."""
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
        out.append(
            f'<text x="{x}" y="{yy}" font-size="{size}" text-anchor="{anchor}" '
            f'dominant-baseline="central">{html.escape(ln)}</text>'
        )
    return "".join(out)


def wrap(s, n):
    """Wrap words into lines of at most n characters."""
    words, lines, cur = s.split(), [], ""
    for wd in words:
        if cur and len(cur) + 1 + len(wd) > n:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    return lines + [cur]


def svg_node(nodes, nid):
    """Return the SVG parts of one box."""
    kind, label, cx, cy, _, _ = nodes[nid]
    x, y, w, h = box(nodes, nid)
    if kind == "frame":
        frame = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#666" stroke-dasharray="8 6"/>'
        return [frame, text(x + 10, y + 18, label, "start")]
    if kind != "proc":
        return [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" {STROKE}/>', text(cx, cy, label)]
    num, name = label.split("|")
    return [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{PFILL}" {STROKE}/>',
        text(cx, y + 18, num),
        f'<line x1="{x + 30}" y1="{y + 36}" x2="{x + w - 30}" y2="{y + 36}" stroke="#666" stroke-width="1"/>',
        text(cx, y + 36 + (h - 36) / 2, "\n".join(wrap(name, 24))),
    ]


def svg(diagram, folder):
    """Render the diagram as SVG into folder and return the file path."""
    width, height = diagram["size"]
    p = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="{FONT}">'
        ),
        '<rect width="100%" height="100%" fill="#fff"/>',
        (
            '<defs><marker id="a" markerWidth="12" markerHeight="10" refX="11" refY="5" '
            'orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L12,5 L0,10 z"/></marker></defs>'
        ),
    ]
    for edge in diagram["edges"]:
        points = " ".join(f"{x},{y}" for x, y in edge[3])
        p.append(f'<polyline points="{points}" fill="none" {STROKE} marker-end="url(#a)"/>')
    for nid in diagram["nodes"]:
        p += svg_node(diagram["nodes"], nid)
    for _s, _t, label, pts, f, (dx, dy), anchor in diagram["edges"]:
        lx, ly = at(pts, f)
        p.append(text(lx + dx, ly + dy, label, anchor, bg=True))
    p.append("</svg>")
    path = os.path.join(folder, diagram["name"] + ".svg")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(p))
    return path


def check(diagram):
    """Assert that every flow is orthogonal and starts and ends on the border of its boxes."""
    nodes = diagram["nodes"]
    for s, t, _label, pts, *_ in diagram["edges"]:
        assert s in nodes and t in nodes, (s, t)
        for n, p in ((s, pts[0]), (t, pts[-1])):
            fx, fy = rel(nodes, n, p)
            assert 0 <= fx <= 1 and 0 <= fy <= 1 and (fx in (0, 1) or fy in (0, 1)), (n, p)
        for a, b in itertools.pairwise(pts):
            assert a[0] == b[0] or a[1] == b[1], (s, t, a, b)


if __name__ == "__main__":
    if "--test" in sys.argv:
        check(LEVEL_0)
        print("ok")
    else:
        drawio(LEVEL_0)
        print(svg(LEVEL_0, os.path.dirname(os.path.abspath(__file__))), W, H)
