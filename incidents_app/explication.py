"""Explication d'une prédiction (semaine 11) : la décomposition exacte d'un modèle linéaire.

Pour TF-IDF + régression logistique, la marge de la classe prédite vaut exactement
  intercept + somme(poids_tfidf(terme) × coefficient(terme)).
C'est ce que calcule shap.LinearExplainer avec un fond nul, sans la dépendance.
Le vectoriseur produit unigrammes et bigrammes : un même mot apparaît dans plusieurs
traits. Pour ne pas montrer trois « preuves » qui n'en font qu'une, l'affichage garde
les unigrammes et donne à part la part portée par les bigrammes.
"""

from __future__ import annotations

from typing import Any

import numpy as np


def expliquer(texte: str, modele: Any, n: int = 8) -> dict[str, Any]:
    tfidf, clf = modele.named_steps["tfidf"], modele.named_steps["clf"]
    if not hasattr(clf, "coef_"):
        raise ValueError("explication exacte réservée aux modèles linéaires")
    x = tfidf.transform([texte])
    idx = int(np.argmax(clf.predict_proba(x)[0]))
    noms = tfidf.get_feature_names_out()
    coefs = clf.coef_[idx]
    contributions = {str(noms[j]): float(v * coefs[j]) for j, v in zip(x.indices, x.data)}
    base = float(clf.intercept_[idx])
    marge = float(clf.decision_function(x)[0][idx])
    unigrammes = sorted(
        ((t, c) for t, c in contributions.items() if " " not in t), key=lambda tc: abs(tc[1]), reverse=True
    )
    return {
        "categorie": str(clf.classes_[idx]),
        "base": round(base, 4),
        "marge": round(marge, 4),
        "contributions": [{"terme": t, "contribution": round(c, 4)} for t, c in unigrammes[:n]],
        "part_bigrammes": round(sum(c for t, c in contributions.items() if " " in t), 4),
        "termes_connus": len(contributions),
        # additivité : base + somme des contributions = marge, à l'arrondi machine près
        "ecart_additivite": abs(base + sum(contributions.values()) - marge),
    }
