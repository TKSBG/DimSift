"""Typeset two DS-001 training cards from a hand-authored plan, using ReportLab.

    python tools/build_cards.py

Edit examples/flange/workshop.json to revise the plan. The layout is designed
for this part, with eight holes, six operations and fourteen inspection rows.
"""

from __future__ import annotations

import json
from io import BytesIO
from math import cos, pi, sin
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas


BASE = Path(__file__).resolve().parents[1] / "examples" / "flange"
W, H = landscape(A4)
INK, TEAL, RED = "#112538", "#087a73", "#cf3a20"
GRAY, RULE, PALE = "#465c6b", "#c6d7da", "#edf6f5"
WHITE, CYAN = "#ffffff", "#7ee8d5"


class Card:
    """Positions in points from the upper-left paper corner."""

    def __init__(self, stream, data):
        self.doc = data
        self.d = data["nominal_mm"]
        self.num = data["holes"]
        if (self.num, len(data["operations"]), len(data["inspection"])) != (8, 6, 14):
            raise ValueError("This card layout expects 8 holes, 6 operations and 14 checks.")
        t = data["tolerances"]
        self.values = dict(self.d, **t, **data["finish"], holes=self.num, pitch=360 / self.num)
        for key in self.d:
            if key not in ("nose_od", "bore"):
                tol = t["explicit_plus_minus_mm"].get(key, t["linear_mm"])
                self.values[key + "_tol"] = f"{tol:.2f}"
        hole_keys = ("drill", "counterbore", "counterbore_depth")
        if len({self.values[key + "_tol"] for key in hole_keys}) != 1:
            raise ValueError("The hole log needs separate tolerances for these inputs.")
        for name, key in (("nose", "nose_od"), ("bore", "bore")):
            low = self.d[key] + t[name + "_lower_mm"]
            high = self.d[key] + t[name + "_upper_mm"]
            self.values[name + "_range"] = f"{low:.3f} - {high:.3f}"
        self.values["pitch"] = f"{self.values['pitch']:g}"
        c = self.c = Canvas(stream, pagesize=(W, H), invariant=1)
        c.setAuthor("DimSift")
        c.setCreator("DimSift workshop cards")
        c.setTitle(f"{data['drawing']}-{data['revision']} | {data['part']} | Training cards")
        c.setSubject("Proposed operations and blank first-piece record for training only")

    def text(self, x, y, value, size=9, color=INK, bold=False, align="left",
             width=None, lines=1, leading=None):
        c = self.c
        font = "Helvetica-Bold" if bold else "Helvetica"
        c.setFont(font, size)
        c.setFillColor(HexColor(color))
        words = str(value).format(**self.values)
        rows = simpleSplit(words, font, size, width) if width else [words]
        if len(rows) > lines:
            raise ValueError(f"Too many lines at {x}, {y}: {words}")
        for i, row in enumerate(rows):
            span = stringWidth(row, font, size)
            start = x - span * {"left": 0, "mid": .5, "right": 1}[align]
            baseline = y + i * (leading or size * 1.3)
            if start < 15 or start + span > W - 15 or not 15 < baseline < H - 15:
                raise ValueError(f"Text outside margins: {row}")
            if width and span > width + .001:
                raise ValueError(f"Long word: {row}")
            c.drawString(start, H - baseline, row)

    def box(self, x, y, w, h, color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x, H - y - h, w, h, stroke=0, fill=1)

    def line(self, x, y, end_x, end_y, color=RULE, weight=.6, dash=()):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(weight)
        self.c.setDash(dash)
        self.c.line(x, H - y, end_x, H - end_y)
        self.c.setDash()

    def field(self, name, label, x, y, w, h=17):
        self.c.acroForm.textfield(
            name=name, tooltip=label, x=x, y=H-y-h, width=w, height=h,
            borderWidth=0, fillColor=HexColor("#f3f8f9"),
            textColor=HexColor(INK), fontName="Helvetica", fontSize=9,
            maxlen=int((w-6)/5), value="",
        )

    def header(self, title, page):
        d = self.doc
        self.box(28, 24, 5, 42, TEAL)
        self.text(44, 32, "DimSift", 11, TEAL, True)
        self.text(97, 32, f"{d['drawing']}-{d['revision']}   /   {d['part'].upper()}",
                  8.8, GRAY, True, width=485)
        self.text(43, 64, title, 25, INK, True)
        self.text(813, 33, "TRAINING ONLY   /   DO NOT MACHINE", 10, RED, True, "right")
        self.text(813, 62, f"CARD  {page:02d}   /   02",
                  11, INK, True, "right")
        self.line(28, 80, 813, 80, INK, 1.2)
        self.line(28, 550, 813, 550)
        self.text(28, 568, f"Source   /   {d['source']}    ·    {d['projection']} projection    ·    Dimensions in mm    ·    Sketches not to scale",
                  8.4, GRAY, width=420)
        self.text(813, 568, "Illustrative process only. No production release.",
                  8.6, RED, True, "right")

    def section(self):
        """Axial section with the same nose-left orientation as the drawing."""
        d = self.d
        self.box(28, 95, 255, 281, INK)
        self.text(42, 113, f"SECTION {self.doc['section']}   /   SETUP REFERENCES", 9.1, CYAN, True)
        cx, cy = 151, 241
        k = 1.09
        a, g = cx - d["length"]*k/2, cx + d["length"]*k/2
        b, f = a + d["nose_length"]*k, g - d["flange_thickness"]*k
        u, v = a + d["socket_depth"]*k, f + d["counterbore_depth"]*k
        od, hub, nose, bore, socket, p, r, q = (
            d[key]*k/2 for key in ("flange_od", "hub_od", "nose_od", "bore",
                                  "socket", "pcd", "drill", "counterbore")
        )
        body = [(a, nose), (b, nose), (b, hub), (f, hub), (f, p-q), (v, p-q),
                (v, p-r), (g, p-r), (g, bore), (u, bore), (u, socket), (a, socket)]
        rim = [(f, od), (g, od), (g, p+r), (v, p+r), (v, p+q), (f, p+q)]
        for sign in (1, -1):
            for outline in (body, rim):
                path = self.c.beginPath()
                for i, (x, radius) in enumerate(outline):
                    draw = path.lineTo if i else path.moveTo
                    draw(x, H-cy+sign*radius)
                path.close()
                self.c.setFillColor(HexColor("#275069"))
                self.c.drawPath(path, stroke=0, fill=1)
                self.c.saveState()
                self.c.clipPath(path, stroke=0)
                for x in range(0, 312, 5):
                    self.line(x-105, cy+105, x+105, cy-105, "#60849a", .52)
                self.c.restoreState()
                self.c.setStrokeColor(HexColor(WHITE))
                self.c.setLineWidth(1)
                self.c.drawPath(path)
            for x, radius in ((f, q), (v, r), (g, r)):
                self.line(x, cy+sign*(p-radius), x, cy+sign*(p+radius), WHITE, .8)
            self.line(g, cy+sign*bore, g, cy+sign*(p-r), CYAN, 2.7)
            self.line(u, cy+sign*bore, g, cy+sign*bore, CYAN, 2.7)
            self.line(f-9, cy+sign*p, g+10, cy+sign*p, CYAN, .65, (4, 2))
        for x, radius in ((a, socket), (u, bore), (g, bore)):
            self.line(x, cy-radius, x, cy+radius, WHITE, .8)
        self.line(63, cy, 254, cy, CYAN, .75, (9, 3, 1.5, 3))
        self.text(46, cy+3.5, "A", 11, CYAN, True)
        self.line(g+2, cy-49, 225, cy-49, CYAN, .85)
        self.text(230, cy-45.5, "R", 11, CYAN, True)
        self.text(152, cy-9, "Ø{bore} {bore_fit}", 10.5, WHITE, True, "mid")
        self.text(49, 171, "Ø{nose_od} {nose_fit}", 10, WHITE, True)
        self.line(73, 175, a+6, cy-nose, WHITE, .65)
        self.text(126, 169, "Ø{hub_od}", 10, WHITE, True)
        self.line(142, 174, 142, cy-hub, WHITE, .65)
        self.text(52, 313, "Ø{socket} x {socket_depth}", 10, WHITE, True)
        self.line(82, 302, a+5, cy+socket, WHITE, .65)
        self.text(216, 141, "Ø{flange_od}", 10, WHITE, True)
        self.line(210, 140, g, cy-od, WHITE, .65)
        self.text(43, 362, "NOSE", 8.2, CYAN, True)
        self.text(268, 362, "REAR", 8.2, CYAN, True, "right")
        self.line(76, 359, 236, 359, "#648290", .7)

    def strip(self, x, top, labels):
        self.box(x, top, 813-x, 23, TEAL)
        for pos, label in labels:
            self.text(pos, top+15, label, 8.2, WHITE, True)

    def route(self):
        self.header("Machining plan", 1)
        self.section()
        self.text(28, 400, "LOCATING THE PART", 9.2, TEAL, True)
        for y, key, title, hint in (
            (422, "A", "Straight bore axis", "Use the Ø{bore} wall clear of entry transitions."),
            (470, "R", "Rear face", "Shop label only. Seat this face on the stop."),
        ):
            self.box(28, y-13, 22, 22, PALE)
            self.text(39, y+2, key, 10.5, TEAL, True, "mid")
            self.text(60, y, title, 10, INK, True)
            self.text(60, y+15, hint, 9.1, GRAY, width=223)
        self.line(28, 502, 283, 502)
        self.text(28, 523, "STOCK", 8.2, GRAY, True)
        self.text(77, 523, self.doc["material"] + "   /   Blank size unspecified", 9.7, INK, True)
        self.strip(299, 95, [(308, "OP"), (336, "SETUP"), (448, "PROPOSED OPERATION"),
                             (658, "CHECK BEFORE MOVING ON")])
        for i, row in enumerate(self.doc["operations"]):
            y = 118 + 64*i
            if i % 2:
                self.box(299, y, 514, 64, "#f3f7f8")
            self.text(308, y+19, row["op"], 10.6, TEAL, True)
            self.text(336, y+19, row["title"], 9.6, INK, True, width=106)
            self.text(336, y+33, row["setup"], 8.5, GRAY, width=106)
            self.text(448, y+16, row["work"], 9.45, width=198, lines=4, leading=12.2)
            self.text(658, y+16, row["check"], 9.35, GRAY, width=148, lines=4, leading=12.2)
            self.line(299, y+64, 813, y+64)
        self.text(308, 523, "HOLD", 8.5, RED, True)
        self.text(343, 523, "Fixture capacity, stock allowance and cutting conditions require separate review.",
                  9.6, GRAY)
        self.c.showPage()

    def end_view(self):
        d = self.d
        cx, cy, k = 155.5, 204, .82
        self.box(28, 95, 255, 220, INK)
        self.text(40, 111, "HOLE MAP", 8.6, CYAN, True)
        self.text(271, 111, "NOSE SIDE", 8.6, CYAN, True, "right")

        def ring(x, y, diameter, stroke, fill=None, weight=.9):
            self.c.setLineWidth(weight)
            self.c.setStrokeColor(HexColor(stroke))
            if fill:
                self.c.setFillColor(HexColor(fill))
            self.c.circle(x, H-y, diameter*k/2, stroke=1, fill=int(bool(fill)))

        ring(cx, cy, d["flange_od"], WHITE, "#20445b", 1.1)
        ring(cx, cy, d["hub_od"], WHITE, "#2f5e73")
        ring(cx, cy, d["nose_od"], WHITE, "#477286")
        ring(cx, cy, d["socket"], CYAN, "#244c60")
        ring(cx, cy, d["bore"], CYAN, INK)
        self.c.setDash([4, 2])
        ring(cx, cy, d["pcd"], CYAN, weight=.65)
        self.c.setDash()
        self.text(cx, cy+3.2, "A", 10, CYAN, True, "mid")
        for i in range(self.num):
            a = i*2*pi/self.num
            dx, dy = sin(a), -cos(a)
            x, y = cx + d["pcd"]*k*dx/2, cy + d["pcd"]*k*dy/2
            ring(x, y, d["counterbore"], CYAN, "#447985")
            ring(x, y, d["drill"], WHITE, INK)
            self.text(cx+87*dx, cy+87*dy+3, f"{i+1:02d}", 8.6, WHITE, True, "mid")
        self.text(cx, 308, "Clockwise IDs for recording only", 8.3, CYAN, False, "mid")

    def holes(self):
        self.box(28, 323, 255, 23, TEAL)
        for pos, label in [(41, "ID"), (73, "Ø{drill} THRU"), (140, "Ø{counterbore} RECESS"),
                           (221, "DEPTH {counterbore_depth}")]:
            self.text(pos, 338, label, 8.2, WHITE, True)
        for i in range(self.num):
            y = 347 + 19*i
            name = f"{i+1:02d}"
            self.text(41, y+12.5, name, 8.8, TEAL, True)
            for key, pos, width in (("through", 68, 63), ("recess", 135, 73), ("depth", 212, 71)):
                self.field(f"hole_{name}_{key}", f"Hole {name} {key} (mm)", pos, y+1, width, 16)
        self.text(28, 515, self.doc["hole_checks"], 8.9, GRAY, width=255, lines=2)

    def record(self):
        self.header("First-piece inspection record", 2)
        self.end_view()
        self.holes()
        self.strip(299, 95, [(307, "FEATURE"), (405, "REQUIREMENT"), (495, "PROPOSED METHOD"),
                             (676, "ACTUAL / LOG ID")])
        for i, (feature, spec, method) in enumerate(self.doc["inspection"]):
            y = 118 + 22*i
            self.text(307, y+14.2, feature, 9, INK, True, width=96)
            self.text(405, y+14.2, spec, 9, TEAL, True, width=88)
            self.text(495, y+14.2, method, 8.85, INK, width=177)
            self.field(f"reading_{i+1}", feature.format(**self.values), 674, y+2.5, 139)
            self.line(299, y+22, 813, y+22)
        t = self.doc["tolerances"]
        self.text(307, 443, f"General tolerances    /    Linear ±{t['linear_mm']:.2f} mm    /    Angles ±{t['angular_deg']}°"
                  "    /    *Derived pitch, 360° divided by {holes} holes", 9, TEAL, True, width=504)
        self.text(307, 458, "Inspect unclamped. Derive A from the straight Ø{bore} bore, away from the entry transitions. R is the rear face.",
                  9.2, GRAY)
        self.text(307, 472, "Attach readings by location, instrument IDs and calibration records. No results are implied.",
                  9.2, GRAY)
        for x, width, name, label in [(299, 102, "sample", "SAMPLE ID"), (405, 118, "inspector", "INSPECTOR"),
                                      (527, 86, "date", "DATE"), (617, 196, "log", "INSTRUMENT / TRACE LOG")]:
            self.text(x+3, 500, label, 8.3, GRAY, True)
            self.field(name, label, x, 507, width, 22)
        self.c.showPage()


def main():
    data = json.loads((BASE / "workshop.json").read_text(encoding="utf-8"))
    stream = BytesIO()
    cards = Card(stream, data)
    cards.route()
    cards.record()
    cards.c.save()
    (BASE / "workshop.pdf").write_bytes(stream.getvalue())


if __name__ == "__main__":
    main()
