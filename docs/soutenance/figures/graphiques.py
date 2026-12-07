"""Graphiques du support de soutenance (version 2), relus dans models/metrics.json.

Lancer depuis la racine du dépôt : python docs/soutenance/figures/graphiques.py
"""
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

ICI = Path(__file__).resolve().parent
M = json.loads((ICI.parents[2] / "models" / "metrics.json").read_text(encoding="utf-8"))

# couleurs du modèle de présentation (docs/soutenance/soutenance.tex)
SARCELLE, ORANGE, VIOLET, DOUX, TEXTE = "#16877A", "#BF5A14", "#5B5F9E", "#6B7680", "#1F2A33"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "text.color": TEXTE, "axes.labelcolor": TEXTE,
    "xtick.color": TEXTE, "ytick.color": TEXTE, "axes.edgecolor": "#B8C2C9",
    "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})


def virgule(decimales):
    return FuncFormatter(lambda v, _: f"{v:.{decimales}f}".replace(".", ","))


def trois(v):
    """Arrondi au demi supérieur, comme dans le rapport (0,7895 -> 0,790)."""
    return str(Decimal(str(v)).quantize(Decimal("0.001"), ROUND_HALF_UP)).replace(".", ",")


def pourcent(v):
    return f"{v * 100:.1f}".replace(".", ",") + " %"


# 1. F1 par catégorie (jeu de test)
classes = sorted(M["par_classe"].items(), key=lambda kv: kv[1]["f1-score"])
fig, ax = plt.subplots(figsize=(4.3, 2.45))
noms = [c for c, _ in classes]
f1 = [v["f1-score"] for _, v in classes]
couleurs = [ORANGE if v < 0.85 else SARCELLE for v in f1]
barres = ax.barh(noms, f1, color=couleurs, height=0.64)
for b, v in zip(barres, f1, strict=True):
    ax.text(v + 0.003, b.get_y() + b.get_height() / 2, trois(v), va="center", fontsize=6.8,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.4})
ax.axvline(M["seuil_f1"], color=TEXTE, linestyle=(0, (3, 2)), linewidth=0.8)
ax.text(M["seuil_f1"] + 0.002, len(noms) - 0.35, "cible 0,85", fontsize=6.5, color=TEXTE)
ax.set_xlim(0.70, 0.95)
ax.set_xlabel("F1 par catégorie, sur 9 568 tickets de test")
ax.xaxis.set_major_formatter(virgule(2))
ax.tick_params(axis="y", length=0)
fig.tight_layout(pad=0.3)
fig.savefig(ICI / "f1_categories.pdf", bbox_inches="tight", pad_inches=0.03)

# 2. Les 6 configurations comparées sur la validation
NOMS = {"logreg": "Rég. logistique", "svc": "LinearSVC", "cnb": "ComplementNB"}
retenue = M["experience_retenue"]
fig, ax = plt.subplots(figsize=(4.3, 2.55))
ax.axvspan(0.70, 0.90, ymin=0, ymax=1, color=SARCELLE, alpha=0.07, lw=0)
ax.axhline(0.90, color=DOUX, linestyle=(0, (3, 2)), linewidth=0.7)
ax.axvline(0.70, color=DOUX, linestyle=(0, (3, 2)), linewidth=0.7)
for e in M["experiences"]:
    choisie = (e["classifieur"], e["ngram_max"], e["C"]) == (retenue["classifieur"], retenue["ngram_max"], retenue["C"])
    nom = f"{NOMS[e['classifieur']]} C=" + f"{float(e['C']):g}".replace(".", ",")
    if e["ngram_max"] == "1":
        nom += " (mots seuls)"
    ax.scatter(e["couverture"], e["precision_couverts"], s=70 if choisie else 32,
               color=ORANGE if choisie else VIOLET, zorder=3, edgecolor="white", linewidth=0.8)
    decalage = (6, -2, "left")
    if e["classifieur"] == "svc":
        decalage = (-6, -7, "right")
    elif e["ngram_max"] == "1" or float(e["C"]) == 10:
        decalage = (-6, 3, "right")
    elif choisie:
        decalage = (0, -13, "center")
    ax.annotate("C=4 : retenue" if choisie else nom, (e["couverture"], e["precision_couverts"]),
                xytext=decalage[:2], textcoords="offset points", ha=decalage[2], fontsize=6.3,
                color=ORANGE if choisie else TEXTE, fontweight="bold" if choisie else "normal")
ax.text(0.893, 0.973, "objectifs du cadrage atteints", fontsize=6, color=SARCELLE, ha="right", va="top")
ax.set_xlim(0.35, 0.90)
ax.set_ylim(0.915, 0.975)
ax.set_xlabel("Tickets traités sans humain (couverture)")
ax.set_ylabel("Justesse sur ces tickets")
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v * 100:.0f} %"))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v * 100:.0f} %"))
fig.tight_layout(pad=0.3)
fig.savefig(ICI / "configurations.pdf", bbox_inches="tight", pad_inches=0.03)

# 3. Calibration : ce que vaut un score
cal = M["calibration"]
fig, ax = plt.subplots(figsize=(4.3, 2.55))  # même hauteur que les configurations, affichées à côté
x = range(len(cal))
etiquettes = [c["tranche"].replace("[", "").replace("]", "").replace(" ; ", "–").replace(".", ",") for c in cal]
ax.bar([i - 0.2 for i in x], [c["confiance_moyenne"] for c in cal], width=0.4, color="#C9D2D8", label="score annoncé")
ax.bar([i + 0.2 for i in x], [c["justesse"] for c in cal], width=0.4, color=SARCELLE, label="justesse réelle")
for i, c in enumerate(cal):
    ax.text(i + 0.2, c["justesse"] + 0.02, f"{c['justesse'] * 100:.0f} %", ha="center", fontsize=6.3, color=SARCELLE)
ax.axvline(1.5, color=ORANGE, linestyle=(0, (3, 2)), linewidth=0.9)
ax.text(1.56, 1.07, "seuil 0,60", fontsize=6.5, color=ORANGE)
ax.set_xticks(list(x), etiquettes)
ax.set_ylim(0, 1.15)
ax.set_xlabel("Tranche de score")
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v * 100:.0f} %"))
ax.legend(loc="upper left", frameon=False, fontsize=6.5)
fig.tight_layout(pad=0.3)
fig.savefig(ICI / "calibration.pdf", bbox_inches="tight", pad_inches=0.03)
print(f"F1 {pourcent(M['f1_macro'])}, couverture {pourcent(M['couverture'])}, précision {pourcent(M['precision_couverts'])}")
