"""Manual-calculation validation of the Decision Tree + relay logic.

Re-computes by hand (plain Python/numpy, no model.predict) every step the
pipeline performs and checks it against the real model:
  1. raw window -> 10 features -> z-score scaling -> walk the tree node by node
  2. manual walk on the WHOLE test split vs model.predict (must be 100% equal)
  3. Gini impurity + information gain of the root split
  4. accuracy / precision / recall / F1 from the confusion matrix
  5. hysteresis (RelayActivation) step-by-step trace

Outputs -> reports/manual_validation/ (markdown + CSV, thesis-ready).
"""

import os

import joblib
import numpy as np
import pandas as pd

from src.config import MODELS_DIR, get_logger
from src.decision.relay_activation import RELAY_ON_LABELS, RelayActivation
from src.preprocessing.scaling import FEATURES

logger = get_logger(__name__)

OUT_DIR = os.path.join("reports", "manual_validation")
TEST_CSV = os.path.join("data", "processed", "test.csv")
ORDER = ["Excellent", "Good", "Fair", "Weak", "Poor"]


def _walk(tree, x_scaled):
    """Manual tree traversal. Returns (path, leaf_class_counts)."""
    t = tree.tree_
    x = np.asarray(x_scaled, dtype=np.float32)  # sklearn compares in float32
    node, path = 0, []
    while t.children_left[node] != -1:
        f, thr = t.feature[node], np.float32(t.threshold[node])
        left = x[f] <= thr
        path.append((node, FEATURES[f], float(thr), float(x[f]), bool(left)))
        node = t.children_left[node] if left else t.children_right[node]
    counts = t.value[node][0]
    return path, node, counts / counts.sum()


def _gini(p):
    return 1.0 - float(np.sum(np.square(p)))


def run(args=None):
    os.makedirs(OUT_DIR, exist_ok=True)
    model = joblib.load(os.path.join(MODELS_DIR, "decision_tree.pkl"))
    scaler = joblib.load(os.path.join(MODELS_DIR, "scaler.pkl"))
    classes = list(model.classes_)
    test = pd.read_csv(TEST_CSV)
    X_scaled = test[FEATURES].to_numpy()
    y_true = test["label"].to_numpy()
    md = ["# Validasi Perhitungan Manual\n"]

    # ── 1. Worked examples: raw window -> features -> scaling -> tree ──
    raw = scaler.inverse_transform(X_scaled)
    pred_model = model.predict(X_scaled)
    md.append("## 1. Contoh perhitungan manual per sampel\n")
    md.append("Langkah: (a) hitung delta, (b) z-score `z=(x-mean)/std` dengan "
              "mean/std dari data latih, (c) telusuri pohon node demi node.\n")
    rows, rng = [], np.random.default_rng(7)
    for cls in ORDER:
        idx = np.where(y_true == cls)[0]
        i = int(rng.choice(idx[pred_model[idx] == cls]))
        r2, r1, r0, s2, s1, s0 = np.round(raw[i][:6]).astype(int)
        d_r1, d_r2, d_s1, d_s2 = r1 - r2, r0 - r1, s1 - s2, s0 - s1
        feats = np.array([r2, r1, r0, s2, s1, s0, d_r1, d_r2, d_s1, d_s2], float)
        z = (feats - scaler.mean_) / scaler.scale_
        path, leaf, p = _walk(model, z)
        manual = classes[int(np.argmax(p))]
        ok = manual == model.predict(z.reshape(1, -1))[0]
        md.append(f"### Sampel {cls} (baris test #{i})\n")
        md.append(f"- Window RSSI (t-2,t-1,t0) = {r2}, {r1}, {r0} dBm; "
                  f"SNR = {s2}, {s1}, {s0} dB")
        md.append(f"- delta_rssi_1 = {r1} - ({r2}) = {d_r1}; delta_rssi_2 = {r0} - ({r1}) = {d_r2}; "
                  f"delta_snr_1 = {s1} - ({s2}) = {d_s1}; delta_snr_2 = {s0} - ({s1}) = {d_s2}")
        md.append("- Z-score: " + "; ".join(
            f"{n}=({v:g}-({m:.2f}))/{sd:.2f}={zz:.3f}"
            for n, v, m, sd, zz in zip(FEATURES, feats, scaler.mean_, scaler.scale_, z)))
        md.append("- Penelusuran pohon:")
        for n, f, thr, val, left in path:
            md.append(f"  - node {n}: `{f}` = {val:.3f} {'<=' if left else '>'} {thr:.3f} -> "
                      f"{'kiri' if left else 'kanan'}")
        md.append(f"- Daun node {leaf}, proporsi kelas = " + ", ".join(
            f"{c}: {pp:.3f}" for c, pp in zip(classes, p)) +
            f" -> prediksi manual **{manual}**; model.predict = **{pred_model[i]}**; "
            f"label sebenarnya **{cls}**; cocok: {'YA' if ok else 'TIDAK'}\n")
        rows.append({"sample": i, "true_label": cls, "rssi_t2": r2, "rssi_t1": r1,
                     "rssi_t0": r0, "snr_t2": s2, "snr_t1": s1, "snr_t0": s0,
                     "delta_rssi_1": d_r1, "delta_rssi_2": d_r2,
                     "delta_snr_1": d_s1, "delta_snr_2": d_s2,
                     "tree_depth_used": len(path), "leaf_node": leaf,
                     "manual_prediction": manual, "model_prediction": pred_model[i],
                     "match": int(ok)})
    pd.DataFrame(rows).to_csv(os.path.join(OUT_DIR, "manual_samples.csv"), index=False)

    # ── 2. Whole test split: manual walk vs model.predict ──
    manual_all = np.array([classes[int(np.argmax(_walk(model, x)[2]))] for x in X_scaled])
    agree = int((manual_all == pred_model).sum())
    md.append("## 2. Kecocokan penelusuran manual vs model.predict (seluruh data uji)\n")
    md.append(f"Cocok **{agree}/{len(X_scaled)}** sampel "
              f"({100 * agree / len(X_scaled):.2f}%).\n")

    # ── 3. Gini + information gain at the root ──
    t = model.tree_
    n = t.n_node_samples
    val = t.value[:, 0, :]
    prob = val / val.sum(axis=1, keepdims=True)
    l, r = t.children_left[0], t.children_right[0]
    g0, gl, gr = _gini(prob[0]), _gini(prob[l]), _gini(prob[r])
    wg = (n[l] * gl + n[r] * gr) / n[0]
    md.append("## 3. Gini impurity & information gain pada root\n")
    md.append(f"- Root: split `{FEATURES[t.feature[0]]}` <= {t.threshold[0]:.4f} "
              f"(z-score), N={n[0]}")
    md.append(f"- Gini root = 1 - sum(p^2) = {g0:.4f} (sklearn: {t.impurity[0]:.4f})")
    md.append(f"- Anak kiri N={n[l]}: Gini = {gl:.4f}; anak kanan N={n[r]}: Gini = {gr:.4f}")
    md.append(f"- Gini tertimbang = ({n[l]}x{gl:.4f} + {n[r]}x{gr:.4f}) / {n[0]} = {wg:.4f}")
    md.append(f"- Information gain = {g0:.4f} - {wg:.4f} = **{g0 - wg:.4f}**\n")

    # ── 4. Metrics from the confusion matrix, by hand ──
    cm = pd.crosstab(pd.Series(y_true, name="true"), pd.Series(pred_model, name="pred")) \
        .reindex(index=ORDER, columns=ORDER, fill_value=0)
    cm.to_csv(os.path.join(OUT_DIR, "manual_confusion.csv"))
    N = int(cm.values.sum())
    md.append("## 4. Metrik dari confusion matrix (baris=aktual, kolom=prediksi)\n")
    md.append("| aktual \\ prediksi | " + " | ".join(ORDER) + " |")
    md.append("|---" * (len(ORDER) + 1) + "|")
    for c in ORDER:
        md.append(f"| {c} | " + " | ".join(str(int(v)) for v in cm.loc[c]) + " |")
    md.append("")
    tot = int(np.trace(cm.values))
    md.append(f"- Akurasi = sum diagonal / N = {tot} / {N} = **{tot / N:.4f}**\n")
    mrows = []
    for c in ORDER:
        tp = int(cm.loc[c, c]); fp = int(cm[c].sum() - tp); fn = int(cm.loc[c].sum() - tp)
        pr, rc = tp / (tp + fp), tp / (tp + fn)
        f1 = 2 * pr * rc / (pr + rc)
        md.append(f"- {c}: TP={tp}, FP={fp}, FN={fn}; Precision={tp}/{tp + fp}={pr:.3f}; "
                  f"Recall={tp}/{tp + fn}={rc:.3f}; F1=2PR/(P+R)={f1:.3f}")
        mrows.append({"class": c, "TP": tp, "FP": fp, "FN": fn, "support": tp + fn,
                      "precision": round(pr, 4), "recall": round(rc, 4), "f1": round(f1, 4)})
    m = pd.DataFrame(mrows)
    macro = m[["precision", "recall", "f1"]].mean()
    md.append(f"- Rata-rata makro: P={macro.precision:.3f}, R={macro.recall:.3f}, "
              f"F1={macro.f1:.3f}\n")
    m.to_csv(os.path.join(OUT_DIR, "manual_metrics.csv"), index=False)
    from sklearn.metrics import accuracy_score, f1_score
    md.append(f"Pembanding sklearn: akurasi={accuracy_score(y_true, pred_model):.4f}, "
              f"F1 makro={f1_score(y_true, pred_model, average='macro'):.4f}\n")

    # ── 5. Hysteresis, step by step ──
    seq = ["Fair", "Weak", "Poor", "Weak", "Weak", "Good", "Weak", "Weak", "Poor",
           "Poor", "Good", "Fair", "Good"]
    md.append("## 5. Hysteresis (H=2): jejak manual vs RelayActivation\n")
    md.append("Aturan: relay berganti status hanya setelah **2 prediksi berturut-turut "
              "dengan label yang sama** pada arah baru (Weak/Poor = ON).\n")
    md.append("| t | prediksi | arah | streak | relay manual | relay kode | cocok |")
    md.append("|---|---|---|---|---|---|---|")
    ra, on, s_lab, s_cnt, hrows = RelayActivation(hysteresis=2), False, None, 0, []
    for k, lab in enumerate(seq, 1):
        wants = lab in RELAY_ON_LABELS
        if wants == on:
            s_lab, s_cnt = None, 0
        else:
            s_cnt = s_cnt + 1 if lab == s_lab else 1
            s_lab = lab
            if s_cnt >= 2:
                on, s_lab, s_cnt = wants, None, 0
        code = ra.decide(lab)
        md.append(f"| {k} | {lab} | {'ON' if wants else 'OFF'} | {s_cnt} | "
                  f"{'ON' if on else 'OFF'} | {'ON' if code else 'OFF'} | "
                  f"{'YA' if on == code else 'TIDAK'} |")
        hrows.append({"t": k, "prediction": lab, "wants_on": int(wants),
                      "streak": s_cnt, "relay_manual": int(on), "relay_code": int(code)})
    pd.DataFrame(hrows).to_csv(os.path.join(OUT_DIR, "manual_hysteresis.csv"), index=False)

    with open(os.path.join(OUT_DIR, "manual_validation.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    logger.info("Manual validation: %d/%d tree walks match; report in %s",
                agree, len(X_scaled), OUT_DIR)
