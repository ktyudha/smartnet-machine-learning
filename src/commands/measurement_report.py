"""Detailed measurement tables + figures from the gateway prediction logs.

Reads logs/predictions-*.csv (field runs recorded by the live gateway) and
data/raw/dataset_rssi_snr.csv (synthetic training set), writes:
  reports/measurement_summary.csv, reports/measurement_runs.csv
  reports/figures/meas_*.png
Run -> condition mapping (ASSUMPTION, from file names):
  predictions-{50,100,150}[...].csv      -> NLOS
  predictions-los-{50,100,150}.csv       -> LOS
  predictions-sim-200m.csv               -> ignored (synthetic, not a measurement)
The 200 m measurements sit at the END of predictions-150.csv (NLOS) and
predictions-los-150.csv (LOS); SPLITS gives the start time of that segment
(boundary confirmed by the author from the recording session).
"""

import glob
import os
import re

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.config import BASE_DIR, get_logger

logger = get_logger(__name__)

LOGS = BASE_DIR / "logs"
REPORTS = BASE_DIR / "reports"
FIG = REPORTS / "figures"
COLS = ["timestamp", "node", "rssi_t2", "rssi_t1", "rssi_t0", "snr_t2", "snr_t1",
        "snr_t0", "prediction", "relay_on", "changed"]
ORDER = ["Excellent", "Good", "Fair", "Weak", "Poor"]
QCOL = {"Excellent": "#2a9d8f", "Good": "#8ab17d", "Fair": "#e9c46a",
        "Weak": "#f4a261", "Poor": "#e76f51"}
CCOL = {"LOS": "#1f77b4", "NLOS": "#d62728"}
# RSSI tier cuts used to build the training labels (generate_dataset.py)
CUTS = [-65, -85, -97, -108]
SPLITS = {"predictions-150.csv": "2026-11-28T14:51:04",
          "predictions-los-150.csv": "2026-11-28T15:09:41"}


def _load_runs():
    runs = []
    for path in sorted(glob.glob(str(LOGS / "predictions-*.csv"))):
        name = os.path.basename(path)
        m = re.match(r"predictions-(los-)?(50|100|150)(?:-\d+)?\.csv$", name)
        if not m:
            continue
        else:
            cond, dist = ("LOS" if m.group(1) else "NLOS"), int(m.group(2))
        df = pd.read_csv(path)
        if "timestamp" not in df.columns:           # some logs have no header
            df = pd.read_csv(path, header=None, names=COLS)
        df["timestamp"] = pd.to_datetime(df["timestamp"], format="mixed")
        if name in SPLITS:
            cut = pd.Timestamp(SPLITS[name])
            runs.append((name, cond, dist, df[df.timestamp < cut].copy()))
            runs.append((name, cond, 200, df[df.timestamp >= cut].copy()))
        else:
            runs.append((name, cond, dist, df))
    return runs


def _stats(df):
    span = (df.timestamp.max() - df.timestamp.min()).total_seconds() + 1
    pred = df.prediction.value_counts()
    return {
        "n": len(df), "duration_s": int(span),
        # sender emits ~1 pkt/s, so n/duration is only a PROXY for delivery ratio
        "rx_rate_pct_est": round(100 * len(df) / span, 1),
        "rssi_mean": round(df.rssi_t0.mean(), 1), "rssi_std": round(df.rssi_t0.std(), 1),
        "rssi_min": int(df.rssi_t0.min()), "rssi_median": float(df.rssi_t0.median()),
        "rssi_max": int(df.rssi_t0.max()),
        "snr_mean": round(df.snr_t0.mean(), 1), "snr_std": round(df.snr_t0.std(), 1),
        "snr_min": int(df.snr_t0.min()), "snr_max": int(df.snr_t0.max()),
        **{f"pct_{c}": round(100 * pred.get(c, 0) / len(df), 1) for c in ORDER},
        "relay_on_pct": round(100 * df.relay_on.mean(), 1),
        "relay_flips": int(df.changed.sum()),
    }


def run(args=None):
    FIG.mkdir(parents=True, exist_ok=True)
    runs = _load_runs()
    per_run = pd.DataFrame([{"file": n, "condition": c, "distance_m": d, **_stats(df)}
                            for n, c, d, df in runs])
    per_run.to_csv(REPORTS / "measurement_runs.csv", index=False)

    pooled = []
    for (c, d), grp in sorted(((k, v) for k, v in
                               {(c, d): [] for _, c, d, _ in runs}.items()),
                              key=lambda x: (x[0][0], x[0][1])):
        sel = [x[3] for x in runs if x[1] == c and x[2] == d]
        st = _stats(pd.concat(sel))
        # pooled runs: sum each run's own duration (gaps between runs excluded)
        dur = sum(_stats(x)["duration_s"] for x in sel)
        st["duration_s"], st["rx_rate_pct_est"] = dur, round(100 * st["n"] / dur, 1)
        pooled.append({"condition": c, "distance_m": d, "runs": len(sel), **st})
    summary = pd.DataFrame(pooled)
    summary.to_csv(REPORTS / "measurement_summary.csv", index=False)

    data = {(c, d): pd.concat([x[3] for x in runs if x[1] == c and x[2] == d])
            for c, d in {(x[1], x[2]) for x in runs}}
    keys = sorted(data, key=lambda k: (k[0], k[1]))

    _fig_vs_distance(summary, "rssi", "RSSI (dBm)", "meas_rssi_vs_distance.png", cuts=True)
    _fig_vs_distance(summary, "snr", "SNR (dB)", "meas_snr_vs_distance.png")
    _fig_box(data, keys)
    _fig_timeseries(runs)
    _fig_labels(summary)

    _fig_dataset()
    logger.info("Measurement report: %d runs -> %s", len(runs), REPORTS)


def _style(ax):
    ax.grid(alpha=.3, ls=":")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def _fig_vs_distance(summary, key, ylabel, fname, cuts=False):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for cond in ("LOS", "NLOS"):
        s = summary[summary.condition == cond].sort_values("distance_m")
        if s.empty:
            continue
        if cond == "SIM":
            ax.errorbar(s.distance_m, s[f"{key}_mean"], yerr=s[f"{key}_std"], fmt="s",
                        mfc="white", color="gray", capsize=4,
                        label="NLOS 200 m (simulasi, sintetis)")
        else:
            ax.errorbar(s.distance_m, s[f"{key}_mean"], yerr=s[f"{key}_std"], fmt="o-",
                        color=CCOL[cond], capsize=4, label=cond)
    if cuts:
        for c in CUTS:
            ax.axhline(c, color="k", lw=.6, ls="--", alpha=.4)
            ax.text(205, c, f"{c}", fontsize=7, va="center")
    ax.set_xlabel("Jarak node-gateway (m)"); ax.set_ylabel(ylabel)
    ax.set_xticks([50, 100, 150, 200]); ax.legend(fontsize=8); _style(ax)
    fig.tight_layout(); fig.savefig(FIG / fname, dpi=200); plt.close(fig)


def _fig_box(data, keys):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.2))
    for ax, col, yl in ((axs[0], "rssi_t0", "RSSI (dBm)"), (axs[1], "snr_t0", "SNR (dB)")):
        ks = [k for k in keys if k[0] != "SIM"]
        bp = ax.boxplot([data[k][col] for k in ks], patch_artist=True, showfliers=True,
                        flierprops=dict(markersize=2))
        for patch, k in zip(bp["boxes"], ks):
            patch.set_facecolor(CCOL[k[0]]); patch.set_alpha(.55)
        ax.set_xticklabels([f"{k[0]}\n{k[1]} m" for k in ks], fontsize=8)
        ax.set_ylabel(yl); _style(ax)
    fig.tight_layout(); fig.savefig(FIG / "meas_boxplot.png", dpi=200); plt.close(fig)


def _fig_timeseries(runs):
    sel = {}
    for n, c, d, df in runs:
        if c in ("LOS", "NLOS") and (c, d) not in sel and len(df) >= 5 and (d == 200 or len(df) > 50):
            sel[(c, d)] = df
    fig, axs = plt.subplots(2, 4, figsize=(15, 6), sharey=True)
    for i, c in enumerate(("LOS", "NLOS")):
        for j, d in enumerate((50, 100, 150, 200)):
            ax, df = axs[i, j], sel.get((c, d))
            if df is None:
                ax.axis("off"); continue
            t = (df.timestamp - df.timestamp.min()).dt.total_seconds()
            # break the line (and relay shading) across logging gaps > 5 s so
            # missing data is not drawn as if it were measured
            gap = t.diff().fillna(0).to_numpy() > 5
            ax.plot(t, df.rssi_t0.where(~gap), color=CCOL[c], lw=.9)
            on = df.relay_on.to_numpy().astype(bool) & ~gap
            ax.fill_between(t, -120, -20, where=on, color="orange", alpha=.2,
                            label="relay ON", step="post")
            ax.set_title(f"{c} {d} m (n={len(df)})", fontsize=9)
            ax.set_ylim(-120, -55); _style(ax)
            if j == 0: ax.set_ylabel("RSSI (dBm)")
            if i == 1: ax.set_xlabel("waktu (detik)")
            if i == 0 and j == 0: ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "meas_timeseries.png", dpi=200); plt.close(fig)


def _fig_labels(summary):
    s = summary.copy()
    s["lbl"] = s.condition + "\n" + s.distance_m.astype(str) + " m"
    fig, ax = plt.subplots(figsize=(9, 4.2))
    bottom = np.zeros(len(s))
    for c in ORDER:
        ax.bar(s.lbl, s[f"pct_{c}"], bottom=bottom, color=QCOL[c], label=c)
        bottom += s[f"pct_{c}"].to_numpy()
    ax.set_ylabel("Proporsi prediksi (%)"); ax.legend(ncol=5, fontsize=8, loc="upper center",
                                                      bbox_to_anchor=(.5, 1.12))
    ax.tick_params(axis="x", labelsize=8); _style(ax)
    fig.tight_layout(); fig.savefig(FIG / "meas_label_distribution.png", dpi=200); plt.close(fig)


def _fig_rx_rate(summary):
    s = summary[summary.condition != "SIM"].copy()
    fig, ax = plt.subplots(figsize=(7, 4))
    w = 18
    for k, cond in enumerate(("LOS", "NLOS")):
        x = s[s.condition == cond]
        ax.bar(x.distance_m + (k - .5) * w, x.rx_rate_pct_est, w, color=CCOL[cond], label=cond)
    ax.set_xlabel("Jarak (m)"); ax.set_ylabel("Estimasi laju terima (%)")
    ax.set_xticks([50, 100, 150]); ax.legend(); _style(ax)
    fig.tight_layout(); fig.savefig(FIG / "meas_rx_rate.png", dpi=200); plt.close(fig)


def _fig_dataset():
    path = BASE_DIR / "data" / "raw" / "dataset_rssi_snr.csv"
    if not path.exists():
        return
    d = pd.read_csv(path)
    fig, axs = plt.subplots(1, 3, figsize=(13, 4))
    cnt = d.label.value_counts().reindex(ORDER)
    axs[0].bar(ORDER, cnt.values, color=[QCOL[c] for c in ORDER])
    for i, v in enumerate(cnt.values):
        axs[0].text(i, v, f"{v}\n({100 * v / len(d):.1f}%)", ha="center", va="bottom", fontsize=7)
    axs[0].set_title("Distribusi kelas (dataset sintetis)", fontsize=9)
    for ax, col, yl in ((axs[1], "rssi_t0", "RSSI t0 (dBm)"), (axs[2], "snr_t0", "SNR t0 (dB)")):
        bp = ax.boxplot([d[d.label == c][col] for c in ORDER], patch_artist=True,
                        flierprops=dict(markersize=2))
        for p, c in zip(bp["boxes"], ORDER):
            p.set_facecolor(QCOL[c])
        ax.set_xticklabels(ORDER, fontsize=8); ax.set_ylabel(yl)
    for ax in axs: _style(ax)
    fig.tight_layout(); fig.savefig(FIG / "meas_dataset_distribution.png", dpi=200); plt.close(fig)
