### PROJET 5: Halle Verte

Halle Verte approvisionne 420 revendeurs via un entrepot à Rungis.
Mais les chiffres sont inquiétants avec 12% des produits qui partent à la poubelle et un carnet de commandes irrégulier.

##### ***Datasets***

client_data: Regroupe les informations sur les clients notamment sur les produits, distance, anciennet,...
commandes_data : Regroupe les informations sur les commandes passées par la client à Halle Verte...

## A propos
Ce projet visa à :

---> Connaitre l'origine des  invendus (marchandise jetée);
---> Verifie si les petits clients coûtent plus chers qu'ils n'en rapportent;
---> Estimer les produits qui seront commandés à la veille avec des métriques;
---> Répérer les clients succeptibles de partir selon la période;
---> Identifier les 30 clients par mois que l'on peut rappeller par mois
---> Classifier les types de revendeurs selon la logique d'achats; 
---> Identifier la politique commerciale de chaque type de clients pour connaitre lesquels sont succeptibles d'accepter une hausse de tarif;
---> Identifie les commandes qui représentent rien de connu, et estimer le nombre d'appels / semaines au cas où on les rappelle...

## Pipeline de traitement

---> Exploration des données
    ... Informations
    ... Statistiques descriptives

-- Identification des anomalies dans les deux datasets
    ... Anomalies détectées dans le dataset clients_data:
        --> Valeurs manquantes dans les colonnes: type_client (2.64%), panier_moyen_eur (2.64%)
        --> 05 doublons dans le dataset
        --> Des valeurs abberrantes dans toutes les colonnes numériques
        --> Des valeurs incohérentes dans la colonne panier_moyen_eur : [-50.0, -50.0, -50.0]
        --> Des mois d'anciennete en décimal qui occupera de l'espace mémoire lors de l'entrainement des modèles

    ... Anomalies détectées dans le dataset commandes_data:
        --> Valeurs manquantes dans la colonne: delai_livraison_h (1.92%)
        --> 80 doublons dans le dataset
        --> Des valeurs abberrantes dans les colonnes prix_kg_eur, volume_kg, invendu_kg, delai_livraison_h

-- Nettoyage des données des deux datasets
    --> Valeurs manquantes remplacées par la médiane ou moyenne si la colonne est numérique, au cas contaire par 'inconnu'
    --> La colonne mois_anciennete transformée en entier dans le dataset clients_data
    --> Les valeurs incohérentes du panier moyen en euros (<0) renvoyées à 0
    --> Les doublons supprimés dans les deux datasets
    --> Le winsorize appliqué uniquement dans la colonne (panier_moy_eur)


### Question 1 – Identifier l'origine des invendus (Acheteur vs Commercial)

**Problématique :** Déterminer si les invendus proviennent d'une mauvaise anticipation saisonnière des volumes achetés la veille (responsabilité **acheteur**) ou du profil et des conditions de livraison des revendeurs (responsabilité **commerciale et logistique**).

**Diagnostic global (sur 694 commandes valides, après exclusion de 6 commandes incohérentes) :**
* **Volume invendu :** **12 153,7 kg** sur 98 721,7 kg commandés, soit **12,31 %** de perte en volume.
* **Impact financier :** **17 750,27 €** de perte sèche, pour **126 197,13 €** de chiffre d'affaires réellement encaissé.

**Méthode et arbitrage entre les deux hypothèses :**
Pour comparer à échelle égale l'influence des facteurs saisonniers (`produit`, `mois`) et celle des facteurs commerciaux (`type_client`, `delai_livraison_h`, `distance_livraison_km`, `panier_moyen_eur`), nous avons croisé les taux d'invendus et entraîné une **régression linéaire sur variables standardisées**.

| Hypothèse testée | Résultats observés | Verdict |
| :--- | :--- | :--- |
| **Piste Commerciale & Logistique** *(clients et livraisons)* | Taux quasi identiques selon le canal (11,75 % en restauration, 12,52 % en cantine, 12,55 % sur les marchés, 12,81 % chez les primeurs). Corrélations négligeables avec le délai de livraison (r = 0,033) et la distance (r = -0,045). Le modèle linéaire additif n'explique que 4,3 % de la variance (R² = 0,043). | **Écartée** |
| **Piste Acheteur** *(produits et saisonnalité)* | Deux produits concentrent **39,4 % des pertes** (6 992,59 €) : la **pomme de terre** (3 734,45 €, taux de 13,25 %) et la **carotte** (3 258,14 €, taux de 14,91 %). La matrice produit × mois révèle des pics saisonniers marqués : carotte en mai (24,2 %), août (20,5 %) et janvier (20,1 %) ; fraise en octobre (22,4 %) ; pomme de terre en juillet (19,2 %). | **Validée** |

**Décision opérationnelle :** Mettre en place un plafond d'achat la veille (réduction de 15 à 20 % des quantités commandées aux fournisseurs par rapport à la moyenne habituelle) sur les couples produit/mois critiques, en ciblant prioritairement la **pomme de terre** et la **carotte**.

**Gain financier attendu :** Réduire de **20 %** les invendus sur ces deux produits génère **+1 398,52 €** d'économie directe sur l'année (et jusqu'à **+1 960,36 €** en élargissant la règle à la tomate).
---

### Question 2 – Évaluer la rentabilité des petits clients et l'effort de livraison

**Problématique :** Vérifier si les petits clients génèrent suffisamment de chiffre d'affaires réel au regard des kilomètres parcourus pour les livrer, afin d'arbitrer entre maintien en l'état, livraison groupée ou seuil minimum de commande.

**Diagnostic global (sur 244 clients actifs issus des 694 commandes valides, pour 126 197,13 € de CA réel et 14 262,2 km cumulés) :**
* **CA moyen par client :** **517,20 €** (médiane : **377,75 €**), avec une forte concentration sur les gros revendeurs.
* **Efficacité logistique globale :** **14,84 €/km** en moyenne sur l'ensemble des clients.

**Méthode et comparaison des 4 quartiles de chiffre d'affaires :**
Nous avons segmenté les 244 clients en 4 quartiles de 61 clients selon leur CA réel, calculé le ratio **CA par kilomètre** (`ca_par_km`), testé l'écart entre Q1 et Q4 par un test de **Mann-Whitney** et entraîné une **régression linéaire standardisée** ($R^2 = 0,445$) pour identifier les principaux déterminants de l'efficacité kilométrique.

| Segment client (quartile) | Clients | CA moyen (€) | Commandes moy. | Distance moy. (km) | Km cumulés | CA moyen / km | Taux invendu moy. |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Petits clients (Q1)** | 61 | 89,27 € | 1,74 | 21,06 km | 2 097,9 km | 5,12 €/km | 12,63 % |
| **Intermédiaires bas (Q2)** | 61 | 264,42 € | 2,39 | 23,56 km | 3 489,6 km | 10,85 €/km | 10,59 % |
| **Intermédiaires haut (Q3)** | 61 | 530,02 € | 3,21 | 20,02 km | 3 969,2 km | 13,64 €/km | 12,95 % |
| **Gros clients (Q4)** | 61 | 1 185,10 € | 4,03 | 18,61 km | 4 705,5 km | 29,77 €/km | 11,66 % |

* **Écart statistique et déterminants :** Les petits clients (Q1) pèsent **4,31 %** du CA total mais **14,71 %** des kilomètres cumulés, avec une efficacité très inférieure à celle des gros clients (5,12 €/km contre 29,77 €/km ; $U = 325,0$, $p = 3,84 \times 10^{-15}$). Dans la régression standardisée ($R^2 = 0,445$), la **distance de livraison** (`-8,6778`) pénalise le plus le CA/km, tandis que le **panier moyen** (`+8,1185`) et le segment **restaurant** (`+3,9149`) l'améliorent.
* **Limite des données :** Les coûts d'achat et les frais réels de transport ne figurent pas dans les tables ; à titre indicatif, sous une hypothèse prudente de **1,00 €/km aller-retour**, **26 clients sur 244** ont un CA inférieur au coût estimé de leurs tournées.

**Décision commerciale :** Instaurer un **seuil minimum de commande** (franco de port) ou **regrouper les livraisons (1 passage sur 2)** pour les petits clients les plus éloignés, avec un forfait livraison si le seuil n'est pas atteint.

**Gain financier attendu :** Diviser par deux la fréquence de livraison du quartile Q1 permet d'économiser **1 048,9 km** sur l'année (soit **+2 097,90 €** d'économie logistique estimée à 1 €/km A/R) et porte la moyenne des ratios `ca_par_km` du segment de **5,12 €/km** à **10,23 €/km**.


### Question 3 – Prévoir les quantités commandées par produit et profil client

**Problématique :** Estimer les volumes commandés (`volume_kg`) selon le produit, la saisonnalité, le prix et le profil du client afin d'aider l'acheteur à anticiper ses besoins d'approvisionnement.

**Performance du modèle (sur 694 commandes valides : 555 en entraînement, 139 en test) :**
* **Qualité prédictive sur le jeu test :** **$R^2 = 0,756$**, erreur absolue moyenne (**MAE**) de **43,44 kg** et **RMSE** de **62,05 kg**.
* **Principaux déterminants (coefficients standardisés) :** Le volume commandé est surtout tiré à la baisse par le **prix au kg** (`-124,705`) et tiré à la hausse par le **panier moyen client** (`+76,968`), l'effet produit **fraise** (`+70,416`) et la **fréquence de commandes par semaine** (`+65,061`).

**Synthèse par produit et levier de pré-commande :**

| Produit / Périmètre | Rôle dans l'analyse | Lecture des résultats |
| :--- | :--- | :--- |
| **Carotte, pomme de terre, tomate** | Top 3 en volume commandé | Concentrent les plus gros tonnages (**55 372,0 kg** cumulés) avec une bonne proximité entre volume moyen réel et prédit sur le graphique. |
| **Fraise** | Produit à fort prix unitaire | Écart visible entre prédit et réel sur le graphique comparatif (effet prix au kg vs indicatrice produit), à traiter avec prudence. |
| **Limite méthodologique** | Granularité temporelle | Les données comportent le mois et non la date exacte du jour, ce qui limite la précision d'une prévision quotidienne stricte. |

**Décision :** S'appuyer sur la prévision par produit et profil client comme base de pré-commande pour calibrer les quantités achetées la veille sur les produits à fort volume.

**Gain estimé :** Un ajustement de **10 %** sur les 3 produits les plus volumineux (**carotte**, **pomme de terre**, **tomate**) représente **5 537,2 kg**, soit environ **8 976,13 €** à piloter plus finement.

### Question 4 — Évaluation de la fiabilité des estimations

**Objectif :**

Vérifier si la méthode d'estimation utilisée à la question 3 est fiable pour tous les produits ou si certains présentent des écarts plus importants.

**Méthode choisie :**

Nous avons utilisé une méthode de validation consistant à retirer successivement un mois des données.

Pour chaque mois, nous avons calculé une estimation à partir des onze autres mois, puis comparé cette estimation au volume réellement observé pendant le mois retiré.

Cette opération a été répétée pour les douze mois et pour chaque produit.

Nous avons calculé :
- L'erreur absolue moyenne, exprimée en kilogrammes.
- L'erreur relative moyenne, exprimée en pourcentage.
- Le nombre de mois en sous-estimation.
- Le nombre de mois en surestimation.

**Pourquoi cette méthode ?**

Cette méthode permet de tester les estimations sur des mois qui n'ont pas servi à calculer leur valeur. Elle permet ainsi de mesurer les écarts entre les volumes estimés et les volumes réellement observés.

**Résultats :**

| Produit | Erreur absolue moyenne (kg) | Erreur relative moyenne |
|---|---:|---:|
| Tomate | 372,60 | 23,26 % |
| Salade | 400,10 | 31,16 % |
| Carotte | 420,64 | 32,98 % |
| Pomme de terre | 657,99 | 37,54 % |
| Courgette | 373,19 | 39,30 % |
| Pomme | 572,78 | 46,88 % |
| Fraise | 81,04 | 47,85 % |

La tomate est le produit pour lequel la méthode donne les estimations les plus précises, avec une erreur relative moyenne de 23,26 %. À l'inverse, la fraise présente l'erreur relative la plus élevée, avec 47,85 %.

La salade et la carotte présentent également des résultats relativement meilleurs que les autres produits.

**Conclusion et interprétation commerciale :**

La méthode permet d'obtenir une première estimation des besoins, mais les écarts observés montrent qu'elle ne doit pas être considérée comme suffisamment précise pour tous les produits.

Halle Verte peut utiliser ces résultats comme références initiales pour organiser ses approvisionnements. Une attention particulière doit être portée aux fraises et aux pommes, pour lesquelles les estimations sont moins fiables.

Il est également important de surveiller les produits présentant des sous-estimations fréquentes, afin de limiter les risques de rupture de stock.

**Limites :**

L'évaluation repose sur seulement douze mois de données. Elle mesure la fiabilité d'une estimation mensuelle moyenne et ne garantit pas la précision d'une prévision quotidienne.

De plus, les variations saisonnières et les évolutions de la demande peuvent expliquer une partie des écarts observés.


-- 5.Un client qui ralentit, on le voit trois mois trop tard. On veut repérer ceux qui sont en train de partir pendant qu'il est encore temps.


-- 6.Si le commercial ne peut rappeler que 30 clients par mois, lesquels ? On préfère en rater quelques-uns que lui faire perdre son temps.

### Les questions 5 et 6 étant très liées, on les traitera dans le même programme





-- 7.Combien de types de revendeurs a-t-on réellement, et qu'est-ce qui les sépare?

    J'ai trouvé qu'il y a réelement 4 revendeurs.
    Plusieurs facteurs les séparent:

    // Le nombre de commandes par semaines,
    // Le gain réel par mois (gains nets en enlevant les invendus) qui explose pour certains revendeurs lors de la saison du produit,
    // Les invendus qui accroient successivement avec les gains...
    // Les clients qui se situent majoritairement dans l'intervalle [100,200] euros d'achat variant par produit avec l'intervalle de [10, 20] euros de pertes...

    Toutes ces affirmations démontrées avec des figures...


-- 8.a) Quelle politique commerciale pour chaque type — fréquence de livraison, conditions, remises ? 

    8.b) Et lequel supporte une hausse de tarif ?

9. Certaines commandes ne ressemblent à rien de connu. Faut-il les rappeler avant de préparer la palette, et combien d'appels par semaine cela représente-t-il ?









## Technologies utilisées
- Python 3.12.10 (VsCode)
- Pandas : Opérations sur les DataFrames, 
- Numpy : Opérations mathématiques, 
- Matplotlib & Seaborn : Schémas (visuels),
- math: pour les arrondis,
- winsorize de scipy.stats pour écraser les valeurs abberrantes et remplacer par la valeur 
  maximale avant celle considérée comme abberrante avec un seuil de 95% ici...


