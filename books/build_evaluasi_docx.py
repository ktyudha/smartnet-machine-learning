"""Revise the Evaluasi 1 .docx: add measurement detail, manual validation,
theory comparison and fix numbers that disagree with the project.

Usage (python-docx needed):  python books/build_evaluasi_docx.py
Reads  books/2225640003_Kurniawan Try Yudha_Evaluasi 1.docx  (never modified)
Writes books/2225640003_Kurniawan Try Yudha_Evaluasi 1 (revisi).docx

Tables/figures come from reports/ (make measurement-report, manual-validation,
theory-reference, hysteresis-analysis). Markup in text: *italic*.
"""
import copy
import csv
import os
import re
from xml.sax.saxutils import escape

import docx
from docx.oxml import parse_xml
from docx.shared import Cm
from docx.text.paragraph import Paragraph

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REP = os.path.join(ROOT, "reports")
FIG = os.path.join(REP, "figures")
SRC = os.path.join(HERE, "2225640003_Kurniawan Try Yudha_Evaluasi 1.docx")
OUT = os.path.join(HERE, "2225640003_Kurniawan Try Yudha_Evaluasi 1 (revisi).docx")
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
FONT = ('<w:rFonts w:ascii="Times New Roman" w:cs="Times New Roman" '
        'w:eastAsia="Times New Roman" w:hAnsi="Times New Roman"/>')
ORDER = ["Excellent", "Good", "Fair", "Weak", "Poor"]


# ── helpers ───────────────────────────────────────────────────────
def rows_of(name, sub=""):
    with open(os.path.join(REP, sub, name), newline="") as f:
        return list(csv.DictReader(f))


def num(x, d=1):
    return f"{float(x):.{d}f}".replace(".", ",").replace("-", "−")


def run_xml(text, bold=False, italic=False, size=24):
    rpr = FONT + ('<w:b w:val="1"/><w:bCs w:val="1"/>' if bold else "") \
        + ('<w:i w:val="1"/><w:iCs w:val="1"/>' if italic else "") \
        + f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    return (f'<w:r><w:rPr>{rpr}</w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r>')


def runs_from_markup(markup, bold=False, size=24):
    out = []
    for i, seg in enumerate(re.split(r"\*([^*]+)\*", markup)):
        if seg:
            out.append(run_xml(seg, bold=bold, italic=(i % 2 == 1), size=size))
    return "".join(out)


def para(markup, jc="both", left=1440, bold=False, size=24, before=0, after=0, keep=False):
    sp = f'<w:spacing w:before="{before}" w:after="{after}" w:line="240" w:lineRule="auto"/>'
    kn = "<w:keepNext/>" if keep else ""
    return parse_xml(
        f'<w:p {NS}><w:pPr>{kn}{sp}<w:ind w:left="{left}" w:firstLine="0"/>'
        f'<w:jc w:val="{jc}"/></w:pPr>{runs_from_markup(markup, bold, size)}</w:p>')


def caption_table(label, text):          # above the table, like "Tabel 4.5"
    return parse_xml(
        f'<w:p {NS}><w:pPr><w:keepNext/><w:spacing w:after="60" w:before="60" '
        f'w:line="240" w:lineRule="auto"/><w:ind w:left="720" w:firstLine="720"/>'
        f'<w:jc w:val="center"/></w:pPr>{run_xml(label + " ", bold=True)}'
        f'{runs_from_markup(text)}</w:p>')


def caption_figure(label, text):         # below the figure, like "Gambar 4.2"
    return parse_xml(
        f'<w:p {NS}><w:pPr><w:spacing w:after="120" w:before="60" w:line="240" '
        f'w:lineRule="auto"/><w:ind w:left="1440" w:firstLine="0"/><w:jc w:val="center"/>'
        f'</w:pPr>{run_xml(label + " ", bold=True)}'
        f'{run_xml(text.replace("*", ""), italic=True)}</w:p>')


def subheading_like(template_el, title):
    el = copy.deepcopy(template_el)
    runs = el.xpath("./w:r")
    for r in runs[1:]:
        el.remove(r)
    for t in runs[0].xpath(".//w:t"):
        t.text = title
    for t in runs[0].xpath(".//w:br"):
        runs[0].remove(t)
    return el


def table(header, body, widths, size=20, align_first_left=True):
    total = sum(widths)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)

    def cell(text, w, head=False, left=False):
        shade = '<w:shd w:fill="d9d9d9" w:val="clear"/>' if head else ""
        jc = "left" if left else "center"
        return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shade}'
                f'<w:vAlign w:val="center"/></w:tcPr><w:p><w:pPr><w:spacing w:line="240" '
                f'w:lineRule="auto"/><w:jc w:val="{jc}"/></w:pPr>'
                f'{runs_from_markup(str(text), bold=head, size=size)}</w:p></w:tc>')

    def row(cells, head=False):
        trpr = ('<w:trPr><w:cantSplit w:val="1"/><w:tblHeader w:val="1"/></w:trPr>' if head
                else '<w:trPr><w:cantSplit w:val="1"/></w:trPr>')
        return "<w:tr>" + trpr + "".join(
            cell(c, w, head, left=(align_first_left and i == 0 and not head))
            for i, (c, w) in enumerate(zip(cells, widths))) + "</w:tr>"

    b = "".join(f'<w:{s} w:color="000000" w:space="0" w:sz="4" w:val="single"/>'
                for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    return parse_xml(
        f'<w:tbl {NS}><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/><w:jc w:val="left"/>'
        f'<w:tblInd w:w="1440" w:type="dxa"/><w:tblBorders>{b}</w:tblBorders>'
        f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="60" w:type="dxa"/>'
        f'<w:right w:w="60" w:type="dxa"/></w:tblCellMar><w:tblLook w:val="0000"/></w:tblPr>'
        f'<w:tblGrid>{grid}</w:tblGrid>{row(header, True)}'
        + "".join(row(r) for r in body) + "</w:tbl>")


class Cursor:
    def __init__(self, d, anchor):
        self.d, self.el = d, anchor

    def add(self, el):
        self.el.addnext(el)
        self.el = el

    def picture(self, path, width_cm=12.5):
        p = self.d.add_paragraph()
        p.add_run().add_picture(path, width=Cm(width_cm))
        pr = parse_xml(f'<w:pPr {NS}><w:keepNext/><w:ind w:left="1440" w:firstLine="0"/>'
                       f'<w:jc w:val="center"/></w:pPr>')
        p._p.insert(0, pr)
        self.add(p._p)

    def spacer(self):
        self.add(parse_xml(f'<w:p {NS}><w:pPr><w:spacing w:after="0"/></w:pPr></w:p>'))


def set_runs(el, parts):
    """Replace all runs of paragraph el. parts: list of (markup, bold) or 'BR'."""
    for r in el.xpath("./w:r"):
        el.remove(r)
    for part in parts:
        if part == "BR":
            el.append(parse_xml(f'<w:r {NS}><w:br/></w:r>'))
        else:
            markup, bold = part
            for r in parse_xml(f'<w:p {NS}>{runs_from_markup(markup, bold)}</w:p>').xpath("./w:r"):
                el.append(r)


def replace_in_par(el, old, new):
    for r in el.xpath(".//w:t"):
        if r.text and old in r.text:
            r.text = r.text.replace(old, new)
            return True
    raise AssertionError(f"text not found: {old[:50]}")


def set_cell(tbl_el, r, c, text):
    cell = tbl_el.xpath("./w:tr")[r].xpath("./w:tc")[c]
    ts = cell.xpath(".//w:t")
    ts[0].text = text
    for t in ts[1:]:
        t.text = ""


# ── main ──────────────────────────────────────────────────────────
def main():
    d = docx.Document(SRC)
    E = list(d.element.body.iterchildren())          # original indices
    assert Paragraph(E[262], d).text.strip().startswith("BAB 4")
    assert Paragraph(E[414], d).text.startswith("ANALISIS HASIL")
    SUB = E[310]                                      # style of sub-headings

    # ---- A. Batas kategori (setelah Parameter Eksperimen) --------------
    cur = Cursor(d, E[276])
    cur.add(subheading_like(E[269], "Batas Kategori Kualitas Link"))
    cur.add(para(
        "Label kelas kualitas link ditentukan melalui dua langkah. Langkah pertama menetapkan "
        "tingkat dasar berdasarkan nilai *RSSI* sesuai Tabel 4.9. Langkah kedua mengoreksi "
        "tingkat tersebut dengan *SNR*: apabila *SNR* terukur lebih dari 5 dB di atas *SNR* yang "
        "diharapkan pada tingkat itu, kategori dinaikkan satu tingkat, dan apabila lebih dari "
        "5 dB di bawahnya, kategori diturunkan satu tingkat."))
    cur.add(caption_table("Tabel 4.9", "Batas *RSSI*, *SNR* yang Diharapkan, dan Keputusan Relay "
                                       "pada Setiap Kategori"))
    cur.add(table(["Kategori", "RSSI (dBm)", "SNR diharapkan (dB)", "Keputusan relay"],
                  [["Excellent", "≥ −65", "9,7", "OFF"],
                   ["Good", "−85 ≤ RSSI < −65", "3,1", "OFF"],
                   ["Fair", "−97 ≤ RSSI < −85", "−0,3", "OFF"],
                   ["Weak", "−108 ≤ RSSI < −97", "−3,1", "ON"],
                   ["Poor", "RSSI < −108", "−8,5", "ON"]],
                  [1500, 2700, 1800, 1560], size=22))
    cur.add(para(
        "Sebagai contoh, *RSSI* −90 dBm termasuk kategori Fair dengan *SNR* yang diharapkan "
        "−0,3 dB. Jika *SNR* terukur 6 dB, selisihnya 6,3 dB (lebih dari 5 dB) sehingga "
        "kategori naik menjadi Good. Jika *SNR* terukur −7 dB, selisihnya −6,7 dB "
        "sehingga kategori turun menjadi Weak.", before=60))
    cur.add(para(
        "Label pada setiap data latih adalah kategori untuk pembacaan *berikutnya* (t+1), bukan "
        "pembacaan saat ini. Batas pada Tabel 4.9 dikalibrasi dari rata-rata *RSSI* dan *SNR* "
        "setiap kategori pada dataset lapangan awal, sehingga merupakan kriteria operasional "
        "penelitian ini dan dapat berbeda dari rentang acuan pada Tabel 2.1."))
    cur.add(para(
        "Fitur selisih dihitung dengan ΔX₁ = X(t₁) − X(t₂) dan "
        "ΔX₂ = X(t₀) − X(t₁), dengan X adalah *RSSI* atau *SNR*. "
        "Sebelum masuk ke model, setiap fitur distandarisasi dengan z = (x − μ) / σ, "
        "di mana μ dan σ dihitung hanya dari data latih.", before=60))

    # ---- B. Penyesuaian teks yang sudah ada ----------------------------
    replace_in_par(E[274], "yang dipisahkan secara kronologis per sesi link untuk memastikan "
                   "tidak terjadi kebocoran data antara data latih dan data uji",
                   "yang dipisahkan secara acak terstratifikasi per kelas (80% data latih dan "
                   "20% data uji)")
    set_runs(E[279], [("Sumber dan Komposisi Data", True), "BR", (
        "Penelitian ini memakai dua jenis data. Pertama, data pengukuran lapangan berupa *RSSI* "
        "dan *SNR* yang dicatat oleh *gateway* pada link langsung *node*→*gateway* (alamat "
        "1→3) pada jarak 50, 100, 150, dan 200 m dengan kondisi *LOS* dan *NLOS*. Data ini "
        "dipakai untuk menganalisis kualitas link dan perilaku relay. Kedua, dataset pelatihan "
        "sebanyak 8.550 baris yang dibangkitkan oleh simulator deret waktu *RSSI/SNR* (data "
        "sintetis) dengan enam tipe sesi, yaitu *stable good*, *stable medium*, *stable poor*, "
        "*degrading*, *improving*, dan *noisy borderline*. Simulator dikalibrasi dari rata-rata "
        "*RSSI* dan *SNR* setiap kategori pada dataset lapangan awal, dan seluruh baris dataset "
        "pelatihan ditandai sebagai data sintetis.", False)])
    set_runs(E[281], [("Rekayasa Fitur dan Label Data", True), "BR", (
        "Setiap baris dataset memuat jendela tiga pembacaan terakhir (t− 2, t− 1, "
        "t₀) *RSSI* dan *SNR* beserta empat fitur selisih, sehingga totalnya sepuluh fitur. "
        "Label setiap baris adalah kategori kualitas link pada pembacaan berikutnya (t+1), "
        "ditentukan dengan batas pada Tabel 4.9. Dataset terdiri atas 8.550 baris dari 950 sesi "
        "(12 pembacaan per sesi). Data dibagi menjadi 80% data latih (6.840 baris) dan 20% data "
        "uji (1.710 baris) secara terstratifikasi per kelas dengan *random_state* 42. Pembagian "
        "dilakukan per baris, bukan per sesi, sehingga baris dari sesi yang sama dapat berada "
        "pada kedua himpunan. Nilai *RSSI* pada dataset berkisar antara −145 dBm dan "
        "−20 dBm. Nilai di bawah −120 dBm merupakan artefak simulator karena berada di "
        "bawah batas sensitivitas modul. Sebaran dataset ditunjukkan pada Gambar 4.4.", False)])
    cur = Cursor(d, E[281])
    cur.picture(os.path.join(FIG, "meas_dataset_distribution.png"), 13.0)
    cur.add(caption_figure("Gambar 4.4", "Distribusi kelas dan sebaran *RSSI*/*SNR* pada dataset "
                                         "pelatihan (sintetis)"))
    replace_in_par(E[284], "augmentasi data", "pembangkitan dataset sintetis")
    set_cell(E[300], 4, 1, "None")
    set_cell(E[300], 4, 2, "Tanpa pembobotan kelas")
    replace_in_par(E[305], "secara kronologis per sesi link untuk menghindari kebocoran data antara data "
                   "latih dan data uji", "secara acak terstratifikasi per kelas (80% latih, 20% uji)")

    cr = {r["class"]: r for r in rows_of("classification_report.csv")}
    for i, c in enumerate(ORDER, start=1):
        set_cell(E[307], i, 1, num(cr[c]["precision"], 3))
        set_cell(E[307], i, 2, num(cr[c]["recall"], 3))
        set_cell(E[307], i, 3, num(cr[c]["f1_score"], 3))
    m = rows_of("manual_metrics.csv", "manual_validation")
    for j, k in enumerate(("precision", "recall", "f1"), start=1):
        set_cell(E[307], 6, j, num(sum(float(r[k]) for r in m) / 5, 3))
    set_runs(E[308], [(
        "Model mencapai akurasi keseluruhan sebesar 79,47% dengan *F1-Score* rata-rata (makro) "
        "sebesar 0,795. Kelas Excellent dan Poor menunjukkan kinerja terbaik dengan *F1-Score* "
        "masing-masing 0,891 dan 0,860 karena karakteristik *RSSI* kedua kelas jauh berbeda "
        "sehingga lebih mudah dibedakan. Kelas Fair dan Weak menunjukkan kinerja lebih rendah "
        "(*F1-Score* 0,697 dan 0,731) karena berada pada zona transisi dengan rentang *RSSI* "
        "yang berdekatan (−85 sampai −108 dBm), sehingga batas keputusan antarkelas "
        "kurang jelas.", False)])
    set_runs(E[312], [(
        "Sebagian besar kesalahan klasifikasi terjadi antarkelas yang bertetangga. Hanya 5 dari "
        "351 kesalahan (1,4%) yang melompati lebih dari satu tingkat, dan model tidak pernah "
        "memprediksi Poor sebagai Excellent atau sebaliknya. Dari sisi aktivasi relay, kesalahan "
        "yang paling relevan adalah Weak yang diprediksi sebagai Fair (46 dari 290 sampel Weak, "
        "atau 0,16), karena kondisi yang seharusnya mengaktifkan relay tidak terdeteksi pada "
        "prediksi tersebut. Hysteresis dan pembacaan berikutnya mengurangi dampak kesalahan "
        "sesaat ini, tetapi tidak menghilangkannya.", False)])

    # ---- C. Hasil pengukuran detail + perbandingan teori ---------------
    S = rows_of("measurement_summary.csv")
    # ---- C0. Tabel 4.6: tambah kolom SNR (Direct dari log, Multihop estimasi) ----
    from docx.table import Table
    snr_direct = {(r["condition"], r["distance_m"]): num(r["snr_mean"]) for r in rows_of("measurement_summary.csv")}

    def rebuild_46(idx, cond):
        old = Table(E[idx], d)
        body = []
        for row in old.rows[1:]:
            no, dist, rssi_d, qual, relay, rssi_m = [c.text.strip() for c in row.cells]
            dist_i = dist.replace(" ", "")
            snr_d = "\u2013" if rssi_d in ("-", "\u2013", "") else snr_direct[(cond, dist_i)]
            # estimate only where a multihop RSSI exists: SNR = RSSI - N (N = -117 dBm),
            # capped near 12 dB, the highest SNR the module reports in the gateway logs
            snr_m = "\u2013" if rssi_m in ("-", "\u2013", "") else "\u2248 12*"
            fix = lambda v: ("\u2212" + v[1:]) if re.match(r"^-\d", v) else (
                "\u2013" if v in ("-", "") else v)
            body.append([no, dist, fix(rssi_d), snr_d, qual, relay, fix(rssi_m), snr_m])
        new_tbl = table(["No", "Jarak (m)", "RSSI Direct (dBm)", "SNR Direct (dB)",
                         "Kualitas Link Direct", "Relay", "RSSI Multihop (dBm)",
                         "SNR Multihop (dB)"],
                        body, [500, 800, 950, 950, 1300, 800, 1100, 1160], size=20,
                        align_first_left=False)
        E[idx].addnext(new_tbl)
        E[idx].getparent().remove(E[idx])
        E[idx] = new_tbl

    rebuild_46(369, "LOS")
    rebuild_46(372, "NLOS")
    note = para(
        "Keterangan: *SNR Direct* adalah rata-rata sesi dari log *gateway* (Tabel 4.10), sedangkan "
        "*RSSI Direct* adalah nilai representatif hasil pembacaan langsung. *SNR Multihop* "
        "(nilai bertanda bintang) tidak tercatat pada log sehingga bukan hasil pengukuran. Nilainya diestimasi dari "
        "*RSSI Multihop* dengan SNR = RSSI \u2212 N, di mana N = \u2212117 dBm adalah lantai "
        "derau penerima (*bandwidth* 125 kHz, NF 6 dB), dan dibatasi sekitar 12 dB sesuai batas "
        "pelaporan *SNR* modul yang teramati pada log (maksimum 13 dB). Tanda \u2013 berarti "
        "tidak ada pembacaan.", size=20, before=80, after=80)
    E[372].addnext(note)
    E[372] = note

    cur = Cursor(d, E[372])
    cur.add(subheading_like(SUB, "Hasil Pengukuran RSSI dan SNR Berdasarkan Sesi Pengujian"))
    cur.add(para(
        "Tabel 4.6 menyajikan nilai *RSSI* representatif pada setiap jarak. Untuk melihat "
        "pengukuran secara lebih rinci, bagian ini menyajikan statistik seluruh paket yang "
        "diterima *gateway* selama sesi pengujian (cap waktu log 28 November 2026). Setiap "
        "baris log adalah satu paket yang diterima dari *node* (alamat 1). Data 200 m merupakan "
        "segmen akhir pada log sesi 150 m, yaitu setelah *node* dipindahkan ke jarak 200 m "
        "(mulai pukul 15:09:41 untuk *LOS* dan 14:51:04 untuk *NLOS*). Segmen *NLOS* 200 m "
        "hanya berisi 10 paket (68 detik), sehingga statistiknya belum kuat."))
    cur.add(caption_table("Tabel 4.10", "Ringkasan Hasil Pengukuran *RSSI* dan *SNR* pada Setiap "
                                        "Jarak dan Kondisi"))
    body = [[r["condition"], r["distance_m"], r["n"], r["duration_s"],
             f"{num(r['rssi_mean'])} ± {num(r['rssi_std'])}",
             f"{r['rssi_min'].replace('-', chr(8722))} / {r['rssi_max'].replace('-', chr(8722))}",
             f"{num(r['snr_mean'])} ± {num(r['snr_std'])}",
             f"{r['snr_min'].replace('-', chr(8722))} / {r['snr_max'].replace('-', chr(8722))}"]
            for r in S]
    cur.add(table(["Kondisi", "Jarak (m)", "N paket", "Durasi (s)", "RSSI rerata ± std (dBm)",
                   "RSSI min / maks", "SNR rerata ± std (dB)", "SNR min / maks"],
                  body, [800, 700, 750, 800, 1400, 1100, 1210, 800], size=17))
    cur.add(para(
        "Pada kondisi *LOS*, *RSSI* rata-rata berada pada −79,4 sampai −91,2 dBm dengan "
        "*SNR* sekitar 12 dB. Pada kondisi *NLOS*, *RSSI* rata-rata sudah mencapai −109 "
        "sampai −112 dBm bahkan pada jarak 50 m, dengan *SNR* mendekati 0 dB pada 50 sampai "
        "150 m dan −8,7 dB pada 200 m. Pada *NLOS*, *RSSI* hampir tidak berubah terhadap "
        "jarak karena nilainya sudah mendekati batas sensitivitas penerima. Pada *LOS*, *RSSI* "
        "150 m (−87,2 dBm) dan 200 m (−87,3 dBm) hampir sama, dan keduanya lebih tinggi "
        "daripada 100 m (−91,2 dBm). Hal ini menunjukkan bahwa satu sesi pengukuran pada "
        "setiap jarak masih dipengaruhi kondisi sesaat seperti *fading*, posisi antena, dan "
        "lingkungan, sehingga pengukuran berulang diperlukan untuk menegaskan tren.", before=60))
    cur.add(caption_table("Tabel 4.11", "Proporsi Kelas Hasil Prediksi (%) dan Perilaku Relay "
                                        "pada Setiap Pengukuran"))
    body = [[r["condition"], r["distance_m"]] + [num(r[f"pct_{c}"]) for c in ORDER]
            + [num(r["relay_on_pct"]), r["relay_flips"]] for r in S]
    cur.add(table(["Kondisi", "Jarak (m)", "Excellent", "Good", "Fair", "Weak", "Poor",
                   "Relay ON (%)", "Pergantian relay"],
                  body, [800, 800, 950, 800, 800, 800, 800, 900, 910], size=17))
    cur.add(para(
        "Pada *LOS*, relay tidak pernah aktif pada seluruh jarak walaupun sebagian kecil "
        "prediksi mencapai kelas Weak (0,9 sampai 2,2%), karena *hysteresis* menahan perubahan "
        "status oleh prediksi tunggal. Pada *NLOS*, relay aktif pada 68 sampai 75% pembacaan "
        "di jarak 50 sampai 150 m, dan pada seluruh 10 paket di jarak 200 m. Jumlah pergantian "
        "relay pada *NLOS* (16 sampai 26 kali per sesi) mencerminkan sinyal yang berfluktuasi "
        "di sekitar batas kategori Weak.", before=60))
    for fname, lab, cap, w in [
        ("meas_rssi_vs_distance.png", "Gambar 4.5", "*RSSI* terhadap Jarak pada Kondisi *LOS* dan "
         "*NLOS* (Garis Putus-putus: Batas Kategori *RSSI*)", 12.5),
        ("meas_snr_vs_distance.png", "Gambar 4.6", "*SNR* terhadap Jarak pada Kondisi *LOS* dan "
         "*NLOS*", 12.5),
        ("meas_boxplot.png", "Gambar 4.7", "Sebaran *RSSI* dan *SNR* Hasil Pengukuran pada Setiap "
         "Jarak dan Kondisi", 13.0),
        ("meas_timeseries.png", "Gambar 4.8", "*RSSI* terhadap Waktu pada Setiap Jarak dan Kondisi "
         "(Area Oranye: Relay ON; Garis Terputus pada Jeda Pencatatan > 5 Detik)", 13.0),
        ("meas_label_distribution.png", "Gambar 4.9", "Proporsi Kelas Kualitas Link Hasil Prediksi "
         "pada Setiap Pengukuran", 12.5)]:
        cur.picture(os.path.join(FIG, fname), w)
        cur.add(caption_figure(lab, cap))

    # theory comparison
    T = rows_of("theory_reference.csv")
    cur.add(subheading_like(SUB, "Perbandingan Hasil Pengukuran dengan Teori"))
    cur.add(para(
        "Hasil pengukuran dibandingkan dengan perhitungan teori untuk melihat seberapa jauh "
        "propagasi di lokasi pengujian menyimpang dari kondisi ideal. Rugi lintasan ruang "
        "bebas (*free-space path loss*) dihitung dengan FSPL = 20 log₁₀(d km) + "
        "20 log₁₀(f MHz) + 32,44, dan *RSSI* teori = Pₜₓ + Gₜ + Gᵣ "
        "− FSPL. Dengan Pₜₓ = 7 dBm (daya pancar *node* pada *firmware* pengujian), "
        "f = 868 MHz, dan penguatan antena diasumsikan 0 dBi, *RSSI* teori adalah −58,2; "
        "−64,2; −67,7; dan −70,2 dBm pada 50, 100, 150, dan 200 m. Lantai derau penerima N = −174 + "
        "10 log₁₀(B) + NF = −117,0 dBm (B = 125 kHz, NF = 6 dB) dan batas "
        "demodulasi *SF7* sebesar −7,5 dB memberi sensitivitas −124,5 dBm. *SNR* "
        "teori dihitung sebagai *RSSI* dikurangi N."))
    cur.add(caption_table("Tabel 4.12", "Perbandingan *RSSI* dan *SNR* Hasil Pengukuran dengan "
                                        "Teori Ruang Bebas"))
    body = [[r["condition"], r["distance_m"].split(".")[0], num(r["rssi_mean"]),
             num(r["rssi_theory_fs"]), num(r["rssi_gap_db"]), num(r["snr_mean"]),
             num(r["snr_theory_fs"]), num(r["above_sensitivity_db"])] for r in T]
    cur.add(table(["Kondisi", "Jarak (m)", "RSSI ukur (dBm)", "RSSI teori (dBm)", "Selisih (dB)",
                   "SNR ukur (dB)", "SNR teori (dB)", "Margin di atas sensitivitas (dB)"],
                  body, [800, 700, 900, 900, 850, 850, 850, 1710], size=17))
    cur.picture(os.path.join(FIG, "theory_vs_measured.png"), 12.5)
    cur.add(caption_figure("Gambar 4.10", "*RSSI* Hasil Pengukuran Dibandingkan dengan Teori Ruang "
                                          "Bebas dan Sensitivitas *SF7*"))
    cur.add(para(
        "*RSSI* terukur lebih rendah daripada teori ruang bebas, yaitu 17 sampai 27 dB pada "
        "*LOS* dan 42 sampai 52 dB pada *NLOS* (Tabel 4.12). Pada jarak yang sama, *RSSI* "
        "*NLOS* lebih rendah 17,5 sampai 30,5 dB daripada *LOS*, dan selisih inilah yang "
        "menggambarkan redaman tambahan akibat halangan. Selisih pada *LOS* wajar karena "
        "teori ruang bebas mengabaikan antena yang rendah dan dekat tanah (pantulan lintasan "
        "ganda), vegetasi padi, rugi kabel dan konektor, serta ketidaksesuaian polarisasi. "
        "Pada *NLOS*, dinding beton menambah redaman puluhan dB sehingga *RSSI* hanya 12,7 "
        "sampai 15,8 dB di atas sensitivitas dan hampir tidak berubah terhadap jarak. *SNR* teori "
        "(47 sampai 59 dB) jauh melebihi *SNR* terukur pada *LOS* (sekitar 12 dB) karena nilai "
        "*SNR* yang dilaporkan modul terbatas pada kisaran 12 sampai 13 dB. Dengan demikian "
        "*SNR* *LOS* yang datar tidak berarti kualitas link pada setiap jarak sama.", before=60))

    # ---- D. Validasi perhitungan manual ---------------------------------
    cur = Cursor(d, E[413])
    cur.add(subheading_like(SUB, "Validasi Model dengan Perhitungan Manual"))
    cur.add(para(
        "Untuk memastikan keluaran program sesuai dengan teori, seluruh tahap dihitung ulang "
        "secara manual tanpa memanggil fungsi prediksi, yaitu perhitungan fitur selisih, "
        "standarisasi, penelusuran pohon keputusan node demi node, perhitungan *Gini impurity*, "
        "metrik evaluasi, dan logika *hysteresis*. Hasil perhitungan manual kemudian "
        "dibandingkan dengan keluaran program."))
    cur.add(para(
        "Pada setiap node, pohon membandingkan satu fitur terstandarisasi z dengan ambang θ: "
        "jika z ≤ θ menuju anak kiri, jika tidak menuju anak kanan, hingga mencapai "
        "daun. Prediksi adalah kelas dengan proporsi terbesar pada daun tersebut. Sebagai "
        "contoh, sampel berlabel Excellent dengan *RSSI* (t₂, t₁, t₀) = −79, "
        "−76, −75 dBm dan *SNR* = 6, 9, 8 dB dihitung sebagai berikut. Selisih: "
        "ΔRSSI₁ = −76 − (−79) = 3 dan ΔRSSI₂ = −75 "
        "− (−76) = 1. Standarisasi: RSSI(t₀) = (−75 − (−84,94)) / "
        "25,37 = 0,392 dan SNR(t₀) = (8 − 1,23) / 7,62 = 0,888. Penelusuran: node 0 "
        "(RSSI(t₀) = 0,392 > −0,339, kanan) → node 92 (SNR(t₀) = 0,888 > 0,764, "
        "kanan) → node 150 (RSSI(t₀) ≤ 0,606, kiri) → node 151 (> 0,066, kanan) "
        "→ node 161 (SNR(t₀) ≤ 1,052, kiri) → node 162 (ΔRSSI₁ = 0,822 "
        "> 0,277, kanan) → daun 166 dengan proporsi Excellent 0,676 dan Good 0,324. "
        "Prediksi manual adalah Excellent, sama dengan program.", before=60))
    X = rows_of("manual_samples.csv", "manual_validation")
    cur.add(caption_table("Tabel 4.13", "Contoh Perhitungan Manual Lima Sampel Data Uji"))
    body = [[r["true_label"], f"{r['rssi_t2']}, {r['rssi_t1']}, {r['rssi_t0']}",
             f"{r['snr_t2']}, {r['snr_t1']}, {r['snr_t0']}",
             f"{r['delta_rssi_1']}, {r['delta_rssi_2']}", f"{r['delta_snr_1']}, {r['delta_snr_2']}",
             r["manual_prediction"], r["model_prediction"],
             "Ya" if r["match"] == "1" else "Tidak"] for r in X]
    body = [[c.replace("-", "−") for c in row] for row in body]
    cur.add(table(["Aktual", "RSSI (t₂, t₁, t₀)", "SNR (t₂, t₁, t₀)",
                   "ΔRSSI 1, 2", "ΔSNR 1, 2", "Prediksi manual", "Prediksi program",
                   "Cocok"],
                  body, [850, 1300, 1150, 800, 800, 1000, 1000, 660], size=17))
    cur.add(para(
        "Penelusuran manual juga diterapkan pada seluruh 1.710 data uji, dan hasilnya sama dengan "
        "keluaran program pada 1.710 dari 1.710 sampel (100%).", before=60))
    cur.add(para(
        "*Gini impurity* suatu node dengan proporsi kelas pₖ dihitung dengan "
        "G = 1 − Σ pₖ². Pada root (6.840 sampel) diperoleh G = 0,7887, sama "
        "dengan nilai yang tersimpan pada model. Root memisahkan data pada RSSI(t₀) "
        "≤ −0,339 (terstandarisasi), dengan *Gini* tertimbang kedua anak sebesar 0,6578, "
        "sehingga *information gain* = 0,7887 − 0,6578 = 0,1309."))
    C = rows_of("manual_confusion.csv", "manual_validation")
    cur.add(caption_table("Tabel 4.14", "*Confusion Matrix* Data Uji (Baris: Aktual, Kolom: "
                                        "Prediksi)"))
    cur.add(table(["Aktual \\ Prediksi"] + ORDER, [[r["true"]] + [r[c] for c in ORDER] for r in C],
                  [1800, 1152, 1152, 1152, 1152, 1152], size=20))
    cur.add(para(
        "Dari *confusion matrix* pada Tabel 4.14, akurasi dihitung sebagai jumlah diagonal "
        "dibagi jumlah seluruh sampel, yaitu 1.359 / 1.710 = 0,7947. Untuk setiap kelas, "
        "*Precision* = TP / (TP + FP), *Recall* = TP / (TP + FN), dan *F1-Score* = 2PR / (P + R). "
        "Sebagai contoh, kelas Weak memiliki TP = 205, FP = 66, dan FN = 85, sehingga "
        "*Precision* = 205 / 271 = 0,756, *Recall* = 205 / 290 = 0,707, dan *F1-Score* = 0,731. "
        "Seluruh kelas ditampilkan pada Tabel 4.15, dengan rata-rata makro *F1-Score* 0,795 yang "
        "sama dengan keluaran *scikit-learn*.", before=60))
    cur.add(caption_table("Tabel 4.15", "Metrik Evaluasi per Kelas yang Dihitung Manual"))
    body = [[r["class"], r["TP"], r["FP"], r["FN"], r["support"], num(r["precision"], 3),
             num(r["recall"], 3), num(r["f1"], 3)] for r in m]
    body.append(["Rata-rata makro", "", "", "", "1710",
                 num(sum(float(r["precision"]) for r in m) / 5, 3),
                 num(sum(float(r["recall"]) for r in m) / 5, 3),
                 num(sum(float(r["f1"]) for r in m) / 5, 3)])
    cur.add(table(["Kelas", "TP", "FP", "FN", "Support", "Precision", "Recall", "F1-Score"],
                  body, [1500, 700, 700, 700, 900, 1100, 1000, 960], size=20))

    H = rows_of("manual_hysteresis.csv", "manual_validation")
    cur.add(para(
        "Logika *hysteresis* (H = 2) juga dihitung manual. Relay berganti status hanya setelah "
        "dua prediksi berturut-turut dengan label yang sama pada arah baru (Weak dan Poor "
        "menghendaki relay ON). Tabel 4.16 menunjukkan bahwa relay beralih ke ON pada prediksi "
        "Weak kedua yang berurutan (t = 5), tetap ON saat Weak diikuti Good (t = 6), dan status "
        "hasil hitung manual sama dengan program pada seluruh langkah.", before=60))
    cur.add(caption_table("Tabel 4.16", "Jejak Perhitungan Manual *Hysteresis* (H = 2) "
                                        "Dibandingkan dengan Program"))
    cur.add(table(["t", "Prediksi", "Arah", "Streak", "Relay manual", "Relay program"],
                  [[r["t"], r["prediction"], "ON" if r["wants_on"] == "1" else "OFF", r["streak"],
                    "ON" if r["relay_manual"] == "1" else "OFF",
                    "ON" if r["relay_code"] == "1" else "OFF"] for r in H],
                  [600, 1500, 1100, 1000, 1700, 1660], size=20, align_first_left=False))
    Y = rows_of("hysteresis_stability.csv")
    base = float(Y[0]["avg_flaps_per_session"])
    cur.add(para(
        "Pengaruh *hysteresis* terhadap stabilitas relay diuji dengan simulasi 300 sesi bertipe "
        "*noisy borderline*, yaitu sinyal yang berada tepat di sekitar batas kategori dengan "
        "derau tinggi. Hasilnya pada Tabel 4.17 dan Gambar 4.11: *hysteresis* H = 2 menurunkan "
        "pergantian relay dari 2,69 menjadi 1,27 kali per sesi (turun 53%), dan H = 3 menjadi "
        "0,83 kali per sesi.", before=60))
    cur.add(caption_table("Tabel 4.17", "Pergantian Relay per Sesi pada Skenario Sinyal "
                                        "*Borderline* (H = 1 Berarti Tanpa *Hysteresis*)"))
    cur.add(table(["Hysteresis (H)", "Rata-rata pergantian per sesi", "Simpangan baku",
                   "Penurunan (%)"],
                  [[r["hysteresis"], num(r["avg_flaps_per_session"], 2),
                    num(r["std_flaps_per_session"], 2),
                    num(100 * (1 - float(r["avg_flaps_per_session"]) / base), 0)] for r in Y],
                  [1500, 2700, 1800, 1560], size=22, align_first_left=False))
    cur.picture(os.path.join(FIG, "hysteresis_stability.png"), 12.5)
    cur.add(caption_figure("Gambar 4.11", "Pengaruh Nilai *Hysteresis* terhadap Jumlah Pergantian "
                                          "Relay per Sesi"))

    # ---- E. Analisis hasil (disesuaikan dengan hasil yang dapat dibuktikan) ----
    set_runs(E[414], [
        ("ANALISIS HASIL EKSPERIMEN", True), "BR",
        ("Berdasarkan seluruh hasil eksperimen, analisis berikut diarahkan untuk menjawab "
         "permasalahan utama penelitian, yaitu apakah klasifikasi kualitas link berbasis "
         "*Decision Tree* dapat dipakai sebagai dasar keputusan aktivasi relay pada jaringan "
         "LoRa *multihop*.", False), "BR", "BR",
        ("Pertama, dataset pelatihan terdiri atas 8.550 baris sintetis yang mencakup seluruh "
         "kategori kualitas link, yaitu Excellent (21,4%), Good (28,1%), Fair (19,4%), Weak "
         "(17,0%), dan Poor (14,1%). Komposisi yang cukup merata membuat model tidak condong "
         "ke kategori tertentu.", False), "BR", "BR",
        ("Kedua, model *Decision Tree* dengan *max_depth* = 7 mencapai akurasi 79,47% dan "
         "*F1-Score* makro 0,795 pada data uji. Hasil ini telah diverifikasi dengan perhitungan "
         "manual: penelusuran pohon secara manual sama dengan keluaran program pada 1.710 dari "
         "1.710 sampel. Bila ditinjau sebagai keputusan relay (ON untuk Weak dan Poor), 1.625 "
         "dari 1.710 sampel (95,0%) benar. Dari 531 sampel yang seharusnya relay ON, 50 (9,4%) "
         "diprediksi OFF, dan dari 1.179 sampel yang seharusnya OFF, 35 (3,0%) diprediksi ON. "
         "Angka ini dihitung per prediksi, sebelum *hysteresis*.", False), "BR", "BR",
        ("Ketiga, fitur *RSSI*(t₀) dan *SNR*(t₀) menyumbang 96,9% kepentingan fitur, "
         "sedangkan seluruh fitur selisih hanya sekitar 2,6%. Artinya prediksi model sangat "
         "bergantung pada pembacaan terkini. Pengujian pada 300 sesi simulasi yang memburuk "
         "bertahap menunjukkan selisih waktu aktivasi relay antara sistem berbasis model dan "
         "sistem reaktif yang memakai aturan kategori pada pembacaan saat ini rata-rata sekitar "
         "0 paket (model lebih awal pada sekitar 27% sesi, sama pada 46%, dan lebih lambat pada "
         "27%). Karena itu keunggulan waktu aktivasi (proaktif) belum terbukti pada penelitian "
         "ini. Kontribusi yang dapat dibuktikan adalah klasifikasi kualitas link yang konsisten "
         "dan keputusan relay yang stabil: *hysteresis* H = 2 menurunkan pergantian relay "
         "sebesar 53% pada sinyal yang berfluktuasi di sekitar batas kategori.", False), "BR", "BR",
        ("Keterbatasan penelitian ini adalah sebagai berikut. Pertama, dataset pelatihan "
         "bersifat sintetis dan labelnya dibentuk dari aturan pada Tabel 4.9, sehingga akurasi "
         "79,47% mengukur kemampuan model menirukan aturan tersebut, bukan akurasi pada kondisi "
         "lapangan. Kedua, data latih dan data uji dibagi per baris sehingga baris dari sesi yang "
         "sama dapat berada pada kedua himpunan dan akurasi cenderung optimistis. Ketiga, "
         "pengukuran lapangan baru mencakup satu sesi pada setiap jarak, dan segmen *NLOS* 200 m "
         "hanya berisi 10 paket. Sebagai langkah lanjutan, diperlukan pengukuran berulang pada "
         "berbagai jarak dan kondisi, pembagian data per sesi, serta pengukuran *packet delivery "
         "ratio* dengan nomor urut paket.", False)])

    # ---- Bab 5: samakan angka dengan hasil akhir ------------------------
    for i in (417, 418, 419):
        for a_, b_ in (("76,8%", "79,47%"), ("0,738", "0,795"),
                       ("dan augmentasi data hingga", "dan pembangkitan dataset sintetis hingga")):
            try:
                replace_in_par(E[i], a_, b_)
            except AssertionError:
                pass

    d.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
