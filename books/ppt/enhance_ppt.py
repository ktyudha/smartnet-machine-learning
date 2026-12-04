"""Enhance the user's presentation: add image-first slides and fix stale numbers.

Usage (python-pptx needed):
  python books/ppt/enhance_ppt.py <dir with rssi_scale.png and relay_mechanism.png>
Reads   books/Salinan 2225640003_Kurniawan Try Yudha_PPT.pptx   (never modified)
Writes  books/Salinan 2225640003_Kurniawan Try Yudha_PPT (enhanced).pptx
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
OUT = os.path.join(BOOKS, "Salinan 2225640003_Kurniawan Try Yudha_PPT (enhanced).pptx")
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


# ---- fixes to stale content --------------------------------------------------------
for sh in slides[8].shapes:                       # slide 9: Configuration Model
    if sh.has_table:
        for row in sh.table.rows:
            if row.cells[0].text.strip() == "class_weight" and row.cells[1].text.strip() == "balanced":
                set_cell(row.cells[1], "None")

metrics = list(csv.DictReader(open(os.path.join(ROOT, "reports", "manual_validation", "manual_metrics.csv"))))
for sh in slides[10].shapes:                      # slide 11: Evaluation Model table
    if sh.has_table:
        t = sh.table
        for i, m in enumerate(metrics, start=1):
            assert t.rows[i].cells[0].text.strip() == m["class"], (t.rows[i].cells[0].text, m["class"])
            set_cell(t.rows[i].cells[1], num(m["precision"]))
            set_cell(t.rows[i].cells[2], num(m["recall"]))
            set_cell(t.rows[i].cells[3], num(m["f1"]))
            set_cell(t.rows[i].cells[4], m["support"])
        n = len(metrics)
        last = t.rows[n + 1]
        set_cell(last.cells[1], num(sum(float(m["precision"]) for m in metrics) / n))
        set_cell(last.cells[2], num(sum(float(m["recall"]) for m in metrics) / n))
        set_cell(last.cells[3], num(sum(float(m["f1"]) for m in metrics) / n))

# ---- slide 8: RSSI scale picture next to the classification table -----------------------
picture(slides[7], os.path.join(GEN, "rssi_scale.png"), 4.55, 1.8, 4.95, 2.85, "Skala kategori RSSI")
text(slides[7], "Label = kategori pembacaan berikutnya (t+1). SNR mengoreksi satu kategori bila selisih "
                "dari SNR yang diharapkan lebih dari 5 dB.", 4.55, 4.7, 4.95, 0.6, size=12, color=MUTED)

# ---- new slide: how the relay works (after slide 7, Block Diagram) -------------------------
s = new_slide("How the Relay Works", 7,
              "Node mengirim broadcast. Gateway selalu memakai RSSI/SNR dari paket langsung node untuk prediksi, "
              "termasuk saat relay aktif. Relay hanya meneruskan paket jika statusnya ON. Paket lewat relay tidak "
              "dipakai untuk prediksi dan duplikat dalam 5 detik dibuang. Relay kembali OFF setelah dua prediksi "
              "berturut-turut menunjukkan link membaik.")
picture(s, os.path.join(GEN, "relay_mechanism.png"), 0.7, 1.45, 8.6, 3.2, "Mekanisme aktivasi relay")
text(s, "Relay kembali OFF setelah link langsung membaik dua kali berturut-turut. Jika paket langsung hilang "
        "total, tidak ada pembacaan baru sehingga status relay tidak berubah (belum diuji khusus).",
     0.8, 4.7, 8.4, 0.6, size=12, color=MUTED)

# ---- new slides after slide 12 (Result Decision Tree); positions count the slide added above --
pos = 13
s = new_slide("Field Test: RSSI and SNR vs Distance", pos,
              "Rata-rata RSSI LOS: -79,4; -91,2; -87,2; -87,3 dBm untuk 50 sampai 200 m. NLOS: -109,9; -108,7; "
              "-110,5; -111,8 dBm. Satu sesi per jarak, NLOS 200 m hanya 10 paket.")
picture(s, os.path.join(DOCIMG, "meas_rssi_vs_distance.png"), 0.6, 1.55, 4.4, 2.8, "RSSI terhadap jarak")
picture(s, os.path.join(DOCIMG, "meas_snr_vs_distance.png"), 5.0, 1.55, 4.4, 2.8, "SNR terhadap jarak")
text(s, "LOS −79 s/d −91 dBm, NLOS sekitar −110 dBm. Satu sesi per jarak; NLOS 200 m hanya 10 paket.",
     0.8, 4.55, 8.4, 0.5, size=13, color=MUTED)

pos += 1
s = new_slide("Relay Behaviour in the Field Test", pos,
              "Area oranye adalah saat relay ON. Pada LOS relay tidak menyala. Pada NLOS relay menyala berulang. "
              "Jeda tanpa garis berarti tidak ada paket yang diterima gateway.")
picture(s, os.path.join(DOCIMG, "meas_timeseries.png"), 0.6, 1.5, 8.8, 3.5, "RSSI terhadap waktu dan relay ON")
text(s, "Area oranye = relay ON. Garis terputus = tidak ada paket diterima gateway.", 0.8, 5.0, 8.4, 0.4,
     size=12, color=MUTED)

pos += 1
s = new_slide("Hysteresis Stabilises the Relay", pos,
              "Simulasi 300 sesi noisy borderline. H=1 berarti tanpa hysteresis. H=2 menurunkan pergantian relay "
              "dari 2,69 menjadi 1,27 per sesi (turun 53 persen), H=3 menjadi 0,83.")
picture(s, os.path.join(DOCIMG, "hysteresis_stability.png"), 0.6, 1.5, 4.4, 3.5, "Pergantian relay per sesi")
text(s, "−53%", 5.4, 1.75, 4.0, 0.9, size=48, bold=True, color=TEAL, font="Raleway")
text(s, "pergantian relay per sesi dengan H = 2 (2,69 → 1,27)", 5.4, 2.7, 4.0, 0.7, size=15)
text(s, "H = 3 menekan lagi hingga 0,83. Simulasi 300 sesi sinyal borderline, bukan pengukuran lapangan.",
     5.4, 3.55, 4.0, 0.9, size=12, color=MUTED)

pos += 1
s = new_slide("Valid or Not Yet?", pos,
              "Sudah terbukti: implementasi sesuai perhitungan manual, relay bisa ON dan OFF sesuai aturan, "
              "hysteresis menstabilkan. Belum: akurasi di lapangan karena data latih sintetis, keunggulan waktu "
              "aktivasi, dan ukuran sampel pengukuran.")
card(s, 0.6, 1.5, 4.2, 3.6, "Sudah", TEAL, "✓")
bullets(s, ["Implementasi model cocok dengan hitungan manual: 1.710 dari 1.710 sampel",
            "Relay bisa ON dan OFF sesuai aturan kategori",
            "Hysteresis H = 2 menurunkan pergantian relay 53%"], 0.85, 2.4, 3.75, 2.6)
card(s, 5.2, 1.5, 4.2, 3.6, "Belum", RED, "!")
bullets(s, ["Akurasi di lapangan: data latih sintetis, label dari aturan",
            "Aktivasi lebih awal dari sistem reaktif: selisih sekitar 0 paket",
            "Pengukuran baru satu sesi per jarak"], 5.45, 2.4, 3.75, 2.6)

pos += 1
s = new_slide("Current Testing and Open Finding", pos,
              "Pengujian saat ini hanya membuktikan relay bisa aktif sesuai yang diinginkan. Ada temuan paket yang "
              "gagal diterima (PDR) tetapi penyebabnya belum ditelusuri. Pengukuran PDR yang benar butuh nomor "
              "urut paket dari node.")
card(s, 0.6, 1.5, 4.2, 3.6, "Yang diuji", TEAL, "1")
bullets(s, ["Percobaan: relay bisa aktif sesuai yang diinginkan",
            "Belum ada uji PDR, energi, dan latency",
            "Belum dibandingkan dengan metode threshold"], 0.85, 2.4, 3.75, 2.6)
card(s, 5.2, 1.5, 4.2, 3.6, "Temuan: PDR", ORANGE, "2")
bullets(s, ["Ada paket yang gagal diterima, penyebab belum ditelusuri",
            "Langkah berikut: nomor urut paket di node, bandingkan log node dan gateway, ulang pengukuran"],
        5.45, 2.4, 3.75, 2.6)

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides))
