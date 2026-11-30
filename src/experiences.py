"""Suivi des expériences (semaine 7) : une grille de configurations enregistrée dans MLflow.

Usage :
  python src/experiences.py --csv data/all_tickets_processed_improved_v3.csv
  python -m mlflow ui --backend-store-uri sqlite:///models/mlflow.db   # pour explorer

Chaque run garde ses paramètres, sa graine, le nom du jeu et six mesures, dont deux qui
ne sont pas des scores (durée, vocabulaire) : à F1 égal, elles départagent.
Les configurations sont comparées sur un jeu de VALIDATION, pris dans la part d'entraînement.
Le jeu de test (les mêmes 20 % que train.py) n'intervient pas dans le choix : il ne sert qu'une
fois, à mesurer le modèle retenu (src/train.py puis src/evaluate.py). Régler sur le test le
rendrait optimiste.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import mlflow
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

from incidents_app.predict import SEUIL_ABSTENTION
from train import (  # type: ignore[import-not-found]  # lancé comme script
    GRAINE,
    RACINE,
    Configuration,
    EntreeData,
    _valider_df,
    charger_csv,
    construire_pipeline,
)

EXPERIENCE = "incidents-it"
ENTREPOT = RACINE / "models" / "mlflow.db"
METRIQUES = RACINE / "models" / "metrics.json"

GRILLE = [
    Configuration(),                                   # référence : (1,2), min_df=2, logreg C=1
    Configuration(ngram_max=1),
    Configuration(C=4.0),
    Configuration(C=10.0),
    Configuration(classifieur="svc", C=0.5),
    Configuration(classifieur="cnb", C=0.3),
]


PART_VALIDATION = 0.2  # de la part d'entraînement, soit 16 % du jeu complet
ECART_F1 = 0.01         # sous cet écart de F1, deux configurations sont jugées équivalentes


def decouper(df: pd.DataFrame) -> tuple[Any, Any, Any, Any]:
    """(x_apprentissage, x_validation, y_apprentissage, y_validation), sans toucher au test."""
    cols = EntreeData()
    df = _valider_df(df, cols=cols)
    y = df[cols.y_col].astype(str)
    # même découpage que train.py : le test mis à part ici est celui qui mesure le modèle final
    x_train, _, y_train, _ = train_test_split(df[cols.x_col], y, test_size=0.2,
                                              random_state=GRAINE, stratify=y)
    return train_test_split(x_train, y_train, test_size=PART_VALIDATION,
                            random_state=GRAINE, stratify=y_train)


def choisir(tableau: pd.DataFrame) -> pd.Series:
    """Règle fixée avant de regarder le test : seuils du cadrage tenus, F1 à moins de 0,01 du
    meilleur, puis la meilleure précision sur les tickets traités sans humain."""
    t = tableau.astype({"f1_macro": float, "couverture": float, "precision_couverts": float})
    admissibles = t[(t.couverture >= 0.70) & (t.precision_couverts >= 0.90)]
    proches = admissibles[admissibles.f1_macro >= admissibles.f1_macro.max() - ECART_F1]
    return proches.sort_values("precision_couverts", ascending=False).iloc[0]


def evaluer(config: Configuration, jeu: tuple[Any, Any, Any, Any]) -> dict[str, float]:
    """Fonction pure : entraîne une configuration et la mesure, sans rien enregistrer."""
    x_train, x_val, y_train, y_val = jeu
    debut = time.perf_counter()
    pipeline = construire_pipeline(config).fit(x_train, y_train)
    duree = time.perf_counter() - debut
    proba = pipeline.predict_proba(x_val)
    pred = pipeline.classes_[proba.argmax(axis=1)]
    couverts = proba.max(axis=1) >= SEUIL_ABSTENTION
    vrais = y_val.to_numpy()
    return {
        "f1_macro": round(float(f1_score(vrais, pred, average="macro")), 4),
        "exactitude": round(float((pred == vrais).mean()), 4),
        "couverture": round(float(couverts.mean()), 4),
        "precision_couverts": round(float((pred[couverts] == vrais[couverts]).mean()), 4),
        "duree_s": round(duree, 2),
        "vocabulaire": len(pipeline.named_steps["tfidf"].vocabulary_),
    }


def enregistrer(config: Configuration, mesures: dict[str, float], jeu_nom: str) -> None:
    with mlflow.start_run(run_name=f"{config.classifieur}-ng{config.ngram_max}-C{config.C}"):
        mlflow.log_params(asdict(config))
        mlflow.log_param("graine", GRAINE)  # sans elle, rien n'est refaisable
        mlflow.log_param("jeu", jeu_nom)
        mlflow.log_param("seuil_abstention", SEUIL_ABSTENTION)
        mlflow.log_metrics(mesures)
        mlflow.set_tag("etape", "semaine7")
        mlflow.set_tag("mesure", "validation")


def charger_runs() -> pd.DataFrame:
    """Relit les runs par programme : tableau trié, meilleur en tête."""
    # seuls les runs mesurés sur la validation : les anciens runs mesurés sur le test sont écartés
    runs = mlflow.search_runs(experiment_names=[EXPERIENCE], filter_string="tags.mesure = 'validation'")
    colonnes = {c: c.split(".", 1)[1] for c in runs.columns if c.startswith(("params.", "metrics."))}
    tableau = runs[list(colonnes)].rename(columns=colonnes)
    # à F1 égal, le plus petit vocabulaire : il s'inspecte à la main
    return tableau.sort_values(["f1_macro", "vocabulaire"], ascending=[False, True]).reset_index(drop=True)


def configurer() -> None:
    ENTREPOT.parent.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(f"sqlite:///{ENTREPOT.as_posix()}")
    mlflow.set_experiment(EXPERIENCE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", help="jeu d'entraînement (absent avec --relire)")
    parser.add_argument("--relire", action="store_true", help="relit les runs sans réentraîner")
    args = parser.parse_args()
    configurer()
    if not args.relire:
        if not args.csv:
            parser.error("--csv est requis sans --relire")
        jeu = decouper(charger_csv(Path(args.csv)))
        for config in GRILLE:
            mesures = evaluer(config, jeu)
            enregistrer(config, mesures, Path(args.csv).name)
            print(config, mesures, flush=True)
    tableau = charger_runs()
    colonnes = ["classifieur", "ngram_max", "min_df", "C", "f1_macro", "couverture",
                "precision_couverts", "vocabulaire", "duree_s"]
    # la comparaison voyage avec metrics.json : l'interface la lit par l'API, sans MLflow
    metriques = json.loads(METRIQUES.read_text(encoding="utf-8")) if METRIQUES.exists() else {}
    metriques["experiences"] = json.loads(tableau[colonnes].to_json(orient="records"))
    retenue = choisir(tableau)
    metriques["experiences_mesure"] = "validation (16 % du jeu, pris dans l'entraînement)"
    metriques["experience_retenue"] = {k: str(retenue[k]) for k in ("classifieur", "ngram_max", "C")}
    METRIQUES.write_text(json.dumps(metriques, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(tableau[colonnes].to_markdown(index=False))
    ecart = tableau["f1_macro"].max() - tableau["f1_macro"].min()
    print(f"\nEn tête au F1 : {dict(tableau.iloc[0][['classifieur', 'ngram_max', 'C']])} ; écart : {ecart:.4f}")
    print(f"Configuration retenue sur la validation : {metriques['experience_retenue']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
