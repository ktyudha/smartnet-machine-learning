"""Generate LaTeX tables (tabularray) for the ML chapter from reports/*.csv.

Run from repo root:  python3 books/latex/scripts/gen_tables.py
Writes books/latex/tables/*.tex; chapters \\input them. Re-run after
`make manual-validation` / `make measurement-report` so the book stays in sync.
"""
import csv
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
REP = os.path.join(ROOT, "reports")
OUT = os.path.join(ROOT, "books", "latex", "tables")
ORDER = ["Excellent", "Good", "Fair", "Weak", "Poor"]


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def fnum(x, d=1):
    return f"{float(x):.{d}f}".replace(".", ",")


def table(name, caption, label, spec, header, body, note=None):
    lines = ["\\begin{table}[H]", "  \\centering", f"  \\caption{{{caption}}}",
             f"  \\label{{{label}}}",
             "  \\scriptsize" if len(spec.split()) >= 8 else "  \\footnotesize",
             "  \\setlength{\\tabcolsep}{2pt}",
             # X columns share \linewidth and wrap, so wide tables never overflow
             "  \\begin{tblr}{width=\\linewidth, colspec={"
             + " ".join(f"X[{c}]" for c in spec.split()) + "}, hlines, vlines}",
             "    " + " & ".join(f"\\textbf{{{h}}}" for h in header) + " \\\\"]
    lines += ["    " + " & ".join(r) + " \\\\" for r in body]
    lines += ["  \\end{tblr}"]
    if note:
        lines += ["  \\par\\smallskip{\\footnotesize " + note + "}"]
    lines += ["\\end{table}", ""]
    with open(os.path.join(OUT, name + ".tex"), "w") as f:
        f.write("\n".join(lines))


def main():
    os.makedirs(OUT, exist_ok=True)

    # 1. measurement summary per distance / condition
    S = rows(os.path.join(REP, "measurement_summary.csv"))
    body = []
    for r in S:
        cond = {"SIM": "NLOS (simulasi)"}.get(r["condition"], r["condition"])
        body.append([cond, r["distance_m"], r["runs"], r["n"], r["duration_s"],
                     f"{fnum(r['rssi_mean'])} $\\pm$ {fnum(r['rssi_std'])}",
                     f"{r['rssi_min']} / {fnum(r['rssi_median'], 0)} / {r['rssi_max']}",
                     f"{fnum(r['snr_mean'])} $\\pm$ {fnum(r['snr_std'])}",
                     f"{r['snr_min']} / {r['snr_max']}"])
    table("ukur_ringkas",
          "Ringkasan hasil pengukuran RSSI dan SNR pada setiap jarak dan kondisi",
          "tab:ukur_ringkas", "c c c c c c c c c",
          ["Kondisi", "Jarak (m)", "Sesi", "N", "Durasi (s)", "RSSI rerata $\\pm$ std (dBm)",
           "RSSI min/med/maks", "SNR rerata $\\pm$ std (dB)", "SNR min/maks"],
          body, "Baris simulasi bersifat sintetis (bukan pengukuran lapangan).")

    # 2. predicted class proportion + relay behaviour
    body = []
    for r in S:
        cond = {"SIM": "NLOS (simulasi)"}.get(r["condition"], r["condition"])
        body.append([cond, r["distance_m"]] + [fnum(r[f"pct_{c}"]) for c in ORDER] +
                    [fnum(r["relay_on_pct"]), r["relay_flips"]])
    table("ukur_kelas",
          "Proporsi kelas hasil prediksi (\\%; Exc. = Excellent) dan perilaku relay",
          "tab:ukur_kelas", "c c c c c c c c c",
          ["Kondisi", "Jarak (m)", "Exc."] + ORDER[1:] + ["Relay ON (\\%)", "Ganti relay"], body)

    # 3. manual metrics
    M = rows(os.path.join(REP, "manual_validation", "manual_metrics.csv"))
    body = [[r["class"], r["TP"], r["FP"], r["FN"], r["support"],
             fnum(r["precision"], 3), fnum(r["recall"], 3), fnum(r["f1"], 3)] for r in M]
    n = len(M)
    body.append(["Rata-rata makro", "", "", "", str(sum(int(r["support"]) for r in M)),
                 fnum(sum(float(r["precision"]) for r in M) / n, 3),
                 fnum(sum(float(r["recall"]) for r in M) / n, 3),
                 fnum(sum(float(r["f1"]) for r in M) / n, 3)])
    table("metrik_manual",
          "Metrik evaluasi per kelas yang dihitung manual dari \\textit{confusion matrix}",
          "tab:metrik_manual", "l c c c c c c c",
          ["Kelas", "TP", "FP", "FN", "Support", "Precision", "Recall", "F1"], body)

    # 4. confusion matrix counts
    C = rows(os.path.join(REP, "manual_validation", "manual_confusion.csv"))
    body = [[r["true"]] + [r[c] for c in ORDER] for r in C]
    table("confusion_manual", "\\textit{Confusion matrix} data uji (baris: aktual, kolom: prediksi)",
          "tab:confusion_manual", "l c c c c c", ["Aktual \\textbackslash{} Prediksi"] + ORDER, body)

    # 5. worked samples
    X = rows(os.path.join(REP, "manual_validation", "manual_samples.csv"))
    body = [[r["true_label"], f"{r['rssi_t2']}, {r['rssi_t1']}, {r['rssi_t0']}",
             f"{r['snr_t2']}, {r['snr_t1']}, {r['snr_t0']}",
             f"{r['delta_rssi_1']}, {r['delta_rssi_2']}", f"{r['delta_snr_1']}, {r['delta_snr_2']}",
             r["tree_depth_used"], r["manual_prediction"], r["model_prediction"],
             "Ya" if r["match"] == "1" else "Tidak"] for r in X]
    table("sampel_manual", "Contoh perhitungan manual lima sampel data uji",
          "tab:sampel_manual", "l c c c c c c c c",
          ["Aktual", "RSSI $t_2,t_1,t_0$", "SNR $t_2,t_1,t_0$", "$\\Delta$RSSI 1,2",
           "$\\Delta$SNR 1,2", "Level", "Pred. manual", "Pred. model", "Cocok"], body)

    # 6. hysteresis trace
    H = rows(os.path.join(REP, "manual_validation", "manual_hysteresis.csv"))
    body = [[r["t"], r["prediction"], "ON" if r["wants_on"] == "1" else "OFF", r["streak"],
             "ON" if r["relay_manual"] == "1" else "OFF",
             "ON" if r["relay_code"] == "1" else "OFF"] for r in H]
    table("hysteresis_manual", "Jejak perhitungan manual hysteresis ($H=2$) dibandingkan dengan program",
          "tab:hysteresis_manual", "c c c c c c",
          ["$t$", "Prediksi", "Arah", "Streak", "Relay manual", "Relay program"], body)

    # 7. hysteresis stability
    Y = rows(os.path.join(REP, "hysteresis_stability.csv"))
    base = float(Y[0]["avg_flaps_per_session"])
    body = [[r["hysteresis"], fnum(r["avg_flaps_per_session"], 2), fnum(r["std_flaps_per_session"], 2),
             fnum(100 * (1 - float(r["avg_flaps_per_session"]) / base), 0)] for r in Y]
    table("hysteresis_stabilitas",
          "Jumlah pergantian relay (\\textit{flap}) per sesi pada skenario sinyal borderline",
          "tab:hysteresis_stabilitas", "c c c c",
          ["Hysteresis $H$", "Rata-rata flap/sesi", "Std", "Penurunan (\\%)"], body,
          "Simulasi 300 sesi tipe \\textit{noisy\\_borderline}; $H=1$ berarti tanpa hysteresis.")

    # 8. theory vs measurement
    T = rows(os.path.join(REP, "theory_reference.csv"))
    body = [[r["condition"], r["distance_m"].split(".")[0], fnum(r["rssi_mean"]),
             fnum(r["rssi_theory_fs"]), fnum(r["rssi_gap_db"]), fnum(r["snr_mean"]),
             fnum(r["snr_theory_fs"]), fnum(r["above_sensitivity_db"])] for r in T]
    table("teori_ukur",
          "Perbandingan RSSI dan SNR hasil pengukuran dengan perhitungan teori ruang bebas",
          "tab:teori_ukur", "c c c c c c c c",
          ["Kondisi", "Jarak (m)", "RSSI ukur (dBm)", "RSSI teori (dBm)", "Selisih (dB)",
           "SNR ukur (dB)", "SNR teori (dB)", "Margin atas sensitivitas (dB)"], body)


if __name__ == "__main__":
    main()
