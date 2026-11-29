import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (
    roc_auc_score, average_precision_score, precision_score, recall_score,
    f1_score, confusion_matrix, RocCurveDisplay, PrecisionRecallDisplay
)

RNG = 42  # graine 

# Nettoyage

def charger_clients(chemin):
    if chemin.endswith(".xlsx"):
        df = pd.read_excel(chemin)
    else:
        df = pd.read_csv(chemin)
    return df

def charger_commandes(chemin):
    if chemin.endswith(".xlsx"):
        df = pd.read_excel(chemin)
    else:
        df = pd.read_csv(chemin)
    return df

def nettoyer_clients(clients):
    c = clients.copy()

    # a) Doublons exacts 
    n_doublons = c.duplicated().sum()
    c = c.drop_duplicates()

    # b) type_client vide 
    c["type_client"] = c["type_client"].fillna("inconnu").replace("", "inconnu")

    # c) valeur aberrante
    c.loc[c["panier_moyen_eur"] < 0, "panier_moyen_eur"] = np.nan

    # d) commandes_par_semaine == 0 : client qui ne commande plus jamais,
    #    cohérent avec un churn, on garde la valeur.
    c["a_arrete"] = (c["a_arrete"].astype(str).str.strip().str.lower() == "oui").astype(int)

    print(f"[clients] {len(clients)} lignes brutes -> {len(c)} après déduplication "
          f"({n_doublons} doublons exacts retirés)")
    print(f"[clients] taux de churn : {c['a_arrete'].mean():.1%}")
    return c

def nettoyer_commandes(cmd):
    k = cmd.copy()

    # a) Doublons exacts
    n_doublons = k.duplicated().sum()
    k = k.drop_duplicates()

    # b) délai de livraison manquant
    k["delai_livraison_h"] = k["delai_livraison_h"].fillna(
        k["delai_livraison_h"].median())

    # c) prix_kg == 0 : commande offerte / erreur de saisie.
    k["prix_zero"] = (k["prix_kg_eur"] <= 0).astype(int)

    # d) volume_kg == 0 
    k = k[k["volume_kg"] > 0]

    print(f"[commandes] {len(cmd)} lignes brutes -> {len(k)} après nettoyage "
          f"({n_doublons} doublons exacts retirés)")
    return k

# 2. FEATURE ENGINEERING 


def features_commandes(cmd):
    """Agrège les commandes au niveau client."""
    g = cmd.groupby("client_id")

    feats = pd.DataFrame({
        # Fréquence / volume
        "nb_commandes": g.size(),
        "volume_total_kg": g["volume_kg"].sum(),
        "volume_moyen_kg": g["volume_kg"].mean(),
        "delai_moyen_h": g["delai_livraison_h"].mean(),

        # Invendus (lien avec la question 1, utile aussi au churn)
        "taux_invendu": g.apply(
            lambda d: d["invendu_kg"].sum() / max(d["volume_kg"].sum(), 1e-9)
        ),

        # Diversification produits
        "nb_produits": g["produit"].nunique(),

        # Saisonnalité : étalement des mois d'activité
        "nb_mois_actifs": g["mois"].nunique(),
    })
    return feats.reset_index()

def features_tendance(cmd, dernier_mois=None):
    """
    Tendance du volume : compare les commandes récentes aux plus anciennes.
    Un client 'en train de partir' a une pente négative. On construit un
    proxy temporel simple : si les commandes sont ordonnées, on compare la
    moyenne du volume de la moitié récente à celle de la moitié ancienne.
    """
    rows = []
    for cid, d in cmd.sort_values(["mois", "commande_id"]).groupby("client_id"):
        vols = d["volume_kg"].to_numpy()
        n = len(vols)
        if n >= 4:
            ancien, recent = vols[: n // 2], vols[n // 2:]
            pente = recent.mean() - ancien.mean()
        else:
            pente = 0.0
        rows.append({"client_id": cid, "tendance_volume": pente})
    return pd.DataFrame(rows)

def construire_dataset(clients, cmd):
    """Fusionne les données déclaratives clients + comportement déduit."""
    feats = features_commandes(cmd)
    tend = features_tendance(cmd)
    df = clients.merge(feats, on="client_id", how="left") \
                .merge(tend, on="client_id", how="left")

    # Ratios croisés déclaration x comportement
    df["ecart_frequence"] = df["commandes_par_semaine"] - df["nb_commandes"] / 12.0
    # (12 mois d'historique : une commande par semaine ~ 48 commandes/an,
    #  on simplifie en référencant par mois d'historique disponible)

    df["intensite_recente"] = df["tendance_volume"] / (
        df["volume_moyen_kg"].replace(0, np.nan))
    return df

# 3. MODÉLISATION - Question 5 

COLS_NUM = [
    "anciennete_mois", "commandes_par_semaine", "panier_moyen_eur",
    "retards_paiement", "litiges_12m",
    "nb_commandes", "volume_total_kg", "volume_moyen_kg", "delai_moyen_h",
    "taux_invendu", "nb_produits", "nb_mois_actifs",
    "tendance_volume", "ecart_frequence", "intensite_recente",
]
COLS_CAT = ["type_client"]

def construire_pipeline(modele):
    pre = ColumnTransformer([
        ("num", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]), COLS_NUM),
        ("cat", Pipeline([
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]), COLS_CAT),
    ])
    return Pipeline([("pre", pre), ("model", modele)])

def entrainer_q5(df):
    X = df[COLS_NUM + COLS_CAT]
    y = df["a_arrete"]

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=RNG)

    modeles = {
        "LogisticRegression": LogisticRegression(max_iter=2000, class_weight="balanced"),
        "RandomForest": RandomForestClassifier(
            n_estimators=400, min_samples_leaf=3,
            class_weight="balanced", random_state=RNG),
        "GradientBoosting": GradientBoostingClassifier(
            n_estimators=300, learning_rate=0.05, max_depth=3, random_state=RNG),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RNG)
    resultats = {}
    for nom, m in modeles.items():
        pipe = construire_pipeline(m)
        auc_cv = cross_val_score(pipe, X_tr, y_tr, cv=cv, scoring="roc_auc")
        pipe.fit(X_tr, y_tr)
        proba = pipe.predict_proba(X_te)[:, 1]
        resultats[nom] = {
            "pipeline": pipe,
            "auc_cv_mean": auc_cv.mean(),
            "auc_cv_std": auc_cv.std(),
            "auc_test": roc_auc_score(y_te, proba),
            "pr_auc_test": average_precision_score(y_te, proba),
        }
        print(f"{nom:18s} AUC CV = {auc_cv.mean():.3f} ± {auc_cv.std():.3f} | "
              f"AUC test = {resultats[nom]['auc_test']:.3f} | "
              f"PR-AUC = {resultats[nom]['pr_auc_test']:.3f}")

    meilleur = max(resultats, key=lambda n: resultats[n]["auc_cv_mean"])
    print(f"\n>>> Modèle retenu : {meilleur}")
    return resultats[meilleur]["pipeline"], (X_te, y_te), resultats, meilleur

def importance_variables(pipe, X_tr):
    """Random Forest uniquement : importance des variables pour l'explication."""
    pre = pipe.named_steps["pre"]
    model = pipe.named_steps["model"]
    if not hasattr(model, "feature_importances_"):
        return None
    noms = pre.get_feature_names_out()
    imp = pd.Series(model.feature_importances_, index=noms).sort_values(ascending=False)
    print("\nTop 10 variables les plus prédictives du churn :")
    print(imp.head(10).round(3).to_string())
    return imp


# 4. QUESTION 6 - Sélection des 30 clients à rappeler

def precision_at_k(y_true, scores, k=30):
    idx = np.argsort(scores)[::-1][:k]
    return y_true.iloc[idx].mean()

def top30_clients(df, pipe):
    actifs = df[df["a_arrete"] == 0].copy()
    proba = pipe.predict_proba(actifs[COLS_NUM + COLS_CAT])[:, 1]
    actifs["score_churn"] = proba
    top = actifs.sort_values("score_churn", ascending=False).head(30)

    print("\n--- TOP 30 clients à rappeler (question 6) ---")
    print(top[["client_id", "type_client", "score_churn",
               "panier_moyen_eur", "litiges_12m", "retards_paiement"]]
          .to_string(index=False))
    return top

# 5. GRAPHIQUES

def graphiques(resultats, meilleur, X_test, y_test, proba, importance):
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    # Courbes ROC comparées (sur le jeu de test)
    ax = axes[0]
    for nom, r in resultats.items():
        RocCurveDisplay.from_estimator(
            r["pipeline"], X_test, y_test, ax=ax,
            name=nom, plot_chance_level=(nom == meilleur))
    ax.set_title("ROC - comparaison des modèles")

    # Matrice de confusion du modèle retenu
    ax = axes[1]
    seuil = 0.5
    y_pred = (proba >= seuil).astype(int)
    cm = confusion_matrix(y_te, y_pred)
    im = ax.imshow(cm, cmap="Blues")
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, str(v), ha="center", va="center")
    ax.set_xticks([0, 1], ["prédit: reste", "prédit: part"])
    ax.set_yticks([0, 1], ["réel: reste", "réel: part"])
    ax.set_title(f"Matrice de confusion ({meilleur}, seuil 0.5)")

    # Importance des variables
    ax = axes[2]
    if importance is not None:
        importance.head(10)[::-1].plot.barh(ax=ax)
    ax.set_title("Importance des variables (churn)")

    plt.tight_layout()
    plt.savefig("resultats_q5_q6.png", dpi=150)
    print("\nGraphiques enregistrés : resultats_q5_q6.png")

# MAIN


def main(chemin_clients="HalleVerte_clients.csv",
         chemin_commandes="HalleVerte_commandes.csv"):

    clients = nettoyer_clients(charger_clients(chemin_clients))
    cmd = nettoyer_commandes(charger_commandes(chemin_commandes))

    df = construire_dataset(clients, cmd)
    print(f"\nDataset final : {df.shape[0]} clients x {df.shape[1]} variables")

    pipe, (X_te, y_te), resultats, meilleur = entrainer_q5(df)
    importance = importance_variables(pipe, X_tr=None)
    proba = pipe.predict_proba(X_te)[:, 1]
    y_pred = (proba >= 0.5).astype(int)
    print("\n--- Métriques sur le jeu de test ---")
    print(f"AUC            : {roc_auc_score(y_te, proba):.3f}")
    print(f"PR-AUC         : {average_precision_score(y_te, proba):.3f}")
    print(f"Précision      : {precision_score(y_te, y_pred):.3f}")
    print(f"Rappel         : {recall_score(y_te, y_pred):.3f}")
    print(f"F1             : {f1_score(y_te, y_pred):.3f}")
    print(f"Précision@30   : {precision_at_k(y_te.reset_index(drop=True), proba):.3f}")

    top30_clients(df, pipe)

    globals()["X_te"], globals()["y_te"] = X_te, y_te
    graphiques(resultats, meilleur, X_te, y_te, proba, importance)

    # Export du top 30 pour la synthèse
    actifs = df[df["a_arrete"] == 0].copy()
    actifs["score_churn"] = pipe.predict_proba(actifs[COLS_NUM + COLS_CAT])[:, 1]
    actifs.sort_values("score_churn", ascending=False).head(30) \
        .to_csv("top30_clients_a_relancer.csv", index=False)
    print("Top 30 exporté : top30_clients_a_relancer.csv")


if __name__ == "__main__":
    main()
