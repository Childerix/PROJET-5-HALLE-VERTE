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


### Question 1 — Identifier l'origine des invendus

**Problématique :**

L'objectif est de déterminer si les invendus sont principalement liés à la saisonnalité des produits ou aux habitudes de commande des clients.

**Méthode utilisée :**

Nous avons commencé par conserver les commandes cohérentes, avec un volume commandé positif et un volume invendu compris entre 0 et le volume commandé.

Nous avons ensuite calculé le taux d'invendus selon plusieurs axes :
- Par mois, afin d'observer les variations au cours de l'année.
- Par produit et par mois, afin de repérer les périodes où certains produits génèrent davantage d'invendus.
- Par type de client, afin de comparer les habitudes des différentes catégories de revendeurs.
- Par client, afin d'identifier les situations individuelles présentant des taux d'invendus élevés.

Le taux d'invendus est calculé avec la formule suivante :

Taux d'invendus = (Volume invendu / Volume commandé) × 100.

**Pourquoi cette méthode ?**

Cette approche permet de comparer les invendus à plusieurs niveaux et de ne pas se limiter à une moyenne générale. Elle permet notamment de distinguer les variations liées aux périodes et aux produits de celles observées chez certains clients.

**Résultats obtenus :**

- Le taux d'invendus mensuel varie entre **10,72 % en novembre** et **14,91 % en août**.
- Les différences entre les types de clients connus restent limitées : 12,88 % pour les primeurs, 12,59 % pour les marchés, 12,52 % pour les cantines et 11,75 % pour les restaurants.
- Certains clients présentent des taux d'invendus élevés. Par exemple, CL4088 atteint 43,01 %, mais ce résultat repose sur seulement deux commandes.

**Conclusion et décision commerciale :**

Les résultats suggèrent que les invendus varient davantage selon les périodes et les produits que selon les grandes catégories de clients. La saisonnalité semble donc jouer un rôle, même si les données ne permettent pas de prouver qu'elle est la cause principale.

Nous recommandons de renforcer le suivi des produits et des périodes présentant les taux d'invendus les plus élevés, puis de surveiller individuellement les clients ayant des taux anormaux avant de modifier leurs conditions commerciales.

---

### Question 2 — Évaluer le poids des petits clients et des livraisons

**Problématique :**

L'objectif est de vérifier si les petits clients génèrent suffisamment de chiffre d'affaires par rapport à l'effort de livraison qu'ils représentent.

**Méthode utilisée :**

Nous avons calculé le chiffre d'affaires généré par chaque client à partir du volume réellement vendu, c'est-à-dire le volume commandé auquel on retire les invendus.

Nous avons ensuite regroupé les clients en quatre catégories selon leur chiffre d'affaires total :
- Petits clients : les 25 % de clients générant le moins de chiffre d'affaires.
- Clients intermédiaires 1.
- Clients intermédiaires 2.
- Gros clients : les 25 % générant le plus de chiffre d'affaires.

Pour chaque client, nous avons étudié le nombre de commandes, la distance de livraison et le chiffre d'affaires généré par kilomètre.

Le chiffre d'affaires par kilomètre est calculé ainsi :

CA par km = Chiffre d'affaires total / Distance cumulée estimée.

La distance cumulée est estimée en multipliant la distance de livraison par le nombre de commandes, en supposant une livraison par commande.

**Pourquoi cette méthode ?**

Le chiffre d'affaires seul ne suffit pas pour comparer les clients. La prise en compte des distances et du nombre de commandes permet d'obtenir un indicateur supplémentaire sur l'effort de livraison nécessaire pour générer ce chiffre d'affaires.

**Résultats obtenus :**

| Catégorie | CA moyen par client | CA moyen par km |
|---|---:|---:|
| Petits clients | 84,95 € | 4,93 € |
| Clients intermédiaires 1 | 261,17 € | 10,81 € |
| Clients intermédiaires 2 | 524,79 € | 13,44 € |
| Gros clients | 1 177,20 € | 29,61 € |

Les petits clients génèrent en moyenne 4,93 € de chiffre d'affaires par kilomètre, contre 29,61 € pour les gros clients. Le chiffre d'affaires par kilomètre des gros clients est donc environ six fois supérieur.

Certains clients présentent également des chiffres d'affaires très faibles malgré les distances parcourues. Par exemple, CL4153 génère 2,28 € de chiffre d'affaires pour une distance de livraison de 40,5 km.

**Conclusion et décision commerciale :**

Les résultats montrent que les petits clients génèrent un chiffre d'affaires nettement plus faible par rapport aux distances de livraison estimées. Ils semblent donc représenter un effort logistique proportionnellement plus important.

Nous recommandons de regrouper les livraisons de ces clients, de mettre en place un montant minimum de commande ou d'adapter les frais de livraison en fonction de la distance.

**Limite de l'analyse :** les fichiers ne contiennent pas le coût réel des produits ni les coûts de livraison (carburant, personnel, véhicule). Il n'est donc pas possible de calculer le bénéfice net ou la rentabilité réelle de chaque client. Le chiffre d'affaires par kilomètre est uniquement un indicateur de comparaison.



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


