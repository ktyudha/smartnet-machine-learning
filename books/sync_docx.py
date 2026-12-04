"""Make a copy of the user's "-Fix.docx" that carries the same corrections as the LaTeX book.

Usage (python-docx needed):  python books/sync_docx.py
Reads   books/2225640003_Kurniawan Try Yudha_Evaluasi 1 -Fix.docx   (never modified)
Writes  books/2225640003_Kurniawan Try Yudha_Evaluasi 1 -Fix (sinkron buku).docx

Applies the paragraph overrides of scripts/docx_to_latex.py (Bab 2-4), rebuilds the
summary / theory tables from reports/*.csv, restores the hysteresis section, adds
Batasan Masalah, Bab 5 (Kesimpulan, Saran) and Abstrak / Abstract / Kata Pengantar.
"""
import copy
import os
import re
import sys

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "scripts"))
sys.path.insert(0, HERE)
import build_evaluasi_docx as B          # noqa: E402  (helpers only; main() is not run)
import docx_to_latex as L                # noqa: E402

SRC = os.path.join(HERE, "2225640003_Kurniawan Try Yudha_Evaluasi 1 -Fix.docx")
OUT = os.path.join(HERE, "2225640003_Kurniawan Try Yudha_Evaluasi 1 -Fix (sinkron buku).docx")
TEX = os.path.join(HERE, "latex")
NS = B.NS

# ----------------------------------------------------------------------------
# LaTeX -> docx markup (*italic*) for the override strings
# ----------------------------------------------------------------------------
REFNUM = {"tab:4.9": "4.9", "tab:4.10": "4.10", "tab:4.12": "4.12", "tab:4.6-1": "4.6",
          "tab:4.6-2": "4.6", "fig:4.4": "4.4", "tab:hyst-stab": "4.17", "fig:hyst-stab": "4.11"}
SUBS = {"0": "₀", "1": "₁", "2": "₂", "3": "₃", "t": "ₜ", "r": "ᵣ", "x": "ₓ", "k": "ₖ"}


def md(s):
    s = s.replace("Tabel~\\ref{tab:4.6-1} dan \\ref{tab:4.6-2}", "Tabel 4.6")
    s = re.sub(r"\\ref\{([^}]*)\}", lambda m: REFNUM.get(m.group(1), "?"), s)
    s = re.sub(r"\\textit\{([^{}]*)\}", r"*\1*", s)
    s = re.sub(r"\\textit\{([^{}]*)\}", r"*\1*", s)
    s = re.sub(r"\\textbf\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\text\{([^{}]*)\}", r"\1", s)
    s = s.replace("$-$", "−").replace("{,}", ",").replace("\\log_{10}", "log₁₀")
    s = s.replace("d_{km}", "d km").replace("f_{MHz}", "f MHz")
    for a, b in (("\\rightarrow", "→"), ("\\pm", "±"), ("\\approx", "≈"), ("\\Delta", "Δ"),
                 ("\\leq", "≤"), ("\\geq", "≥"), ("\\sigma", "σ"), ("\\mu", "μ"),
                 ("\\sum_{k}", "Σ"), ("\\sum", "Σ"), ("\\times", "×"), ("\\%", "%"),
                 ("\\_", "_"), ("\\&", "&"), ("``", "“"), ("''", "”"), ("---", "—"), ("--", "–"),
                 ("~", " "), ("\\ ", " ")):
        s = s.replace(a, b)
    s = re.sub(r"_\{([0-9a-z]+)\}", lambda m: "".join(SUBS.get(c, c) for c in m.group(1)), s)
    s = re.sub(r"_([0-9tr])", lambda m: SUBS.get(m.group(1), "_" + m.group(1)), s)
    s = re.sub(r"\^\{?([^{}$\s]*)\}?", r"^\1", s)
    s = s.replace("$", "").replace("{", "").replace("}", "").replace("\\", "")
    s = re.sub(r"[ ]{2,}", " ", s)
    return s.strip()


def parts_of_par(p):
    """Rebuild a paragraph's content as [(markup, bold) | 'BR'] from its current runs."""
    out = []
    lines = L.para_lines(p)
    for i, ln in enumerate(lines):
        if i:
            out.append("BR")
        for t, it, bd in ln:
            if t.strip() == "" and not t:
                continue
            out.append(((f"*{t}*" if it and t.strip() else t).replace("\t", " "), bd))
    return out


def line_text(ln):
    return "".join(t for t, _, _ in ln).strip()


# ----------------------------------------------------------------------------
def nobm(el):
    for b in list(el.iter(qn("w:bookmarkStart"), qn("w:bookmarkEnd"))):
        b.getparent().remove(b)
    return el


def item(n, text):
    return parse_xml(
        f'<w:p {NS}><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
        f'<w:ind w:left="1800" w:hanging="360"/><w:jc w:val="both"/></w:pPr>'
        f'{B.runs_from_markup(f"{n}. " + text)}</w:p>')


def front_par(text, bold=False, jc="both", before=0, after=120):
    return parse_xml(
        f'<w:p {NS}><w:pPr><w:spacing w:before="{before}" w:after="{after}" w:line="360" '
        f'w:lineRule="auto"/><w:jc w:val="{jc}"/></w:pPr>{B.runs_from_markup(text, bold)}</w:p>')


def page_break():
    return parse_xml(f'<w:p {NS}><w:r><w:br w:type="page"/></w:r></w:p>')


def var_map():
    v = {}
    for line in open(os.path.join(TEX, "config", "variables.tex"), encoding="utf-8"):
        m = re.match(r"\\newcommand\{\\(\w+)\}\{(.*)\}\s*(%.*)?$", line.strip())
        if m:
            v[m.group(1)] = m.group(2)
    return v


def tex_blocks(path):
    """Very small TeX -> [('p'|'item', text)] for the hand-written front matter / Bab 5 parts."""
    v = var_map()
    v["TanggalSidang"] = "Surabaya, 4 Desember 2026"
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"\\\\\[[^\]]*\]", "\n\n", s)
    s = "\n".join(l for l in s.split("\n") if not l.lstrip().startswith("%"))
    for k, val in v.items():
        s = re.sub(r"\\%s\b(?:\{\})?" % k, lambda m, val=val: val, s)
    s = re.sub(r"\\(cleardoublepage|chapter\*?\{[^}]*\}|addcontentsline\{[^}]*\}\{[^}]*\}\{[^}]*\}|"
               r"thispagestyle\{[^}]*\}|vspace\{[^}]*\}|noindent|begin\{(flushright|enumerate)\}"
               r"(\[[^\]]*\])?|end\{(flushright|enumerate)\})", "", s)
    blocks = []
    for chunk in re.split(r"\n\s*\n", s):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "\\item" in chunk:
            for it in chunk.split("\\item")[1:]:
                blocks.append(("item", md(re.sub(r"\s+", " ", it))))
        else:
            blocks.append(("p", md(re.sub(r"\s+", " ", chunk))))
    return blocks


# ----------------------------------------------------------------------------
def main():
    d = docx.Document(SRC)
    body = d.element.body
    from docx.text.paragraph import Paragraph

    def all_pars():
        return [Paragraph(e, d) for e in body.iterchildren() if e.tag == qn("w:p")]

    # --- chapter tracking + paragraph overrides ------------------------------
    chapter = 0
    done = set()
    for p in all_pars():
        style = p.style.name if p.style is not None else ""
        if style == "Heading 1":
            m = re.search(r"BAB\s*(\d)", p.text)
            if m:
                chapter = int(m.group(1))
            continue
        if chapter not in (2, 3, 4):
            continue
        lines = L.para_lines(p)
        for li, ln in enumerate(lines):
            txt = line_text(ln)
            for (ch, prefix), new in L.OVERRIDES.items():
                if ch == chapter and txt.startswith(prefix) and (ch, prefix) not in done:
                    done.add((ch, prefix))
                    texts = [md(x) for x in new.split("\n\n")]
                    parts = []
                    for j, ln2 in enumerate(lines):
                        if j:
                            parts.append("BR")
                        if j == li:
                            parts.append((texts[0], False))
                        else:
                            for t, it, bd in ln2:
                                parts.append(((f"*{t}*" if it and t.strip() else t), bd))
                    B.set_runs(p._p, parts)
                    prev = p._p
                    for extra in texts[1:]:
                        np_ = nobm(copy.deepcopy(p._p))
                        B.set_runs(np_, [(extra, False)])
                        prev.addnext(np_)
                        prev = np_
    missing = [k for k in L.OVERRIDES if k not in done and k[0] in (2, 3, 4)]
    print("overrides not matched:", missing)

    for p in all_pars():
        if p.text.strip() == "Pemodelan Decision Tree Regressor":
            for t in p._p.xpath(".//w:t"):
                if t.text and "Regressor" in t.text:
                    t.text = t.text.replace("Regressor", "Classifier")

    # --- captions / simple edits ------------------------------------------------
    for p in all_pars():
        if p.text.strip().startswith("Gambar 4.4") and "sintetis" not in p.text:
            ts = p._p.xpath(".//w:t")
            ts[-1].text = (ts[-1].text or "").rstrip() + " (sintetis)"

    # --- tables -------------------------------------------------------------------
    def swap(old, new):
        old.addnext(new)
        old.getparent().remove(old)

    for t in list(d.tables):
        hdr = [c.text.strip() for c in t.rows[0].cells]
        j = " | ".join(hdr)
        if "RSSI rerata" in j:
            body_rows = []
            for r in L._csv("measurement_summary.csv"):
                if r["condition"] == "SIM":
                    continue
                n = lambda x, dd=1: B.num(x, dd)           # noqa: E731
                body_rows.append([r["condition"], r["distance_m"], r["n"], r["duration_s"],
                                  f"{n(r['rssi_mean'])} ± {n(r['rssi_std'])}",
                                  f"{n(r['rssi_min'], 0)} / {n(r['rssi_max'], 0)}",
                                  f"{n(r['snr_mean'])} ± {n(r['snr_std'])}",
                                  f"{n(r['snr_min'], 0)} / {n(r['snr_max'], 0)}"])
            swap(t._tbl, B.table(["Kondisi", "Jarak (m)", "N paket", "Durasi (s)",
                                  "*RSSI* rerata ± std (dBm)", "*RSSI* min / maks",
                                  "*SNR* rerata ± std (dB)", "*SNR* min / maks"],
                                 body_rows, [800, 700, 700, 800, 1300, 1000, 1300, 1000],
                                 size=17, align_first_left=False))
        elif "RSSI teori (dBm)" in j:
            body_rows = [[r["condition"], r["distance_m"].split(".")[0], B.num(r["rssi_mean"]),
                          B.num(r["rssi_theory_fs"]), B.num(r["rssi_gap_db"]), B.num(r["snr_mean"]),
                          B.num(r["snr_theory_fs"]), B.num(r["above_sensitivity_db"])]
                         for r in L._csv("theory_reference.csv")]
            swap(t._tbl, B.table(["Kondisi", "Jarak (m)", "RSSI ukur (dBm)", "RSSI teori (dBm)",
                                  "Selisih (dB)", "SNR ukur (dB)", "SNR teori (dB)",
                                  "Margin di atas sensitivitas (dB)"], body_rows,
                                 [800, 700, 900, 900, 850, 850, 850, 1710], size=17))
        elif any("SNR Multihop" in h for h in hdr):
            for tr in t._tbl.xpath("./w:tr")[1:]:
                tc = tr.xpath("./w:tc")[-1]
                ts = tc.xpath(".//w:t")
                if ts and ts[0].text.strip().startswith("≈"):
                    ts[0].text = "≈ 12*"
                    for x in ts[1:]:
                        x.text = ""

    # --- images: theory figure + equations -----------------------------------------
    from docx.shared import Cm
    A = L.A

    def swap_blob(par_el, png, width_cm):
        bl = next(par_el.iter("{%s}blip" % A))
        part = d.part.related_parts[bl.get(qn("r:embed"))]
        part._blob = open(png, "rb").read()
        import struct
        w, h = struct.unpack(">II", part._blob[16:24])
        cx, cy = int(width_cm * 360000), int(width_cm * 360000 * h / w)
        for e in par_el.xpath(".//wp:extent"):
            e.set("cx", str(cx))
            e.set("cy", str(cy))
        for e in par_el.iter("{%s}ext" % A):
            e.set("cx", str(cx))
            e.set("cy", str(cy))

    n = 0
    for e in list(body.iterchildren()):
        if e.tag != qn("w:p"):
            continue
        for bl in e.iter("{%s}blip" % A):
            n += 1
            if n == 9:
                swap_blob(e, os.path.join(HERE, "scripts", "eq", "eq_standar.png"), 4.5)
            elif n == 10:
                swap_blob(e, os.path.join(HERE, "scripts", "eq", "eq_metrik.png"), 12.0)
            elif n == 11:
                e.getparent().remove(e)
                break
    for p in all_pars():
        if p.text.strip().startswith("Gambar 4.10"):
            prev = p._p.getprevious()
            swap_blob(prev, os.path.join(B.FIG, "theory_vs_measured.png"), 12.5)

    # --- hysteresis block before the analysis section --------------------------------
    hs = L._csv("hysteresis_stability.csv")
    base = float(hs[0]["avg_flaps_per_session"])
    hrows = [[r["hysteresis"], B.num(r["avg_flaps_per_session"], 2), B.num(r["std_flaps_per_session"], 2),
              B.num(100 * (1 - float(r["avg_flaps_per_session"]) / base), 0)] for r in hs]
    target = next(p for p in all_pars() if p.text.strip().startswith("ANALISIS HASIL EKSPERIMEN"))
    cur = B.Cursor(d, target._p.getprevious())
    cur.add(B.para(
        "Pengaruh *hysteresis* terhadap stabilitas relay diuji dengan simulasi 300 sesi bertipe "
        "*noisy borderline*, yaitu sinyal yang berada tepat di sekitar batas kategori dengan derau "
        "tinggi. Hasilnya pada Tabel 4.17 dan Gambar 4.11: *hysteresis* H = 2 menurunkan pergantian "
        "relay dari 2,69 menjadi 1,27 kali per sesi (turun 53%), dan H = 3 menjadi 0,83 kali per "
        "sesi.", before=60))
    cur.add(B.caption_table("Tabel 4.17", "Pergantian Relay per Sesi pada Skenario Sinyal *Borderline* "
                                          "(H = 1 Berarti Tanpa *Hysteresis*)"))
    cur.add(B.table(["*Hysteresis* (H)", "Rata-rata pergantian per sesi", "Simpangan baku",
                     "Penurunan (%)"], hrows, [1500, 2300, 1700, 1400], size=20,
                    align_first_left=False))
    cur.picture(os.path.join(B.FIG, "hysteresis_stability.png"), 12.0)
    cur.add(B.caption_figure("Gambar 4.11", "Pengaruh Nilai *Hysteresis* terhadap Jumlah Pergantian "
                                            "Relay per Sesi"))

    # --- Batasan Masalah (before TUJUAN) ---------------------------------------------
    tujuan = next(p for p in all_pars() if p.text.strip().startswith("TUJUAN"))
    batas = nobm(copy.deepcopy(tujuan._p))
    B.set_runs(batas, [("BATASAN MASALAH", False), "BR",
                       ("Batasan masalah pada penelitian proyek akhir ini adalah sebagai berikut:", False)])
    tujuan._p.addprevious(batas)
    items = [m for k, m in tex_blocks(os.path.join(TEX, "chapters", "bab1.tex")) if False]
    batasan_txt = re.findall(r"\\item (.*?)(?=\\item|\\end\{enumerate\})", L.BATASAN, re.S)
    prev = batas
    for i, tx in enumerate(batasan_txt, 1):
        e = item(i, md(re.sub(r"\s+", " ", tx)))
        prev.addnext(e)
        prev = e

    # --- Bab 5 -------------------------------------------------------------------------
    h1 = [Paragraph(e, d) for e in body.iterchildren() if e.tag == qn("w:p")
          and Paragraph(e, d).style is not None and Paragraph(e, d).style.name == "Heading 1"]
    bab5 = next(p for p in h1 if "BAB 5" in p.text.replace("\n", " "))
    pustaka = next(p for p in h1 if "DAFTAR PUSTAKA" in p.text)
    for r in bab5._p.xpath(".//w:t"):
        if r.text and "KESIMPULAN" in r.text:
            r.text = r.text.replace("KESIMPULAN", "PENUTUP")
    sec_tpl = None
    e = bab5._p.getnext()
    while e is not None and e is not pustaka._p:
        nxt = e.getnext()
        if sec_tpl is None and e.tag == qn("w:p") and "BAGIAN YANG SUDAH" in "".join(e.itertext()):
            sec_tpl = copy.deepcopy(e)
        if e.tag != qn("w:sectPr"):
            body.remove(e)
        e = nxt
    cur = B.Cursor(d, bab5._p)
    b5 = open(os.path.join(TEX, "chapters", "bab5.tex"), encoding="utf-8").read()
    intro = re.search(r"\\chapter\{PENUTUP\}\s*(.*?)\\section", b5, re.S).group(1)
    cur.add(B.para(md(re.sub(r"\s+", " ", intro)), before=60))
    for title in ("KESIMPULAN", "SARAN"):
        sec = nobm(copy.deepcopy(sec_tpl))
        B.set_runs(sec, [(title, False)])
        cur.add(sec)
        part = b5.split("\\section{%s}" % title)[1].split("\\section{")[0]
        lead = part.split("\\begin{enumerate}")[0]
        cur.add(B.para(md(re.sub(r"\s+", " ", lead)), before=60, after=60))
        for i, tx in enumerate(re.findall(r"\\item (.*?)(?=\\item|\\end\{enumerate\})", part, re.S), 1):
            cur.add(item(i, md(re.sub(r"\s+", " ", tx))))

    # --- Abstrak / Abstract / Kata Pengantar (after the cover, before Bab 1) -------------
    bab1 = next(p for p in h1 if "BAB 1" in p.text.replace("\n", " "))
    cur = B.Cursor(d, bab1._p.getprevious())
    for name, title in (("abstrak", "ABSTRAK"), ("abstract", "ABSTRACT"),
                        ("kata_pengantar", "KATA PENGANTAR")):
        cur.add(page_break())
        cur.add(front_par(title, bold=True, jc="center", after=240))
        k = 0
        for kind, tx in tex_blocks(os.path.join(TEX, "pages", name + ".tex")):
            if tx in ("Kata Kunci", "Keywords"):
                cur.add(front_par(tx, bold=True, before=120))
            elif kind == "item":
                k += 1
                cur.add(item(k, tx))
            else:
                k = 0
                cur.add(front_par(tx))
    cur.add(page_break())

    d.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
