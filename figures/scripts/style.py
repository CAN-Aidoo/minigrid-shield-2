"""Shared figure style for minigrid-shield-2 (figure-designer rules: Okabe-Ito palette, 7-9 pt, vector PDF).

Every figure script reads only analysis/tables/ (and results/ where stated) and writes figures/<name>.pdf and .png.
Colour follows the entity (arm), never its rank; markers differ so the figures read in grayscale.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TAB = os.path.join(ROOT, "analysis", "tables")
OUT = os.path.join(ROOT, "figures")

# Okabe-Ito
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "vermilion": "#D55E00", "purple": "#CC79A7", "grey": "#999999"}

# entity -> (colour, marker, label); the same arm has the same look in every figure
ARM = {
    "LF|none": (OI["black"], "s", "load-following (LF)"),
    "SAC|none": (OI["sky"], "v", "SAC, unshielded"),
    "SAC|roll_W(d+1)_0.10": (OI["orange"], "^", "SAC + rollout shield"),
    "SAC|cert_aci_0.10": (OI["blue"], "o", "SAC + certificate"),
    "MPC|cert_aci_0.10": (OI["green"], "D", "CE-MPC + certificate"),
    "F|none": (OI["grey"], "x", "fallback F (generator on)"),
}
KAPPA_ORDER = [1.2, 1.0, 0.8, 0.4]
SITE = {"S06": OI["vermilion"], "S08": OI["purple"], "S12": OI["yellow"], "S15": OI["sky"]}

COL_W = 3.5     # IEEE single column, inches
DBL_W = 7.16

ATTRIB = "Data: Renewvia mini-grid telemetry (CC BY-SA 4.0), simulated plant."


def setup():
    plt.rcParams.update({
        "font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 7.5, "legend.fontsize": 6.5,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "lines.linewidth": 1.0, "axes.linewidth": 0.8,
        "pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "serif",
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
    })


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".pdf"))
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=300)
    plt.close(fig)
    print("wrote", os.path.join(OUT, name + ".pdf"))


def kappa_label(k):
    """Tick label for a kappa cell: the value, and the kappa_low tag for the cell below 0.8."""
    return f"{k:.1f}\n" + r"($\kappa_{\mathrm{low}}$)" if k < 0.8 - 1e-9 else f"{k:.1f}"
