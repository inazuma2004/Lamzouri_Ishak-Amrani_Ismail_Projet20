"""Figures du compte rendu, tracées à partir des valeurs de docs/evaluation.md (jeu de test, 9 568 tickets).

Lancer depuis docs/rapport/figures : python graphiques.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

VIRGULE = FuncFormatter(lambda v, _: f"{v:.2f}".replace(".", ","))

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False})
BLEU, VERT, GRIS = "#3554D1", "#0E8F4E", "#5B6270"

# F1 par catégorie (C = 4)
categories = ["Purchase", "Storage", "Access", "HR Support", "Internal Project",
              "Hardware", "Miscellaneous", "Administrative rights"]
f1 = [0.919, 0.906, 0.897, 0.875, 0.869, 0.852, 0.836, 0.790]
tickets = [493, 555, 1425, 2183, 424, 2724, 1412, 352]

fig, ax = plt.subplots(figsize=(6.4, 3.0))
barres = ax.barh(categories[::-1], f1[::-1], color=BLEU, height=0.62)
for b, v, n in zip(barres, f1[::-1], tickets[::-1], strict=True):
    ax.text(v + 0.004, b.get_y() + b.get_height() / 2, f"{v:.3f}".replace(".", ",") + f"  ({n:,} tickets)".replace(",", " "),
            va="center", fontsize=8, color=GRIS, zorder=3,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5})
ax.axvline(0.85, color=VERT, linestyle="--", linewidth=1, zorder=1)
ax.text(0.851, 7.55, "cible F1 macro 0,85", color=VERT, fontsize=8)
ax.set_xlim(0.70, 1.0)
ax.set_xlabel("F1 sur le jeu de test")
ax.xaxis.set_major_formatter(VIRGULE)
fig.tight_layout()
fig.savefig("f1_categories.pdf")

# Calibration : score annoncé contre justesse réelle
tranches = ["0–0,4", "0,4–0,6", "0,6–0,7", "0,7–0,8", "0,8–0,9", "0,9–1"]
score = [0.34, 0.50, 0.65, 0.75, 0.85, 0.97]
justesse = [0.434, 0.642, 0.796, 0.866, 0.928, 0.988]
effectifs = [488, 1583, 847, 909, 1182, 4559]

fig, ax = plt.subplots(figsize=(6.4, 2.9))
x = range(len(tranches))
ax.bar([i - 0.19 for i in x], score, width=0.38, color=GRIS, label="score moyen annoncé")
ax.bar([i + 0.19 for i in x], justesse, width=0.38, color=BLEU, label="justesse réelle")
for i, (j, n) in enumerate(zip(justesse, effectifs, strict=True)):
    ax.text(i + 0.19, j + 0.02, f"{j:.0%}".replace("%", " %"), ha="center", fontsize=7.5, color=BLEU)
    ax.text(i, -0.17, f"{n:,} t.".replace(",", " "), ha="center", fontsize=7, color=GRIS)
ax.axvline(1.5, color=VERT, linestyle="--", linewidth=1)
ax.text(1.55, 1.02, "seuil d'abstention 0,60", color=VERT, fontsize=8)
ax.set_xticks(list(x), tranches)
ax.set_ylim(0, 1.12)
ax.set_xlabel("Tranche de score", labelpad=12)
ax.set_ylabel("Proportion")
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
ax.legend(loc="upper left", frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig("calibration.pdf")
print("ok")
