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

-- 1.Où part vraiment la marchandise jetée ?

-- 2.On soupçonne les petits clients de coûter plus cher qu'ils ne rapportent, livraison comprise. Est-ce que les chiffres le montrent ?



### Question 3 — Estimation des quantités commandées par produit

**Objectif :**

Estimer les quantités de produits que Halle Verte doit prévoir afin de mieux organiser ses approvisionnements et limiter les risques de rupture ou de surstock.

**Méthode choisie :**

Nous avons regroupé les commandes par produit et par mois, puis calculé le volume total commandé pour chaque produit au cours de chaque mois.

Nous avons ensuite calculé la moyenne mensuelle sur les 12 mois disponibles pour obtenir une estimation du volume moyen à prévoir pour chaque produit.

Les commandes dont le volume est nul ou négatif ont été écartées du calcul.

**Pourquoi cette méthode ?**

La moyenne mensuelle permet d'obtenir une référence simple et compréhensible pour comparer les besoins en produits. Elle est adaptée à la granularité des données disponibles, qui permettent une analyse mensuelle.

**Résultats :**

| Produit | Volume mensuel moyen estimé |
|---|---:|
| Pomme de terre | 1 752,81 kg |
| Tomate | 1 602,02 kg |
| Salade | 1 283,88 kg |
| Carotte | 1 275,27 kg |
| Pomme | 1 221,82 kg |
| Courgette | 949,59 kg |
| Fraise | 169,36 kg |

La pomme de terre et la tomate représentent les volumes mensuels moyens les plus importants. La fraise présente le volume moyen le plus faible.

Ces résultats peuvent servir de référence pour planifier les approvisionnements, tout en tenant compte des variations de la demande.

**Limite :**

Le fichier des commandes contient uniquement une colonne « mois » et aucune date précise. Il n'est donc pas possible de réaliser une véritable prévision des commandes du lendemain. Les résultats constituent des estimations mensuelles basées sur l'historique disponible.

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


