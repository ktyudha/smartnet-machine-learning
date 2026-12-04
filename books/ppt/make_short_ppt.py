"""Short version (6 content slides, graphics first) of the user's presentation.

Usage (python-pptx needed):
  python books/ppt/enhance_ppt.py <dir with rssi_scale.png and relay_mechanism.png>
Reads   books/Salinan 2225640003_Kurniawan Try Yudha_PPT.pptx   (never modified)
Writes  books/Salinan 2225640003_Kurniawan Try Yudha_PPT (ringkas).pptx
"""
import copy
import csv
import os
import sys

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
BOOKS = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(BOOKS, ".."))
SRC = os.path.join(BOOKS, "Salinan 2225640003_Kurniawan Try Yudha_PPT.pptx")
OUT = os.path.join(BOOKS, "Salinan 2225640003_Kurniawan Try Yudha_PPT (ringkas).pptx")
DOCIMG = os.path.join(BOOKS, "latex", "assets", "doc")
GEN = sys.argv[1]
INK, MUTED = RGBColor(0x1A, 0x1A, 0x1A), RGBColor(0x59, 0x59, 0x59)
TEAL, RED, ORANGE = RGBColor(0x1B, 0x99, 0x8B), RGBColor(0xC8, 0x55, 0x3D), RGBColor(0xB3, 0x60, 0x1A)
CARD = RGBColor(0xF3, 0xF3, 0xF3)

prs = Presentation(SRC)
slides = list(prs.slides)
title_tpl = next(sh for sh in slides[5].shapes if sh.name == "Google Shape;128;p18")  # "System Diagram" title


# ---- helpers ------------------------------------------------------------------
def new_slide(title, position, notes=None):
    s = prs.slides.add_slide(prs.slide_layouts[2])           # TITLE_AND_BODY, like the other content slides
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    el = copy.deepcopy(title_tpl._element)
    s.shapes._spTree.append(el)
    box = s.shapes[-1]
    box.text_frame.paragraphs[0].runs[0].text = title
    for extra in box.text_frame.paragraphs[0].runs[1:]:
        extra._r.getparent().remove(extra._r)
    lst = prs.slides._sldIdLst
    sid = lst[-1]
    lst.remove(sid)
    lst.insert(position, sid)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def picture(slide, path, x, y, w, h, name):
    iw, ih = Image.open(path).size
    r = min(w / iw, h / ih)
    pw, ph = iw * r, ih * r
    pic = slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                   Inches(pw), Inches(ph))
    pic.name = name
    pic._element.nvPicPr.cNvPr.set("descr", name)
    return pic


def text(slide, s, x, y, w, h, size=13, bold=False, color=INK, font="Lato", align=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = s
    r.font.size, r.font.bold, r.font.name = Pt(size), bold, font
    r.font.color.rgb = color
    if align:
        p.alignment = align
    return tb


def bullets(slide, items, x, y, w, h, size=14):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = it
        r.font.size, r.font.name = Pt(size), "Lato"
        r.font.color.rgb = INK
        p.space_after = Pt(7)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "228600")
        pPr.set("indent", "-228600")
        bu = etree.SubElement(pPr, qn("a:buChar"))
        bu.set("char", "•")
    return tb


def card(slide, x, y, w, h, heading, color, mark):
    rr = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    rr.adjustments[0] = 0.06
    rr.fill.solid()
    rr.fill.fore_color.rgb = CARD
    rr.line.fill.background()
    rr.shadow.inherit = False
    dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.25), Inches(y + 0.22), Inches(0.55), Inches(0.55))
    dot.fill.solid()
    dot.fill.fore_color.rgb = color
    dot.line.fill.background()
    dot.shadow.inherit = False
    tf = dot.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = mark
    r.font.size, r.font.bold, r.font.name = Pt(20), True, "Lato"
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    text(slide, heading, x + 0.95, y + 0.27, w - 1.1, 0.5, size=20, bold=True, font="Raleway")


def set_cell(cell, value):
    p = cell.text_frame.paragraphs[0]
    if p.runs:
        p.runs[0].text = value
        for extra in p.runs[1:]:
            extra._r.getparent().remove(extra._r)
    else:
        p.add_run().text = value


def num(x, d=3):
    return f"{float(x):.{d}f}".replace(".", ",")




def chip(slide, x, y, w, head, sub, color, head_size=24):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = head
    r.font.size, r.font.bold, r.font.name = Pt(head_size), True, "Raleway"
    r.font.color.rgb = color
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = sub
    r2.font.size, r2.font.name = Pt(12), "Lato"
    r2.font.color.rgb = MUTED
    return tb


# ---- slide "classification": RSSI scale next to the table ------------------------------
picture(slides[7], os.path.join(GEN, "rssi_scale.png"), 4.55, 1.8, 4.95, 2.85, "Skala kategori RSSI")
text(slides[7], "Label = kategori pembacaan berikutnya (t+1). SNR mengoreksi satu kategori bila selisih "
                "dari SNR yang diharapkan lebih dari 5 dB.", 4.55, 4.7, 4.95, 0.6, size=12, color=MUTED)

# ---- new slides (appended; reordered below) ---------------------------------------------------
s_relay = new_slide("How the Relay Works", len(prs.slides._sldIdLst))
picture(s_relay, os.path.join(GEN, "relay_mechanism.png"), 0.7, 1.4, 8.6, 3.45, "Mekanisme aktivasi relay")
text(s_relay, "Jika paket langsung hilang total, tidak ada pembacaan baru sehingga status relay tidak berubah "
              "(belum diuji khusus).", 0.8, 4.95, 8.4, 0.4, size=12, color=MUTED)

s_model = new_slide("Model Result and Hysteresis", len(prs.slides._sldIdLst))
picture(s_model, os.path.join(DOCIMG, "confusion_matrix.png"), 0.6, 1.4, 4.2, 3.1, "Confusion matrix")
picture(s_model, os.path.join(DOCIMG, "hysteresis_stability.png"), 5.2, 1.4, 4.2, 3.1, "Pergantian relay per sesi")
chip(s_model, 0.6, 4.6, 4.2, "79,47%", "akurasi, F1 0,795. Cocok hitungan manual 1.710/1.710 (data latih sintetis)", TEAL)
chip(s_model, 5.2, 4.6, 4.2, "−53%", "pergantian relay dengan hysteresis H = 2 (2,69 → 1,27 per sesi)", TEAL)

s_field = new_slide("Field Test: Relay Follows the Link", len(prs.slides._sldIdLst))
picture(s_field, os.path.join(DOCIMG, "meas_timeseries.png"), 0.6, 1.35, 8.8, 3.1, "RSSI terhadap waktu, area oranye = relay ON")
chip(s_field, 0.6, 4.55, 2.85, "LOS", "−79 s/d −91 dBm, relay tidak menyala", TEAL, 20)
chip(s_field, 3.6, 4.55, 2.85, "NLOS", "≈ −110 dBm, relay menyala berulang", ORANGE, 20)
chip(s_field, 6.6, 4.55, 2.85, "Jeda", "tanpa paket (PDR gagal), belum ditelusuri", RED, 20)

s_valid = new_slide("Valid or Not Yet?", len(prs.slides._sldIdLst))
card(s_valid, 0.5, 1.45, 2.95, 3.7, "Sudah", TEAL, "✓")
bullets(s_valid, ["Cocok hitungan manual: 1.710 dari 1.710", "Relay ON/OFF sesuai aturan kategori",
                  "Hysteresis: relay flap turun 53%"], 0.7, 2.4, 2.6, 2.7, size=12)
card(s_valid, 3.55, 1.45, 2.95, 3.7, "Belum", RED, "!")
bullets(s_valid, ["Akurasi lapangan: data latih sintetis", "Aktif lebih awal: selisih sekitar 0 paket",
                  "Baru satu sesi per jarak"], 3.75, 2.4, 2.6, 2.7, size=12)
card(s_valid, 6.6, 1.45, 2.95, 3.7, "Temuan", ORANGE, "?")
bullets(s_valid, ["Uji saat ini: relay bisa aktif sesuai yang diinginkan", "Paket gagal (PDR) belum ditelusuri",
                  "Berikut: nomor urut paket, log node vs gateway"], 6.8, 2.4, 2.6, 2.7, size=12)

# ---- order + drop the rest ---------------------------------------------------------------------
lst = prs.slides._sldIdLst
ids = {id(sl): sl.slide_id for sl in prs.slides}
by_id = {ids[id(sl)]: el for sl, el in zip(prs.slides, list(lst))}
order = [slides[0], slides[1], slides[5], s_relay, slides[7], s_model, s_field, s_valid, slides[13]]
keep = {ids[id(sl)] for sl in order}
for sid, el in list(by_id.items()):
    if sid not in keep:
        prs.part.drop_rel(el.get(qn("r:id")))
for el in list(lst):
    lst.remove(el)
for sl in order:
    lst.append(by_id[ids[id(sl)]])

# ---- speaker notes from the script ---------------------------------------------------------------
import re
md = open(os.path.join(HERE, "script_presentasi.md"), encoding="utf-8").read()
notes = {int(m.group(1)): m.group(2).strip()
         for m in re.finditer(r"^## Slide (\d+) .*?\n(.*?)(?=^## |^---)", md, re.S | re.M)}
for i, sl in enumerate(prs.slides, start=1):
    if i in notes:
        sl.notes_slide.notes_text_frame.text = notes[i]

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides), "notes for:", sorted(notes))
