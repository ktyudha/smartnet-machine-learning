"""Theory vs measurement reference (link budget, log-distance fit).

Computes the *theoretical* RSSI/SNR at each distance and sets it next to the
measured values in reports/measurement_summary.csv. Nothing here edits
measured data. Outputs: reports/theory_reference.{csv,md},
reports/figures/theory_vs_measured.png

Assumptions (edit the constants to match the real hardware):
  Ptx 7 dBm (node pengirim: LoRa/node_dummy/src/main.cpp, TXP), 868 MHz, SF7, BW 125 kHz,
  antenna gains 0 dBi, receiver noise figure 6 dB.
"""
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.config import BASE_DIR, get_logger

logger = get_logger(__name__)

PTX_NODE_DBM = 7.0               # daya TX node pengirim (firmware node_dummy, TXP)
F_MHZ = 868.0
BW_HZ = 125e3
GT_DBI = GR_DBI = 0.0
NOISE_FIG_DB = 6.0
SNR_LIMIT_SF7_DB = -7.5          # demodulation limit, SX126x datasheet value for SF7
NOISE_FLOOR = -174 + 10 * np.log10(BW_HZ) + NOISE_FIG_DB      # dBm
SENSITIVITY = NOISE_FLOOR + SNR_LIMIT_SF7_DB                   # dBm
REP = BASE_DIR / "reports"


def fspl_db(d_m):
    return 20 * np.log10(d_m / 1000.0) + 20 * np.log10(F_MHZ) + 32.44


def run(args=None):
    ptx = PTX_NODE_DBM
    s = pd.read_csv(REP / "measurement_summary.csv")
    s = s[s.condition != "SIM"].copy()
    s["fspl_db"] = fspl_db(s.distance_m)
    s["rssi_theory_fs"] = ptx + GT_DBI + GR_DBI - s.fspl_db
    s["snr_theory_fs"] = s.rssi_theory_fs - NOISE_FLOOR
    s["rssi_gap_db"] = s.rssi_mean - s.rssi_theory_fs          # measured - theory
    s["extra_loss_db"] = -s.rssi_gap_db
    s["above_sensitivity_db"] = s.rssi_mean - SENSITIVITY

    # log-distance fit on measured means: RSSI = A - 10 n log10(d)
    fits = {}
    for c in ("LOS", "NLOS"):
        x = s[s.condition == c]
        slope, icpt = np.polyfit(10 * np.log10(x.distance_m), x.rssi_mean, 1)
        fits[c] = (-slope, icpt)
    cols = ["condition", "distance_m", "rssi_mean", "rssi_theory_fs", "rssi_gap_db",
            "snr_mean", "snr_theory_fs", "above_sensitivity_db"]
    out = s[cols].round(1)
    out.to_csv(REP / "theory_reference.csv", index=False)

    md = ["# Acuan teori vs pengukuran\n",
          f"Asumsi: Ptx={ptx:g} dBm, f={F_MHZ:g} MHz, SF7, BW={BW_HZ/1e3:g} kHz, "
          f"antena {GT_DBI:g}/{GR_DBI:g} dBi, NF={NOISE_FIG_DB:g} dB.\n",
          "- FSPL = 20log10(d_km) + 20log10(f_MHz) + 32,44",
          "- RSSI teori = Ptx + Gt + Gr - FSPL",
          f"- Noise floor = -174 + 10log10(BW) + NF = {NOISE_FLOOR:.1f} dBm",
          f"- Sensitivitas SF7 = noise floor + ({SNR_LIMIT_SF7_DB}) = {SENSITIVITY:.1f} dBm",
          "- SNR teori = RSSI - noise floor\n",
          "| Kondisi | d (m) | RSSI ukur | RSSI teori (FS) | Selisih (dB) | "
          "SNR ukur | SNR teori | di atas sensitivitas (dB) |", "|---|---|---|---|---|---|---|---|"]
    for _, r in out.iterrows():
        md.append(f"| {r.condition} | {int(r.distance_m)} | {r.rssi_mean} | {r.rssi_theory_fs} | "
                  f"{r.rssi_gap_db} | {r.snr_mean} | {r.snr_theory_fs} | {r.above_sensitivity_db} |")
    md += ["", "## Eksponen path loss hasil fit data ukur (log-distance)", ""]
    for c, (n, a) in fits.items():
        md.append(f"- {c}: n = {n:.2f} (hanya {len(s[s.condition == c])} titik; indikatif saja)")
    md += ["", "## Cara membaca selisih",
           "- Ukur jauh di bawah teori ruang bebas (selisih negatif) itu wajar: antena rendah dan "
           "dekat tanah (pantulan/two-ray), vegetasi padi, rugi kabel/konektor, gain antena "
           "sebenarnya, dan polarisasi. Selisih ini yang dibahas, bukan disamakan.",
           "- NLOS dengan dinding beton menambah redaman puluhan dB; RSSI mendekati batas "
           "sensitivitas sehingga hampir tidak turun lagi terhadap jarak.",
           "- SNR pada chip dilaporkan terbatas (kira-kira maks. 12-13 dB), jadi SNR teori yang "
           "lebih besar dari itu tidak akan pernah terbaca.",
           "- Hanya satu sesi per jarak: ketidaksesuaian monoton (mis. LOS 150 m > 100 m) "
           "adalah variasi sesi, bukan hukum propagasi."]
    (REP / "theory_reference.md").write_text("\n".join(md) + "\n")

    fig, ax = plt.subplots(figsize=(7, 4.2))
    d = np.linspace(40, 210, 100)
    ax.plot(d, ptx + GT_DBI + GR_DBI - fspl_db(d), "k--", label="Teori ruang bebas")
    ax.axhline(SENSITIVITY, color="gray", ls=":", label=f"Sensitivitas SF7 ({SENSITIVITY:.0f} dBm)")
    for c, col in (("LOS", "#1f77b4"), ("NLOS", "#d62728")):
        x = s[s.condition == c]
        ax.errorbar(x.distance_m, x.rssi_mean, yerr=x.rssi_std, fmt="o-", color=col,
                    capsize=4, label=f"Ukur {c}")
    ax.set_xlabel("Jarak (m)"); ax.set_ylabel("RSSI (dBm)"); ax.legend(fontsize=8)
    ax.grid(alpha=.3, ls=":")
    fig.tight_layout(); fig.savefig(REP / "figures" / "theory_vs_measured.png", dpi=200)
    logger.info("Theory reference written to %s", REP)
