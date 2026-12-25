"""DEC-95: context-level and level-1 DFDs for the final report (4.2.3).

Draws four diagrams with the functions of experiments/dec-77/dfd.py (level 0):
    dfd-context           DECODE as one process
    dfd-level-1-analysis  inside 3.0, 4.0 and 5.0
    dfd-level-1-report    inside 6.0
    dfd-level-1-offline   inside 7.0
Each one -> docs/sdd/<name>.drawio, and <name>.svg here (rendered to PNG with Chromium).
The self-check compares the outside flows of every diagram with level 0 (balancing).

Run: python3 experiments/dec-95/dfd_levels.py  (self-check: --test)
"""

import itertools
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "dec-77"))
import dfd

LEFT_X, MID_X, RIGHT_X = 205, 700, 1205  # column centres, same as level 0
PROC_W, PROC_H = 300, 110
ABOVE, BESIDE = (0, -16), (10, 0)  # label offsets: over a horizontal flow, right of a vertical one
TWO_LINES = (0, -30)


def process(number, name, x, y):
    """Process box centred at (x, y)."""
    return ("proc", f"{number}|{name}", x, y, PROC_W, PROC_H)


def side_box(kind, label, x, y, width=250):
    """External entity or data store centred at (x, y)."""
    return (kind, label, x, y, width, 60)


def across(nodes, source, target, label, y=None, offset=ABOVE):
    """Horizontal flow between two boxes at height y (default: centre of the source)."""
    y = nodes[source][3] if y is None else y
    if nodes[source][2] < nodes[target][2]:
        start, end = nodes[source][2] + nodes[source][4] / 2, nodes[target][2] - nodes[target][4] / 2
    else:
        start, end = nodes[source][2] - nodes[source][4] / 2, nodes[target][2] + nodes[target][4] / 2
    return (source, target, label, [(start, y), (end, y)], 0.5, offset, "middle")


def vertical(nodes, source, target, label, x=None, offset=BESIDE):
    """Vertical flow between two boxes at x (default: centre of the source)."""
    x = nodes[source][2] if x is None else x
    if nodes[source][3] < nodes[target][3]:
        start, end = nodes[source][3] + nodes[source][5] / 2, nodes[target][3] - nodes[target][5] / 2
    else:
        start, end = nodes[source][3] - nodes[source][5] / 2, nodes[target][3] + nodes[target][5] / 2
    anchor = "start" if offset[0] > 0 else "end"
    return (source, target, label, [(x, start), (x, end)], 0.5, offset, anchor)


def context():
    """DECODE as one process with its four external entities."""
    nodes = {
        "int": side_box("ent", "INTERVIEWER", MID_X, 50),
        "sys": ("proc", "0|DECODE", MID_X, 330, PROC_W, 200),
        "can": side_box("ent", "CANDIDATE", LEFT_X, 330, 230),
        "mir": side_box("ent", "MIROTALK", RIGHT_X, 330, 230),
        "ds": side_box("ent", "EYE-TRACKING DATASET", MID_X, 610, 270),
    }
    report = [(850, 270), (970, 270), (970, 50), (825, 50)]
    edges = [
        vertical(nodes, "sys", "int", "Join Link", MID_X - 60, (-10, 0)),
        vertical(nodes, "int", "sys", "Session Details,\nE-mail", MID_X + 60, (-10, 0)),
        ("sys", "int", "Classification Report\n(PDF, E-mail)", report, 0.5, BESIDE, "start"),
        across(nodes, "sys", "can", "Calibration\nPoints", 310, TWO_LINES),
        across(nodes, "can", "sys", "Consent,\nCalibration Frames", 350, (0, 32)),
        across(nodes, "mir", "sys", "Webcam\nRecording", None, TWO_LINES),
        vertical(nodes, "ds", "sys", "Raw Gaze Data,\nExperience Years,\nCode Images"),
    ]
    edges[1] = (*edges[1][:5], BESIDE, "start")
    return {"name": "dfd-context", "title": "DFD context level", "nodes": nodes, "edges": edges, "size": (1430, 660)}


def analysis():
    """Inside 3.0, 4.0 and 5.0: from the webcam recording to the class."""
    ys = [110, 270, 430, 640, 800, 1010, 1170]
    names = [
        ("3.1", "DETECT FACE"),
        ("3.2", "ESTIMATE GAZE ANGLES"),
        ("3.3", "MAP GAZE TO SCREEN"),
        ("4.1", "DETECT FIXATIONS"),
        ("4.2", "MAP FIXATIONS TO AOIS"),
        ("5.1", "COMPARE WITH TRENDING PATHS"),
        ("5.2", "CHOOSE CLASS"),
    ]
    nodes = {
        "f3": ("frame", "3.0", MID_X, 270, 450, 460),
        "f4": ("frame", "4.0", MID_X, 720, 450, 300),
        "f5": ("frame", "5.0", MID_X, 1090, 450, 300),
        "mir": side_box("ent", "MIROTALK", LEFT_X, 110, 230),
        "p2": ("proc", "2.0|GET CONSENT & CALIBRATE", LEFT_X, 430, PROC_W, PROC_H),
        "d5": side_box("store", "D5 | GAZE DATA", RIGHT_X + 30, 430),
        "d3": side_box("store", "D3 | CODE STIMULI", RIGHT_X + 30, 800),
        "d4": side_box("store", "D4 | TRENDING PATHS", LEFT_X - 20, 1010),
        "d2": side_box("store", "D2 | CANDIDATES", RIGHT_X + 30, 1170),
    }
    for (number, name), y in zip(names, ys, strict=True):
        nodes[number] = process(number, name, MID_X, y)
    chain = ["Face Images", "Gaze Angles", "Gaze Points", "Fixations", "Scanpath", "Scanpath, Similarity"]
    edges = [
        vertical(nodes, source[0], target[0], label)
        for (source, target), label in zip(itertools.pairwise(names), chain, strict=True)
    ]
    edges += [
        across(nodes, "mir", "3.1", "Webcam\nRecording", None, (-36, -30)),
        across(nodes, "p2", "3.3", "Gaze Model", None, (-36, -16)),
        across(nodes, "3.3", "d5", "Gaze Points", None, (35, -16)),
        across(nodes, "d3", "4.2", "Code AOIs", None, (35, -16)),
        across(nodes, "d4", "5.1", "Trending Paths", None, (-36, -16)),
        across(nodes, "5.2", "d2", "Scanpath, Result", None, (35, -16)),
    ]
    return {
        "name": "dfd-level-1-analysis",
        "title": "DFD level 1 analysis",
        "nodes": nodes,
        "edges": edges,
        "size": (1430, 1260),
    }


def report():
    """Inside 6.0: from the stored result to the e-mail."""
    nodes = {
        "d2": side_box("store", "D2 | CANDIDATES", LEFT_X, 75),
        "d1": side_box("store", "D1 | SESSIONS", LEFT_X, 395),
        "6.1": process("6.1", "COMPILE REPORT", MID_X, 75),
        "6.2": process("6.2", "CREATE PDF", MID_X, 235),
        "6.3": process("6.3", "SEND E-MAIL", MID_X, 395),
        "int": side_box("ent", "INTERVIEWER", RIGHT_X + 50, 395),
    }
    session = [(LEFT_X, 365), (LEFT_X, 235), (440, 235), (440, 110), (550, 110)]
    edges = [
        across(nodes, "d2", "6.1", "Candidate Results", 60),
        ("d1", "6.1", "Session Data", session, 0.42, ABOVE, "middle"),
        vertical(nodes, "6.1", "6.2", "Report Content"),
        vertical(nodes, "6.2", "6.3", "PDF Report"),
        across(nodes, "d1", "6.3", "E-mail"),
        across(nodes, "6.3", "int", "Classification Report\n(PDF, E-mail)", None, TWO_LINES),
    ]
    return {
        "name": "dfd-level-1-report",
        "title": "DFD level 1 report",
        "nodes": nodes,
        "edges": edges,
        "size": (1430, 470),
    }


def offline():
    """Inside 7.0: from the public dataset to the two trending paths."""
    nodes = {
        "ds": ("ent", "EYE-TRACKING\nDATASET", 130, 250, 200, 460),
        "7.1": process("7.1", "DIVIDE CODE INTO AOIS", 630, 75),
        "7.2": process("7.2", "DETECT FIXATIONS", 630, 250),
        "7.3": process("7.3", "FORM EXPERIENCE GROUPS", 630, 425),
        "d3": side_box("store", "D3 | CODE STIMULI", 1200, 55),
        "7.4": process("7.4", "MAP FIXATIONS TO AOIS", 1200, 250),
        "7.5": process("7.5", "BUILD TRENDING PATHS", 1200, 425),
        "d4": side_box("store", "D4 | TRENDING PATHS", 1200, 590),
    }
    aois = [(780, 100), (860, 100), (860, 220), (1050, 220)]
    edges = [
        across(nodes, "ds", "7.1", "Code Images", 75),
        across(nodes, "ds", "7.2", "Raw Gaze Data", 250),
        across(nodes, "ds", "7.3", "Experience Years", 425),
        across(nodes, "7.1", "d3", "Code AOIs", 55),
        ("7.1", "7.4", "Code AOIs", aois, 0.78, ABOVE, "middle"),
        across(nodes, "7.2", "7.4", "Fixations", 270, (20, 18)),
        vertical(nodes, "7.4", "7.5", "Scanpaths"),
        across(nodes, "7.3", "7.5", "Group Lists", 425),
        vertical(nodes, "7.5", "d4", "Trending Paths"),
    ]
    return {
        "name": "dfd-level-1-offline",
        "title": "DFD level 1 offline",
        "nodes": nodes,
        "edges": edges,
        "size": (1430, 640),
    }


# Diagram function -> the level-0 processes that it opens.
PARENTS = {
    context: {"p1", "p2", "p3", "p4", "p5", "p6", "p7"},
    analysis: {"p3", "p4", "p5"},
    report: {"p6"},
    offline: {"p7"},
}


def data_items(label):
    """Split a flow label at commas outside brackets: 'Scanpath, Result' -> two items."""
    return re.split(r", (?![^(]*\))", label.replace("\n", " "))


def outside_flows(edges, inside):
    """Data items that cross the border, as (outside box, 'in' or 'out', item)."""
    flows = set()
    for source, target, label, *_ in edges:
        if (source in inside) == (target in inside):
            continue
        outside, direction = (target, "out") if source in inside else (source, "in")
        for item in data_items(label):
            flows.add((outside, direction, item))
    return flows


def self_test():
    """Check the drawing rules and that every diagram has the same outside flows as level 0."""
    assert data_items("Report (PDF, E-mail)") == ["Report (PDF, E-mail)"]
    entities = {n for n, node in dfd.NODES.items() if node[0] == "ent"}
    for build, parents in PARENTS.items():
        diagram = build()
        dfd.check(diagram)
        inside = {n for n in diagram["nodes"] if n[0].isdigit() or n == "sys"}
        expected = outside_flows(dfd.EDGES, parents)
        if build is context:
            # Stores are inside DECODE at this level.
            expected = {flow for flow in expected if flow[0] in entities}
        assert outside_flows(diagram["edges"], inside) == expected, (
            diagram["name"],
            outside_flows(diagram["edges"], inside) ^ expected,
        )
    print("ok")


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    else:
        for build_diagram in PARENTS:
            drawing = build_diagram()
            dfd.drawio(drawing)
            print(dfd.svg(drawing, HERE), *drawing["size"])
