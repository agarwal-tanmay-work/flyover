"""Draw real PowerPoint slides: theme, layouts, text, shapes and charts that can all be edited afterwards."""

from __future__ import annotations

import copy
import re

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.dml import MSO_LINE_DASH_STYLE, MSO_THEME_COLOR
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HEAD, BODY = "Bahnschrift SemiBold Condensed", "Bahnschrift"  # the letters of road signs (DIN 1451), part of Windows
THEME = {"dk1": "14171C", "lt1": "FFFFFF", "dk2": "4B525C", "lt2": "EDEFF2", "accent1": "1F6FEB", "accent2": "F2641A", "accent3": "FFC20E",
         "accent4": "2FA84F", "accent5": "E03A2F", "accent6": "98A1AD", "hlink": "1F6FEB", "folHlink": "4B525C"}
COLOUR = {"ink": MSO_THEME_COLOR.TEXT_1, "paper": MSO_THEME_COLOR.BACKGROUND_1, "grey": MSO_THEME_COLOR.TEXT_2, "mist": MSO_THEME_COLOR.BACKGROUND_2,
          "blue": MSO_THEME_COLOR.ACCENT_1, "orange": MSO_THEME_COLOR.ACCENT_2, "yellow": MSO_THEME_COLOR.ACCENT_3, "green": MSO_THEME_COLOR.ACCENT_4,
          "red": MSO_THEME_COLOR.ACCENT_5, "mid": MSO_THEME_COLOR.ACCENT_6}
NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
W, H, LEFT, WIDE = 13.333, 7.5, 0.7, 11.93  # inches


def emu(inches: float) -> int:
    return int(round(inches * 914400))


def paint(target, colour: str) -> None:
    """Set a colour by its name in the theme, or by its hex value."""
    if colour in COLOUR:
        target.theme_color = COLOUR[colour]
    else:
        target.rgb = RGBColor.from_string(colour)


# ---------------------------------------------------------------- theme and layouts


def _solid(name: str) -> str:
    return f'<a:solidFill><a:schemeClr val="{name}"/></a:solidFill>'


def _box(x, y, w, h) -> str:
    return f'<a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'


def _place(number: int, name: str, kind: str, box, size: int, colour: str, font: str, text: str, anchor: str = "t") -> str:
    return (f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{number}" name="{name}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph {kind}/></p:nvPr></p:nvSpPr>'
            f'<p:spPr>{_box(*box)}</p:spPr><p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"><a:normAutofit/></a:bodyPr><a:lstStyle><a:lvl1pPr marL="0" indent="0" algn="l">'
            f'<a:lnSpc><a:spcPct val="92000"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:buNone/><a:defRPr sz="{size * 100}" b="0">{_solid(colour)}<a:latin typeface="{font}"/></a:defRPr></a:lvl1pPr></a:lstStyle>'
            f'<a:p><a:r><a:rPr lang="en-IN"/><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>')


def _word(number: int, x, y, w, h, text: str, size: float, colour: str, font: str, align: str = "l", field: str = "") -> str:
    run = f'<a:rPr lang="en-IN" sz="{int(size * 100)}">{_solid(colour)}<a:latin typeface="{font}"/></a:rPr><a:t>{text}</a:t>'
    inner = f'<a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="{field}">{run}</a:fld>' if field else f"<a:r>{run}</a:r>"
    return (f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{number}" name="{text}"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr>{_box(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/><a:p><a:pPr algn="{align}"/>{inner}</a:p></p:txBody></p:sp>')


def _shape(number: int, name: str, kind: str, x, y, w, h, fill: str, line: str = "", width: float = 1.0) -> str:
    edge = f'<a:ln w="{int(width * 12700)}">{_solid(line)}</a:ln>' if line else "<a:ln><a:noFill/></a:ln>"
    return (f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{number}" name="{name}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr>{_box(x, y, w, h)}<a:prstGeom prst="{kind}"><a:avLst/></a:prstGeom>'
            f'{_solid(fill) if fill else "<a:noFill/>"}{edge}</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-IN"/></a:p></p:txBody></p:sp>')


def mark(x: float, y: float, size: float, first: int = 40) -> list[str]:
    """FLYOVER, with the three photos of one truck as its O."""
    h = size / 72
    return [_word(first, x, y, h * 1.5, h, "FLY", size, "tx1", HEAD),
            *[_shape(first + 1 + i, "photo", "ellipse", x + h * 1.27 + i * h * 0.17, y + h * 0.15, h * 0.7, h * 0.7, "", c, size / 9) for i, c in enumerate(("accent5", "accent4", "accent1"))],
            _word(first + 4, x + h * 2.36, y, h * 1.6, h, "VER", size, "tx1", HEAD)]


def stone(x: float, y: float) -> list[str]:
    """The number of the slide on a kilometre stone, as they stand beside National Highways."""
    return [_shape(60, "stone", "rect", x, y + 0.2, 0.4, 0.34, "lt1", "tx1", 0.75), _shape(61, "stone top", "round2SameRect", x, y, 0.4, 0.21, "accent3", "tx1", 0.75),
            _word(62, x, y + 0.035, 0.4, 0.17, "km", 8, "dk1", BODY, "ctr"), _word(63, x, y + 0.215, 0.4, 0.31, "1", 14, "dk1", HEAD, "ctr", "slidenum")]


def new_deck() -> Presentation:
    deck = Presentation()
    deck.slide_width, deck.slide_height = emu(W), emu(H)
    master = deck.slide_master
    theme = master.part.part_related_by(RT.THEME)
    xml = theme.blob.decode("utf-8")
    for name, value in THEME.items():
        xml = re.sub(rf"<a:{name}>.*?</a:{name}>", f'<a:{name}><a:srgbClr val="{value}"/></a:{name}>', xml, flags=re.S)
    xml = re.sub(r'(<a:majorFont>\s*<a:latin typeface=")[^"]*', rf"\g<1>{HEAD}", xml)
    xml = re.sub(r'(<a:minorFont>\s*<a:latin typeface=")[^"]*', rf"\g<1>{BODY}", xml)
    theme._blob = re.sub(r'(<a:theme [^>]*name=")[^"]*', r"\g<1>FLYOVER", xml).encode("utf-8")
    wanted = {"Title Only": "Light", "Section Header": "Dark", "Blank": "Photo"}
    for layout in list(deck.slide_layouts):
        if layout.name not in wanted:
            deck.slide_layouts.remove(layout)
            continue
        kind = wanted[layout.name]
        layout.element.cSld.set("name", f"FLYOVER {kind.lower()}")
        tree = layout.element.cSld.spTree
        for old in list(tree)[2:]:
            tree.remove(old)
        parts = [] if kind == "Photo" else [
            _place(2, "Topic", 'type="body" sz="quarter" idx="13"', (LEFT, 0.5, 9, 0.3), 15, "tx2", "+mn-lt", "Topic"),
            _place(3, "Title", 'type="title"', (LEFT, 0.82, WIDE, 0.75), 40, "tx1", "+mj-lt", "One sentence that says it all"),
            *mark(LEFT, 6.93, 13), *stone(12.23, 6.76)]
        for part in parts:
            tree.append(etree.fromstring(part))
        if kind != "Light":
            _dark(layout.element)
    return deck


def _dark(element) -> None:
    """White on asphalt: swap the light and the dark colours of the theme."""
    c = element.cSld
    for old in c.findall(qn("p:bg")):
        c.remove(old)
    c.insert(0, etree.fromstring(f'<p:bg {NS}><p:bgPr>{_solid("dk1")}<a:effectLst/></p:bgPr></p:bg>'))
    over = element.find(qn("p:clrMapOvr"))
    new = etree.fromstring(f'<p:clrMapOvr {NS}><a:overrideClrMapping bg1="dk1" tx1="lt1" bg2="dk2" tx2="lt2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/></p:clrMapOvr>')
    if over is None:
        c.addnext(new)
    else:
        element.replace(over, new)


class Slide:
    """One slide and the pens to draw on it. All places are in inches."""

    def __init__(self, deck: Presentation, kind: str, topic: str = "", title: str = "", notes: str = ""):
        layout = next(l for l in deck.slide_layouts if l.name == f"FLYOVER {kind}")
        self.slide = deck.slides.add_slide(layout)
        self.shapes, self.dark = self.slide.shapes, kind != "light"
        if kind != "light":
            _dark(self.slide.element)
        for place in self.slide.placeholders:
            if place.placeholder_format.idx == 13:
                place.text_frame.text = topic
            elif place.placeholder_format.idx == 0:
                place.text_frame.text = title
        self.slide.notes_slide.notes_text_frame.text = notes

    # ---- text
    def say(self, x, y, w, h, *paragraphs, size=16, colour="ink", font=None, align="l", anchor="t", gap=0.0, line=1.05, link="", name="Text"):
        """Paragraphs of text. *Words between stars* are bold, and `[orange]words[/]` take a colour."""
        box = self.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
        box.name = name
        frame = box.text_frame
        frame.word_wrap = True
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        frame.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        for i, text in enumerate(paragraphs):
            p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            p.line_spacing = line
            if i:
                p.space_before = Pt(gap)
            for piece in re.split(r"(\*[^*]+\*|\[\w+\][^\[]+\[/\])", text):
                if not piece:
                    continue
                run, tone = p.add_run(), colour
                if piece.startswith("*") and piece.endswith("*"):
                    piece, run.font.bold = piece[1:-1], True
                elif m := re.fullmatch(r"\[(\w+)\](.+)\[/\]", piece):
                    tone, piece = m.group(1), m.group(2)
                run.text = piece
                run.font.size = Pt(size)
                if font:
                    run.font.name = font
                if link:
                    run.hyperlink.address = link
                paint(run.font.color, "B9C0CA" if self.dark and tone == "grey" else tone)
        return box

    def big(self, x, y, w, h, text, size=54, colour="ink", **more):
        return self.say(x, y, w, h, text, size=size, colour=colour, font="+mj-lt", line=0.9, **more)

    def logo(self, x, y, size):
        for part in mark(x, y, size, 900):
            self.shapes._spTree.append(etree.fromstring(part))

    # ---- shapes
    def _finish(self, shape, fill, line, width, dash, name):
        if fill:
            shape.fill.solid()
            paint(shape.fill.fore_color, fill)
        else:
            shape.fill.background()
        if line:
            paint(shape.line.color, line)
            shape.line.width = Pt(width)
            if dash:
                shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        else:
            shape.line.fill.background()
        shape.shadow.inherit = False
        shape.name = name
        return shape

    def box(self, x, y, w, h, fill="mist", line="", width=1.0, dash=False, kind=MSO_SHAPE.RECTANGLE, name="Box"):
        return self._finish(self.shapes.add_shape(kind, emu(x), emu(y), emu(w), emu(h)), fill, line, width, dash, name)

    def dot(self, x, y, d, fill="orange", line="", width=1.0, name="Dot"):
        return self.box(x - d / 2, y - d / 2, d, d, fill, line, width, kind=MSO_SHAPE.OVAL, name=name)

    def line(self, x1, y1, x2, y2, colour="ink", width=1.0, dash=False, name="Line", arrow=False):
        l = self.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x1), emu(y1), emu(x2), emu(y2))
        paint(l.line.color, colour)
        l.line.width = Pt(width)
        l._element.spPr.append(etree.fromstring(f'<a:effectLst {NS}/>'))  # no shadow
        if dash:
            l.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        if arrow:
            l.line._get_or_add_ln().append(etree.fromstring(f'<a:tailEnd {NS} type="triangle" w="med" len="med"/>'))
        l.name = name
        return l

    def outline(self, points, fill="mist", line="", width=0.75, name="Outline"):
        """A free shape from a list of points in inches."""
        pen = self.shapes.build_freeform(emu(points[0][0]), emu(points[0][1]), scale=1.0)
        pen.add_line_segments([(emu(x), emu(y)) for x, y in points[1:]], close=True)
        return self._finish(pen.convert_to_shape(), fill, line, width, False, name)

    def picture(self, path, x, y, w=None, h=None, about=""):
        p = self.shapes.add_picture(str(path), emu(x), emu(y), emu(w) if w else None, emu(h) if h else None)
        p._element.nvPicPr.cNvPr.set("descr", about)
        p.name = "Photo"
        return p

    def group(self, name: str, draw) -> None:
        """Everything that draw() adds becomes one group, so that it can be moved as one thing."""
        before = len(self.shapes._spTree)
        draw()
        new = list(self.shapes._spTree)[before:]
        group = self.shapes.add_group_shape()
        for e in new:
            group._element.append(e)
        group._element.recalculate_extents()
        group.name = name

    # ---- tables
    def table(self, x, y, widths, rows, height=0.36, size=14, head=True, last="l"):
        """Rows of text with thin lines between them. No boxes, no stripes."""
        shape = self.shapes.add_table(len(rows), len(widths), emu(x), emu(y), emu(sum(widths)), emu(height * len(rows)))
        shape.name = "Table"
        table = shape.table
        props = table._tbl.tblPr
        for flag in ("firstRow", "bandRow"):
            props.set(flag, "0")
        for style in props.findall(qn("a:tableStyleId")):
            style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # no style, no grid
        for i, w in enumerate(widths):
            table.columns[i].width = emu(w)
        for r, row in enumerate(rows):
            table.rows[r].height = emu(height)
            for c, text in enumerate(row):
                cell = table.cell(r, c)
                cell.margin_left, cell.margin_right, cell.margin_top, cell.margin_bottom = 0, emu(0.12), emu(0.03), emu(0.03)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.RIGHT if last == "r" and c == len(row) - 1 else PP_ALIGN.LEFT
                for piece in re.split(r"(\*[^*]+\*)", text):
                    if piece:
                        run = p.add_run()
                        run.font.bold = True if piece.startswith("*") else None
                        run.text = piece.strip("*")
                        run.font.size = Pt(size - 2 if head and r == 0 else size)
                        paint(run.font.color, "grey" if head and r == 0 else "ink")
                tc = cell._tc.get_or_add_tcPr()
                if r < len(rows) - 1:
                    tc.append(etree.fromstring(f'<a:lnB {NS} w="{9525}">{_solid("accent6")}</a:lnB>'))
        return shape

    # ---- charts
    def chart(self, kind, data, x, y, w, h, inner, name: str, about: str):
        """`inner`: where the axes stand inside the chart, as parts of its size (left, top, width, height)."""
        frame = self.shapes.add_chart(kind, emu(x), emu(y), emu(w), emu(h), data)
        frame.name = name
        frame._element.nvGraphicFramePr.cNvPr.set("descr", about)
        chart = frame.chart
        chart.has_legend = False
        chart.has_title = False
        chart.font.size, chart.font.name = Pt(13), "+mn-lt"
        paint(chart.font.color, "grey")
        area = chart._chartSpace.chart.plotArea
        for old in area.findall(qn("c:layout")):
            area.remove(old)
        c = "http://schemas.openxmlformats.org/drawingml/2006/chart"
        values = "".join(f'<c:{k} val="{v}"/>' for k, v in zip("xywh", inner))
        area.insert(0, etree.fromstring(f'<c:layout xmlns:c="{c}"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>{values}</c:manualLayout></c:layout>'))
        return chart

    @staticmethod
    def axis(axis, low, high, step, grid=False, labels=True, line=True, fmt="0"):
        axis.minimum_scale, axis.maximum_scale, axis.major_unit = low, high, step
        axis.has_major_gridlines, axis.has_minor_gridlines = grid, False
        axis.major_tick_mark = axis.minor_tick_mark = XL_TICK_MARK.NONE
        axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW if labels else XL_TICK_LABEL_POSITION.NONE
        axis.tick_labels.number_format, axis.tick_labels.number_format_is_linked = fmt, False
        if grid:
            paint(axis.major_gridlines.format.line.color, "mist")
            axis.major_gridlines.format.line.width = Pt(1)
        if line:
            paint(axis.format.line.color, "mid")
            axis.format.line.width = Pt(1)
        else:
            axis.format.line.fill.background()


def style_series(series, marker=None, size=4, fill="blue", line="", width=2.0, smooth=False, dash=False, edge=""):
    """A series of a scatter chart: dots, or a line, or both."""
    series.smooth = smooth
    if marker is None:
        series.marker.style = XL_MARKER_STYLE.NONE
    else:
        series.marker.style, series.marker.size = marker, size
        series.marker.format.fill.solid()
        paint(series.marker.format.fill.fore_color, fill)
        if edge:
            paint(series.marker.format.line.color, edge)
            series.marker.format.line.width = Pt(0.75)
        else:
            series.marker.format.line.fill.background()
    if line:
        paint(series.format.line.color, line)
        series.format.line.width = Pt(width)
        if dash:
            series.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        series.format.line.fill.background()


__all__ = ["CategoryChartData", "MSO_SHAPE", "Pt", "Slide", "XL_CHART_TYPE", "XL_LABEL_POSITION", "XL_MARKER_STYLE", "XyChartData", "copy", "emu", "new_deck", "paint", "style_series", "Emu", "Inches", "LEFT", "WIDE"]
