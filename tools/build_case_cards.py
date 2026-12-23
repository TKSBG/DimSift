"""Build the bilingual-heading process cards and blank measurement records for DS-002 to DS-004.

    python tools/build_case_cards.py

The case-specific workshop.json files contain the training data and hand-authored
routes. These diagrams illustrate the workholding references. Consult after.pdf
for the controlling drawing. PDF viewers supply the built-in Chinese CID font.
"""

from __future__ import annotations

from contextlib import closing
from io import BytesIO
import json
from pathlib import Path

import pypdfium2 as pdf
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas

from build_cards import Card, CYAN, GRAY, H, INK, PALE, RED, TEAL, W, WHITE


ROOT = Path(__file__).resolve().parents[1] / "examples"
SONG = "STSong-Light"
pdfmetrics.registerFont(UnicodeCIDFont(SONG))
FILL, SHADE, GRID = "#295069", "#437184", "#648fa4"
AXIS = (7, 2.5, 1.4, 2.5)


class CaseCards(Card):
    """Use the DS-001 grid and colours, replacing the sketches and route for each case."""

    def __init__(self, stream, name, data):
        self.name, self.doc, self.d = name, data, data["nominal_mm"]
        for table, length in (("operations", 6), ("inspection", 14), ("map_checks", 6)):
            if len(data[table]) != length:
                raise ValueError(f"{name}: {table} needs {length} rows")
        if data["measurements"] is not None:
            raise ValueError("The published forms must remain blank.")
        self.c = Canvas(stream, pagesize=(W, H), invariant=1)
        self.c.setAuthor("DimSift")
        self.c.setCreator("DimSift workshop cards")
        self.c.setTitle(f"{data['drawing']}-{data['revision']} | {data['part']} | Training cards")
        self.c.setSubject("Proposed process and blank first-piece inspection record. Training only.")

    def txt(self, x, y, value, size=10, color=INK, bold=False, align="left",
            width=None, lines=1, leading=None):
        """Wrap short Chinese labels by glyph width, keeping closing marks with their words."""
        font = SONG if any("\u3000" <= char <= "\uffff" for char in value) else (
            "Helvetica-Bold" if bold else "Helvetica")
        width = width or 790
        rows = [""]
        for char in value:
            trial = rows[-1] + char
            if pdfmetrics.stringWidth(trial, font, size) > width:
                if char in "，。、）":
                    rows[-1], char = rows[-1][:-1], rows[-1][-1] + char
                rows.append(char.lstrip())
            else:
                rows[-1] = trial
        if len(rows) > lines:
            raise ValueError(f"{self.name} text overflow at ({x}, {y}): {value}")
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font, size)
        for i, row in enumerate(rows):
            left = x - {"mid": .5, "left": 0, "right": 1}[align] * pdfmetrics.stringWidth(row, font, size)
            self.c.drawString(left, H-y-i*(leading or size*1.32), row)

    def field(self, name, label, x, y, w, h=17):
        # Keep the writing area visible even in viewers that hide annotations.
        self.box(x, y, w, h, "#f0f6f7")
        super().field(name, label, x, y, w, h)

    def heading(self, page):
        data = self.doc
        self.box(28, 24, 5, 42, TEAL)
        self.txt(44, 32, "DimSift", 11, TEAL, True)
        self.txt(99, 32, f"{data['drawing']}-{data['revision']}", 10, GRAY, True)
        self.txt(158, 32, "/    " + data["part"], 10.5, GRAY)
        self.txt(43, 64, ("加工工艺卡", "首件检验卡")[page-1], 24)
        self.txt(178, 63, ("MACHINING PLAN", "FIRST-PIECE INSPECTION")[page-1], 10, TEAL, True)
        self.txt(813, 33, "教学示例，禁止加工", 11.5, RED, align="right")
        self.txt(813, 62, f"CARD   {page:02d}   /   02", 11, INK, True, "right")
        self.line(28, 80, 813, 80, INK, 1.2)
        self.line(28, 550, 813, 550)
        self.txt(28, 568, f"{data['source']}   /   第一角画法     尺寸 mm     粗糙度 Ra 单位 μm     工艺示意图不按比例", 9.4, GRAY)
        self.txt(813, 568, "TRAINING ONLY   /   DO NOT MACHINE", 8.6, RED, True, "right")

    def contour(self, pts):
        path = self.c.beginPath()
        for i, (x, y) in enumerate(pts):
            (path.lineTo if i else path.moveTo)(x, H-y)
        path.close()
        self.c.setFillColor(HexColor(FILL))
        self.c.drawPath(path, stroke=0, fill=1)
        self.c.saveState()
        self.c.clipPath(path, stroke=0)
        for x in range(-200, 320, 6):
            self.line(x, 370, x+245, 125, GRID, .5)
        self.c.restoreState()
        self.c.setStrokeColor(HexColor(WHITE))
        self.c.setLineWidth(1)
        self.c.drawPath(path)

    def ring(self, x, y, radius, fill=INK, stroke=WHITE):
        self.c.setLineWidth(.95)
        self.c.setStrokeColor(HexColor(stroke))
        self.c.setFillColor(HexColor(fill))
        self.c.circle(x, H-y, radius, stroke=1, fill=1)

    def profile(self, x, y, w, h, r=0, fill=FILL, stroke=WHITE):
        self.c.setLineWidth(1)
        self.c.setFillColor(HexColor(fill))
        self.c.setStrokeColor(HexColor(stroke))
        self.c.roundRect(x, H-y-h, w, h, r, stroke=1, fill=1)

    def spindle(self, route):
        d = self.d
        length, cy = d["length"], 223 if route else 220
        k = 210 / length
        left, shoulder = d["left_to_flange"], length-d["right_seat"]
        xs = [50.5 + x*k for x in (0, d["left_seat"], left, left+d["flange_width"],
                                    shoulder-d["groove_width"], shoulder, length)]
        radii = [diameter*k/2 for diameter in d["steps"]]
        bore = d["bore"]*k/2
        edges = list(zip(xs, xs[1:], radii))
        if route:
            for sign in (-1, 1):
                points = [(x, cy+sign*r) for a, b, r in edges for x in (a, b)]
                self.contour(points + [(xs[-1], cy+sign*bore), (xs[0], cy+sign*bore)])
                self.line(xs[0], cy+sign*bore, xs[-1], cy+sign*bore, CYAN, 1.8)
                self.line(xs[-1], cy+sign*bore, xs[-1], cy+sign*radii[-1], CYAN, 1.8)
            for x in (xs[0], xs[-1]):
                self.line(x, cy-bore, x, cy+bore, WHITE, .9)
            self.txt(43, cy+3, "A", 9, CYAN, True, "mid")
            self.txt(270, cy+3, "R", 9, CYAN, True, "mid")
            for pos, text in ((0, "Ø48"), (2, "Ø86"), (5, "Ø50")):
                a, b, radius = edges[pos]
                x = (a+b)/2
                self.txt(x, 155, text, 10, WHITE, True, "mid")
                self.line(x, 160, x, cy-radius-2, WHITE, .65)
            self.line(xs[4]+3.5, cy+radii[4], xs[4]+3.5, 294, WHITE, .7)
            self.txt(xs[4]+3.5, 308, "环槽", 10.2, WHITE, align="mid")
            self.txt(155.5, 348, "沿  Ø24  直孔轴线定位", 11, CYAN, align="mid")
        else:
            for i, (a, b, radius) in enumerate(edges):
                self.profile(a, cy-radius, b-a, 2*radius, fill=SHADE if i % 2 == 0 else FILL)
                x, ty = (a+b)/2, 142 if i % 2 == 0 else 293
                self.txt(x, ty, str(i+1).zfill(2), 10, CYAN, True, "mid")
                self.line(x, ty+4 if i % 2 == 0 else ty-12,
                          x, cy+(-radius-2 if i % 2 == 0 else radius+2), WHITE, .65)
            for sign in (-1, 1):
                self.line(xs[0], cy+sign*bore, xs[-1], cy+sign*bore, WHITE, .7, (4, 2))
        self.line(49 if route else 41, cy, 262 if route else 270, cy, CYAN, .8, AXIS)


    def plate(self, route):
        d = self.d
        k, left, top = 1.1, 56.5, 141 if route else 153
        w, h = d["width"]*k, d["height"]*k
        bottom = top+h
        self.profile(left, top, w, h)
        cx, cy = left+d["center_x"]*k, bottom-d["center_y"]*k
        self.ring(cx, cy, d["bore"]*k/2, INK, CYAN)
        dx, dy = d["hole_x"]*k, d["hole_y"]*k
        hx, hy = d["hole_pitch_x"]*k, d["hole_pitch_y"]*k
        for i, (x, y) in enumerate([(0, 0), (hx, 0), (hx, hy), (0, hy)]):
            u, v = left+dx+x, bottom-dy-y
            r = d["hole_dia"]*k/2
            self.ring(u, v, r)
            self.line(u-r-3, v, u+r+3, v, CYAN, .55, (5, 2))
            self.line(u, v-r-3, u, v+r+3, CYAN, .55, (5, 2))
            if not route:
                self.txt(u+(-20 if x else 20), v+3.4, str(i+1).zfill(2), 9, WHITE, True, "mid")
        for i, x in enumerate((d["slot_x"], d["slot_x"]+d["slot_pitch_x"])):
            sx = left+x*k
            r = d["slot_width"]*k/2
            a, b = bottom-(d["slot_y"]+d["slot_pitch_y"])*k, bottom-d["slot_y"]*k
            self.profile(sx-r, a-r, 2*r, b-a+2*r, r, INK, CYAN)
            self.line(sx, a-r-5, sx, b+r+5, CYAN, .55, AXIS)
            for v in (a, b):
                self.line(sx-r-3, v, sx+r+3, v, CYAN, .55)
            if not route:
                self.txt(sx+(-20 if i else 20), cy-6, str(i+5).zfill(2), 9, WHITE, True, "mid")
        self.line(cx, top-5, cx, bottom+5, CYAN, .7, AXIS)
        self.line(left-5, cy, left+w+5, cy, CYAN, .7, AXIS)
        if route:
            self.txt(left-9, bottom+9, "O", 9, CYAN, True, "mid")
            self.line(left, bottom, left, top-8, CYAN, 1.35)
            self.line(left, bottom, left+w+8, bottom, CYAN, 1.35)
            self.txt(left, top-12, "Y", 9, CYAN, True, "mid")
            self.txt(left+w+16, bottom+3, "X", 9, CYAN, True, "mid")
            # A horizontal mid-cut intersects both slots and the bore.
            y, thick = 312, d["thickness"]*k
            spans = [(0, d["slot_x"]-d["slot_width"]/2),
                     (d["slot_x"]+d["slot_width"]/2, d["center_x"]-d["bore"]/2)]
            for a, b in spans + [(d["width"]-v, d["width"]-u) for u, v in spans]:
                x1, x2 = left+a*k, left+b*k
                self.contour([(x1, y), (x2, y), (x2, y+thick), (x1, y+thick)])
                self.line(x1, y+thick, x2, y+thick, CYAN, 1.7)
            for x, diameter in ((d["slot_x"], d["slot_width"]),
                                (d["center_x"], d["bore"]),
                                (d["slot_x"]+d["slot_pitch_x"], d["slot_width"])):
                u, r = left+x*k, diameter*k/2
                for baseline in (y, y+thick):
                    self.line(u-r, baseline, u+r, baseline, WHITE, .8)
                self.line(u, y-6, u, y+thick+6, CYAN, .65, AXIS)
            self.txt(155.5, 360, "下方高亮面为基准  A", 10, CYAN, align="mid")

    def link(self, route):
        d = self.d
        k, cy = 1.055, 189 if route else 215
        pitch, r = d["pitch"]*k, d["radius"]*k
        a, b = 155.5-pitch/2, 155.5+pitch/2
        self.profile(a-r, cy-r, pitch+2*r, 2*r, r)
        holes = [(a, d["left_bore"]*k/2, d["left_cb"]*k/2),
                 (b, d["right_bore"]*k/2, d["right_cb"]*k/2)]
        self.line(a-r-5, cy, b+r+5, cy, CYAN, .7, AXIS)
        for i, (x, bore, cb) in enumerate(holes):
            self.ring(x, cy, cb, SHADE, WHITE)
            self.ring(x, cy, bore, INK, CYAN)
            self.line(x, cy-r-5, x, cy+r+5, CYAN, .7, AXIS)
            self.line(x-cb-4, cy, x+cb+4, cy, CYAN, .7, AXIS)
            self.txt(x, cy-r-11, "R" if i else "L", 10.5, CYAN, True, "mid")
            if not route:
                self.txt(x, cy+r+22, "Ø" + str(d["right_bore" if i else "left_bore"]),
                         10, WHITE, True, "mid")
        if route:
            y = 283
            z, f = y+d["depth"]*k, y+d["thickness"]*k
            wall = [(a-r, y), (a-r, f)]
            for x, bore, cb in holes:
                side = [(x-cb, y), (x-cb, z), (x-bore, z), (x-bore, f)]
                self.contour(wall + side[::-1])
                self.line(wall[-1][0], f, side[-1][0], f, CYAN, 2)
                self.line(x-cb, z, x+cb, z, WHITE, .85)
                self.line(x-bore, f, x+bore, f, WHITE, .85)
                self.line(x-cb, y, x+cb, y, WHITE, .85)
                self.line(x, y-9, x, f+9, CYAN, .65, AXIS)
                wall = [(2*x-u, v) for u, v in side]
            self.contour(wall + [(b+r, f), (b+r, y)])
            self.line(wall[-1][0], f, b+r, f, CYAN, 2)
            self.txt(155.5, 261, "从上面锪平底孔", 10, WHITE, align="mid")
            self.txt(155.5, 348, "下方高亮面为基准  A", 10, CYAN, align="mid")

    def illustration(self, route):
        self.box(28, 95, 255, 281 if route else 220, INK)
        self.txt(42, 115, "工序定位示意" if route else self.doc["map_title"], 11, CYAN)
        self.txt(269, 114, self.doc["drawing"], 8.6, CYAN, True, "right")
        {"spindle": self.spindle, "plate": self.plate, "link": self.link}[self.name](route)
        if not route:
            self.txt(155.5, 305, self.doc["map_caption"], 8.9, CYAN, align="mid", width=238)

    def headrow(self, start, labels):
        self.box(start, 95, 813-start, 23, TEAL)
        for x, label in labels:
            self.txt(x, 111, label, 10, WHITE)

    def plan(self):
        self.heading(1)
        self.illustration(True)
        self.txt(28, 399, "定位与识别", 10.5, TEAL)
        for i, (key, title, hint) in enumerate(self.doc["references"]):
            y = 422+46*i
            self.box(28, y-13, 22, 22, PALE)
            self.txt(39, y+2.3, key, 10.5, TEAL, True, "mid")
            self.txt(60, y, title, 10.8)
            self.txt(60, y+15, hint, 9.5, GRAY, width=223)
        self.line(28, 502, 283, 502)
        self.txt(28, 523, "材料", 9, GRAY)
        self.txt(65, 523, self.doc["material"] + "　/　毛坯规格与工序余量待定", 10)
        self.headrow(299, [(308, "工序"), (343, "装夹与任务"), (437, "拟定加工内容"), (657, "转序前复核")])
        for i, (op, title, setup, work, check) in enumerate(self.doc["operations"]):
            y = 118+i*64
            if i % 2:
                self.box(299, y, 514, 64, "#f3f7f8")
            self.txt(309, y+20, op, 10.6, TEAL, True)
            self.txt(343, y+20, title, 10.6, width=90)
            self.txt(343, y+36, setup, 9.2, GRAY, width=90)
            self.txt(437, y+18, work, 10, width=205, lines=4, leading=13)
            self.txt(657, y+18, check, 9.8, GRAY, width=148, lines=4, leading=13)
            self.line(299, y+64, 813, y+64)
        self.txt(308, 523, "评审项", 9.4, RED)
        self.txt(353, 523, "结合毛坯、装夹刚度和设备能力另行核对余量、刀具及切削参数。", 10, GRAY)
        self.c.showPage()

    def record(self):
        self.heading(2)
        self.illustration(False)
        self.box(28, 323, 255, 23, TEAL)
        for x, label in [(35, "编号"), (67, "部位"), (113, self.doc["map_column"]), (190, "实测或记录号")]:
            self.txt(x, 338, label, 9.8, WHITE)
        for i, (key, title, spec) in enumerate(self.doc["map_checks"]):
            y = 346+24*i
            self.txt(38, y+15, key, 9.3, TEAL, True)
            self.txt(67, y+15, title, 9.4, width=44)
            self.txt(113, y+15, spec, 9.2, width=70)
            self.field("feature_"+key, f"Feature {key} (mm)", 185, y+3, 98, 18)
            self.line(28, y+24, 283, y+24)
        self.txt(28, 506, self.doc["map_method"], 9.25, GRAY, width=254, lines=3)
        self.headrow(299, [(307, "检查项目"), (404, "要求"), (501, "建议检验方法"), (692, "实测或记录号")])
        for i, (item, spec, method) in enumerate(self.doc["inspection"]):
            y = 118+22*i
            self.txt(307, y+14.5, item, 9.7, width=95)
            self.txt(404, y+14.5, spec, 9.5, TEAL, width=93)
            self.txt(501, y+14.5, method, 9.25, width=182)
            self.field(f"reading_{i+1:02d}", f"Reading {i+1}", 689, y+2.5, 124)
            self.line(299, y+22, 813, y+22)
        t = self.doc["general"]
        self.txt(307, 444, f"未注线性尺寸 ±{t['linear_mm']:.2f} mm　　未注角度 ±{t['angular_deg']}°　　其余表面 Ra {t['other_ra_um']} μm",
                 9.5, TEAL)
        self.txt(307, 460, self.doc["inspection_note"], 9.35, GRAY, width=504, lines=2)
        for x, width, key, label in ((299, 102, "sample", "首件编号"), (405, 118, "inspector", "检验员代号"),
                                      (527, 86, "date", "日期"), (617, 196, "log", "仪器和校准记录号")):
            self.txt(x+3, 500, label, 9.6, GRAY)
            self.field(key, key.title(), x, 507, width, 22)
        self.c.showPage()


def generate(case):
    folder = ROOT / case
    data = json.loads((folder / "workshop.json").read_text("utf-8"))
    output = BytesIO()
    cards = CaseCards(output, case, data)
    cards.plan()
    cards.record()
    cards.c.save()
    content = output.getvalue()
    with closing(pdf.PdfDocument(content)) as doc:
        if len(doc) != 2:
            raise ValueError("Expected two training cards.")
        for index in (0, 1):
            with closing(doc[index]) as page, closing(page.render(scale=1.9)) as bitmap:
                bitmap.to_pil().save(folder / f"card{index + 1}.png", optimize=True)
    (folder / "workshop.pdf").write_bytes(content)
    print(data["drawing"], len(content), "bytes")


if __name__ == "__main__":
    for case in ("spindle", "plate", "link"):
        generate(case)
