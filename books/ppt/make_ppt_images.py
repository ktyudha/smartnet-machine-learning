"""Matplotlib diagrams for the presentation: RSSI category scale and relay mechanism."""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

OUT = sys.argv[1]
INK, NAVY, TEAL, ORANGE, RED, MUTED = "#1A1A1A", "#0B2545", "#1B998B", "#F28C28", "#C8553D", "#5B6B82"


def scale():
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    bands = [("Poor", -120, -108, "#9B2D20", "-8,5"), ("Weak", -108, -97, RED, "-3,1"),
             ("Fair", -97, -85, "#E9B44C", "-0,3"), ("Good", -85, -65, "#7FB77E", "3,1"),
             ("Excellent", -65, -50, TEAL, "9,7")]
    for n, lo, hi, c, snr in bands:
        ax.add_patch(Rectangle((lo, 0), hi - lo, 1, color=c, ec="white", lw=2))
        ax.text((lo + hi) / 2, 0.5, n, ha="center", va="center", fontsize=9.5, fontweight="bold",
                color=INK if n == "Fair" else "white")
        ax.text((lo + hi) / 2, -0.22, f"SNR ≈ {snr}", ha="center", va="center", fontsize=7.5, color=INK)
    for v in (-108, -97, -85, -65):
        ax.text(v, 1.12, str(v).replace("-", "−"), ha="center", va="bottom", fontsize=8.5, color=NAVY,
                fontweight="bold")
    ax.annotate("", xy=(-120, -0.62), xytext=(-97, -0.62), arrowprops=dict(arrowstyle="-", color=ORANGE, lw=3))
    ax.text(-108.5, -0.82, "relay ON", ha="center", va="top", fontsize=9, color="#B3601A", fontweight="bold")
    ax.annotate("", xy=(-97, -0.62), xytext=(-50, -0.62), arrowprops=dict(arrowstyle="-", color=MUTED, lw=3))
    ax.text(-73.5, -0.82, "relay OFF", ha="center", va="top", fontsize=9, color=MUTED, fontweight="bold")
    ax.set_xlim(-121, -49); ax.set_ylim(-1.3, 1.6); ax.axis("off")
    ax.text(-121, 1.5, "RSSI (dBm)", fontsize=9, color=INK, va="top")
    fig.savefig(f"{OUT}/rssi_scale.png", dpi=250, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, label, sub, fc, tc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=fc))
    ax.text(x + w / 2, y + h * 0.62, label, ha="center", va="center", fontsize=13, fontweight="bold", color=tc)
    ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=8.5, color=tc)


def arrow(ax, a, b, color, ls="-", rad=0.0):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=color, lw=2.2, ls=ls,
                                                    connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


def relay():
    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.1); ax.axis("off")
    box(ax, 0.2, 2.35, 2.0, 1.2, "Node", "kirim data sensor", NAVY, "white")
    box(ax, 7.8, 2.35, 2.0, 1.2, "Gateway", "baca RSSI/SNR", NAVY, "white")
    box(ax, 4.0, 0.2, 2.0, 1.1, "Relay", "forward bila ON", ORANGE, INK)
    arrow(ax, (2.25, 2.95), (7.75, 2.95), TEAL)
    ax.text(5.0, 3.12, "link langsung: selalu dibaca gateway", ha="center", fontsize=10, color=TEAL,
            fontweight="bold")
    arrow(ax, (1.2, 2.3), (4.0, 1.0), MUTED, "--")
    ax.text(1.55, 1.25, "relay mendengar", fontsize=9, color=MUTED, rotation=0, ha="center")
    arrow(ax, (6.0, 1.0), (8.4, 2.3), ORANGE, "--")
    ax.text(5.6, 1.95, "diteruskan hanya saat relay ON", fontsize=9, color="#B3601A", ha="center",
            fontweight="bold")
    arrow(ax, (9.2, 2.3), (6.05, 0.55), RED, "-", rad=-0.25)
    ax.text(9.35, 0.55, "RELAY_ON /\nRELAY_OFF", fontsize=9.5, color=RED, ha="center", fontweight="bold")
    ax.text(5.0, 3.85, "Model → kategori  →  hysteresis (2 prediksi sama)  →  perintah relay",
            ha="center", fontsize=10.5, color=NAVY, fontweight="bold")
    fig.savefig(f"{OUT}/relay_mechanism.png", dpi=250, bbox_inches="tight", facecolor="white")
    plt.close(fig)


scale()
relay()
