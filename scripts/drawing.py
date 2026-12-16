"""A4 top assembly drawings from the Gerbers, centroid and purchasing table."""

from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from shapely import get_parts
from shapely.geometry import Polygon as Outline

from plots import artwork, drills

INK = "#102E40"
TEAL = "#006F6A"
BOARD = "#104946"
GOLD = "#FFC965"
LIGHT = "#DAEBE9"
MUTED = "#466270"
WHITE = "#FFFFFF"


def pdf(page, path, title):
    canvas = Canvas(str(path), pagesize=landscape(A4), invariant=1)
    canvas.setTitle("RESOWares RV3032 RTC 0.1 - " + title)
    canvas.setAuthor("RESOWares")
    renderPDF.draw(page, canvas, 0, 0)
    canvas.save()


def sheet():
    width, height = landscape(A4)
    page = Drawing(width, height)
    page.add(Rect(0, 0, width, height, fillColor=HexColor(WHITE), strokeColor=None))

    def text(x, y, value, size=10, colour=INK, bold=False, anchor="start", limit=None):
        font = "Helvetica-Bold" if bold else "Helvetica"
        if limit and stringWidth(value, font, size) > limit:
            raise ValueError(f"Assembly drawing overflow at {value}")
        page.add(String(x, y, value, fontName=font, fontSize=size,
                        fillColor=HexColor(colour), textAnchor=anchor))

    def rect(x, y, w, h, colour, r=0):
        page.add(Rect(x, y, w, h, rx=r, ry=r, fillColor=HexColor(colour), strokeColor=None))

    def rule(x, y, end, colour=LIGHT):
        page.add(Line(x, y, end, y, strokeWidth=0.8, strokeColor=HexColor(colour)))

    def dot(x, y, r, colour):
        page.add(Circle(x, y, r, strokeColor=None, fillColor=HexColor(colour)))

    return page, text, rect, rule, dot


def drawing(fab, positions, lines, target, option):
    codes = {ref: row["EIA"] for row in lines for ref in row["Designator"].split(",")}
    fitted = "U1" in codes
    page, text, rect, rule, dot = sheet()
    text(34, 556, "RESOWares RV3032 RTC", 22, INK, True)
    text(34, 536, "0.1    /    TOP ASSEMBLY    /    17.8 x 25 mm", 10, TEAL, True)
    text(807, 555, option.name, 19, TEAL, True, "end")
    mark = "WayWayWay on rear" if option.marked else "No rear order mark"
    text(807, 536, f"{len(codes)} placements  /  Top side only  /  {mark}", 10, MUTED, False, "end")
    rule(34, 520, 807, TEAL)

    # Use the plotted openings, actual drill centres and unmirrored XY positions.
    x0, y0, scale = 40, 493, 16.6

    def xy(x, y):
        return x0 + scale * x, y0 + scale * y

    def polygon(shape, colour):
        coords = [v for x, y in shape.simplify(0.004).exterior.coords for v in xy(x, y)]
        page.add(Polygon(coords, fillColor=HexColor(colour), strokeColor=None))

    board = Outline(artwork(next(fab.glob("*.gm1"))).exterior)
    polygon(board, BOARD)
    for land in get_parts(artwork(next(fab.glob("*.gts"))).intersection(board)):
        polygon(land, "#95D0C2")
    for file in fab.glob("*.drl"):
        for x, y, diameter in drills(file):
            if diameter >= 1.0:
                dot(*xy(x, y), diameter * scale / 2, WHITE)

    for row in positions:
        ref = row["Ref"]
        x, y = xy(float(row["PosX"]), float(row["PosY"]))
        if ref in ("J3", "J4"):
            up = ref == "J3"
            rect(x - 39, y - 19, 78, 38, WHITE, 3)
            text(x, y + 1, ref, 12, INK, True, "middle")
            text(x, y - 11, "D0 edge" if up else "M2 edge", 8, TEAL, True, "middle")
            dot(x + (1 if up else -1) * 1.5 * scale, y + (-1 if up else 1) * 2 * scale, 3, INK)
        elif ref == "U1":
            rect(x - 26, y - 11, 52, 22, GOLD if fitted else LIGHT, 2)
            text(x, y - 3, "U1" if fitted else "U1 DNP", 10, INK, True, "middle")
            if fitted:
                dot(x - 21, y - 6, 2.8, INK)
        else:
            rect(x - 10, y - 11, 20, 22, WHITE, 2)
            text(x, y - 3, ref, 10, INK, True, "middle")
            below = ref in {"R3", "R6", "C1", "C2"}
            text(x, y + (-35 if below else 29), codes[ref], 10, GOLD, True, "middle")
    text(*xy(1.7, -1.2), "D0", 10, WHITE, True, "middle")
    for x, key in ((4.45, "EIA"), (13.35, "RTC")):
        text(*xy(x, -19.21), key, 12, WHITE, True, "middle")
    for y, letters in ((-7.15, "CDVG"), (-17.95, "GVDC")):
        for x, name in zip([7.4, 8.4, 9.4, 10.4], letters):
            text(*xy(x, y - 0.18), name, 9, WHITE, True, "middle")
    text(40, 54, "Top view", 10.5, INK, True)
    text(335, 54, "Reference only - use centroid for placement", 9, MUTED, False, "end")
    text(40, 35, "Dark dots mark pin 1. Gold numbers are EIA value codes.", 9.5, MUTED)

    text(368, 482, "Parts per board", 16, INK, True)
    text(807, 482, "R / C   0603 (1608 metric)", 9.5, MUTED, False, "end")
    columns = [376, 451, 485, 530, 609, 682, 814]
    rect(368, 448, 439, 23, TEAL)
    for x, title in zip(columns, ["Refs", "Qty", "EIA", "Value", "Maker", "Part number"]):
        text(x, 456, title, 9.5, WHITE, True)
    values = {"4k7": "4.7 kOhm", "10k": "10 kOhm", "330R": "330 Ohm", "100nF": "100 nF",
              "SM04B-SRSS-TB": "JST SH 4P", "RV-3032-C7": "RTC"}
    for i, row in enumerate(lines):
        y = 429 - i * 27
        cells = [row["Designator"].replace(",", ", "), row["Quantity_per_board"],
                 row["EIA"] or "-", values[row["Value"]], row["Manufacturer"].removesuffix(" AG"),
                 row["Manufacturer_Part_Number"]]
        for j, value in enumerate(cells):
            text(columns[j], y, value, 9.3, TEAL if j == 2 else INK,
                 j in (0, 2), limit=columns[j + 1] - columns[j] - 4)
        rule(368, y - 8, 807)
    text(368, 288 if not fitted else 264, "Order by part number. Body markings may differ from the EIA code.",
         10, MUTED)

    text(368, 228, "Assembly notes", 15, INK, True)
    notes = [
        ("U1", "Pin 1 at lower left, towards the round VBAT test pad." if fitted else
         "Leave all eight lands unpasted and unpopulated."),
        ("J3 / J4", "Openings face outwards. J3 faces D0 and J4 faces the holes."),
        ("J1 / J2", "Leave the 14 plated holes bare. No headers or wires."),
        ("Links", "Leave JP1 and JP2 open. Keep JP4 and JP5 joined on pads 2-3."),
        ("Stencil", "Use the supplied front paste only. No bottom assembly."),
        ("Placement", "Centroid in mm from upper left. Y decreases downwards."),
        ("First article", "Verify U1, both connector orientations and panel support." if fitted else
         "Verify both connector orientations, bare U1 lands and panel support."),
    ]
    if fitted:
        notes.append(("Power-up", "First connect a suitable cell at W1 or bridge JP2 with W1 empty."))
    for i, (key, value) in enumerate(notes):
        y = 201 - i * 23
        text(368, y, key, 10, TEAL, True)
        text(436, y, value, 10.1, INK, limit=370)
    title = "Top assembly - " + option.name
    pdf(page, target.with_suffix(".pdf"), title)
    svg = renderSVG.drawToString(page)
    svg = svg.replace("<title>...</title>", f"<title>{title}</title>")
    svg = svg.replace("<desc>...</desc>", "<desc>RESOWares RV3032 RTC 0.1 - placement and parts</desc>")
    svg = svg.replace("font-family: Helvetica-Bold;", "font-weight:bold; font-family: Helvetica;")
    svg = svg.replace("font-family: Helvetica;", "font-family: Helvetica,Arial,sans-serif;")
    target.with_suffix(".svg").write_text(svg)


def fabrication(fab):
    """Dimension the fixed 0.1 profile and plot the exported Excellon drills."""
    from collections import Counter

    page, text, rect, rule, dot = sheet()
    text(34, 556, "RESOWares RV3032 RTC", 22, INK, True)
    text(34, 536, "0.1    /    FABRICATION    /    Dimensions in mm", 10, TEAL, True)
    text(807, 555, "Through-hole headers", 19, TEAL, True, "end")
    text(807, 536, "14 full plated holes on two rows at 2.54 mm pitch", 10,
         MUTED, False, "end")
    rule(34, 520, 807, TEAL)

    def line(x, y, x2, y2, colour=TEAL):
        page.add(Line(x, y, x2, y2, strokeColor=HexColor(colour), strokeWidth=.7))

    def dimension(a, b, y, start, label):
        for x in [a, b]:
            line(x, start, x, y + (5 if y > start else -5))
            line(x - 3, y - 3, x + 3, y + 3)
        rule(a, y, b, TEAL)
        text((a + b) / 2, y + 4, label, 10, INK, True, "middle")

    x0, y0, scale = 85, 461, 15
    x1, y1 = x0 + 17.8 * scale, y0 - 25 * scale
    hits = [hit for path in fab.glob("*.drl") for hit in drills(path).elements()]
    counts = Counter(d for x, y, d in hits)
    radii = {0.30: MUTED, 1.0: TEAL, 2.2: INK}
    page.add(Rect(x0, y1, x1 - x0, y0 - y1, rx=2.4 * scale, ry=2.4 * scale,
                  fillColor=HexColor("#F1F7F6"), strokeColor=HexColor(INK), strokeWidth=1))
    for x, y, d in hits:
        dot(x0 + x * scale, y0 + y * scale, d * scale / 2, radii[d])
    dimension(x0, x1, 485, y0 - 22, "17.80")
    dimension(x0 + 1.28 * scale, x1 - 1.28 * scale, 437, y0 - 2.88 * scale, "15.24")
    dimension(x0 + 2.4 * scale, x1 - 2.4 * scale, 62, y1 + 2.4 * scale, "13.00")
    for y in (y0, y1):
        line(42, y, x0 + 22, y)
        line(44, y - 3, 50, y + 3)
    line(47, y0, 47, y1)
    rect(26, 265, 43, 18, WHITE)
    text(47, 270, "25.00", 10, INK, True, "middle")
    dimension_x = 377
    for y in (y0 - 2.88 * scale, y0 - 5.42 * scale):
        line(x1 + 7, y, dimension_x + 4, y)
        line(dimension_x - 3, y - 3, dimension_x + 3, y + 3)
    line(dimension_x, y0 - 2.88 * scale, dimension_x, y0 - 5.42 * scale)
    rect(364, 392, 26, 13, WHITE)
    text(dimension_x, y0 - 4.36 * scale, "2.54", 9, INK, True, "middle")
    text(34, 30, "Top view   /   D0 at upper left   /   Drill centres from Excellon",
         9.5, MUTED)

    x = 411
    text(x, 484, "Drill schedule", 16, INK, True)
    rect(x, 449, 396, 23, TEAL)
    columns = (436, 504, 559, 627)
    for px, title in zip(columns, ["Diameter", "Qty", "Type", "Feature"]):
        text(px, 457, title, 9.5, WHITE, True)
    for i, (d, kind, detail) in enumerate([
        (0.3, "PTH", "Via - tent both sides"),
        (1, "PTH", "Header - full plated hole"), (2.2, "NPTH", "M2 mounting hole"),
    ]):
        y = 430 - i * 24
        dot(421, y + 3, 4, radii[d])
        for px, value in zip(columns, (f"{d:.2f}", str(counts[d]), kind, detail)):
            text(px, y, value, 10)
        rule(x, y - 8, 807)

    text(x, 337, "Header detail", 14, INK, True)
    rect(x, 226, 396, 95, "#F1F7F6")
    line(440, 232, 440, 314, INK)
    # Show a 1.5 x 1.8 mm oval pad at the same offset as the drill.
    centre = 440 + 1.28 * 40
    rect(centre - 30, 237, 60, 72, TEAL, 30)
    dot(centre, 273, 20, WHITE)
    text(550, 299, "1.00 mm plated through-hole", 11, INK, True)
    text(550, 278, "Centres sit 1.28 mm in from each side.", 10)
    text(550, 260, "Pad size 1.50 x 1.80 mm. Minimum ring 0.25 mm.", 10)
    text(550, 242, "Leave both side edges unplated.", 10)
    text(x, 197, "Fabrication notes", 14, INK, True)
    notes = [
        "Two layers, 1.0 mm FR-4, 1 oz copper, lead-free HASL, 5/5 mil capability.",
        "Green solder mask and white silkscreen on both sides.",
        "Route to the profile centreline. All corners R2.40. Supply unscored.",
        "First header row 2.88 from top. M2 centres 2.40 from each adjacent edge.",
        "Preserve the 0.20 copper links on JP4 and JP5, pads 2-3.",
        "Confirm panel rails, tabs and fiducials before production.",
        "Check the two intended links during electrical test. Leave JP1 and JP2 open.",
    ]
    for i, note in enumerate(notes):
        text(x, 173 - i * 22, note, 10.1, INK, limit=396)
    pdf(page, fab / "Fabrication.pdf", "Fabrication")
