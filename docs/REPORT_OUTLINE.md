# Plan du rapport et de la soutenance

**Version :** 3.3 · **Statut :** planifié, rapport non rédigé ; M1 et M2 mesurés (`docs/M1_RESULTS.md`, `docs/M2_RESULTS.md`), R1 mesuré dans son périmètre synthétique (`docs/ROBUSTNESS_RESULTS_R1_1.md` référence, `docs/ROBUSTNESS_RESULTS.md` archive v1.0), M3–M5 non commencés
**But :** garantir que le rapport et l'oral couvrent le cahier des charges et les
quatre chapitres, sans jamais affirmer un résultat non mesuré.

---

## 1. Règle de statut

Le rapport suit l'état réel de `docs/STATUS.md`, pas l'ambition de la spécification.
Trois catégories de contenu sont séparées visuellement :

| Catégorie | Ce que le rapport en fait |
|---|---|
| **mesuré** | tableau + IC + `run_id` + figure régénérable |
| **partiel** | ce qui a été fait, ce qui manque, pourquoi, et ce que cela interdit de conclure |
| **non réalisé** | une phrase explicite : « non réalisé à la date de rendu », sans résultat inventé |

Une section de module n'est rédigée avec des résultats que si le module est
`completed` ou `partially_completed`. Un module `not_started` ou `in_progress` est
mentionné dans la section « état du projet », pas maquillé en chapitre.

### 1.1 Trois niveaux de preuve à préserver

| Niveau | Ce que le rapport peut affirmer | Ce qu'il ne peut pas affirmer |
|---|---|---|
| **M1** | les méthodes ont été comparées sur le test officiel `bottle` (83 images), avec seuils gelés et réserve de protocole déclarée | une généralisation à d'autres catégories ou un fonctionnement temps réel |
| **M2** | la segmentation en régions réduit le nombre de régions, mais la localisation est mesurée sur défauts synthétiques et la fusion la dégrade dans cette expérience | une qualité de localisation sur les défauts MVTec réels |
| **R1** | sensibilité mesurée aux perturbations synthétiques déclarées (14 bases, IC par bloc indicatifs), comparaison banque propre/augmentée ; R1.1 = référence à calibration `tau_N3` disjointe, v1.0 archivé avec réserve | une robustesse industrielle, ni une acquisition de nouvelles données, ni une variation de position/rotation/reflet |

**Conclusion à écrire noir sur blanc :** le système n'est pas prêt pour une
utilisation industrielle réelle. C'est une limite déclarée, pas un échec caché : le
projet distingue ce qui est mesuré, partiel et non réalisé.

## 2. Structure du rapport (12–18 pages)

| Section | Contenu | Longueur | Statut requis | Source |
|---|---|---|---|---|
| 1. Introduction | problème industriel, normal-only, question de recherche | 1 p. | — | `README.md` §1 |
| 2. État de l'art court | anomalies industrielles, PatchCore, segmentation, OCR, mouvement, 3D | 1,5 p. | — | `COURSE_MAPPING.md` |
| 3. Données et protocole | MVTec, split, L0/L1/L2, données synthétiques, licences | 1,5 p. | — | `DATA_PROTOCOL.md` |
| 4. Cœur M1 | trois méthodes, features, scoring, seuils, résultats | 3 p. | M1 mesuré | `EXPERIMENT_PLAN.md` + runs |
| 5. Chapitre 1 — M2 | SLIC, RAG, fusion, score de région, K-Means, résultats | 1,5 p. | M2 au moins partiel | `COURSE_MAPPING.md` §2 |
| 5 bis. Extension R1 — robustesse | perturbations photométriques, banques propre/augmentée, traitements, calibration disjointe R1.1, limites | 1 p. | R1 mesuré | `ROBUSTNESS_RESULTS_R1_1.md` |
| 6. Chapitre 2 — M3 | templates, médian, morphologie, 1-NN, résultats | 1,5 p. | M3 au moins partiel | §3 |
| 7. Chapitre 3 — M4 | trois fonds, LK, MeanShift, résultats | 1,5 p. | M4 au moins partiel | §4 |
| 8. Chapitre 4 — M5 | SGBM, SfM, lumière structurée, ToF, résultats | 2 p. | M5 au moins partiel | §5 |
| 9. Analyse d'erreurs | faux positifs, défauts manqués, causes | 1,5 p. | M1 mesuré | `EVALUATION.md` §8 |
| 10. Limites et honnêteté | échantillon, simulation, une catégorie, pas de production | 1 p. | — | `README.md` §8 |
| 11. État réel et perspectives | modules terminés/partiels/non commencés, phase B | 0,5 p. | — | `STATUS.md` |

Chaque section de résultats suit le même gabarit : **question → méthode → protocole →
tableau avec IC → figure → interprétation → limite**. La limite est écrite dans la
même section que le résultat, pas reléguée en annexe.

## 3. Contenu minimal par module

| Module | Si `completed` | Si `partially_completed` | Si `not_started` |
|---|---|---|---|
| M1 | 3 méthodes, image/pixel, IC, erreurs, coûts | méthodes faites, métriques manquantes nommées | une phrase + raison |
| M2 | segmentation, localisation, ablation, courbe $\lambda$ | GT ou métrique manquante nommée | une phrase + raison |
| M3 | accuracy, confusion, robustesse, rejet | conditions non testées nommées | une phrase + raison |
| M4 | 3 fonds, EPE, suivi, 5 scénarios, FPS | capteurs/expériences manquants nommés | une phrase + raison |
| M5 | 4 modalités, erreurs en unités déclarées | modalités manquantes nommées | une phrase + raison |

## 4. Figures minimales

| # | Figure | Ce qu'elle doit prouver | Module |
|---|---|---|---|
| F1 | chaîne complète (données → méthodes → évaluation) | vue d'ensemble lisible en 10 s | tous |
| F2 | exemples normaux vs défectueux + masques | compréhension du problème | M1 |
| F3 | distributions de scores normal/validation et seuil | calibration et séparation | M1 |
| F4 | overlays M1 : succès, faux positif, défaut manqué | honnêteté de la localisation | M1 |
| F5 | SLIC → RAG → fusion, avec $\lambda$ | compromis de segmentation | M2 |
| F6 | courbe $J(K)$ et perte de contraste | ce que la quantification détruit | M2 |
| F7 | exemples OCR avant/après médian + morphologie | rôle de chaque opération | M3 |
| F8 | matrice de confusion OCR | où le 1-NN échoue | M3 |
| F9 | masques de mouvement des trois méthodes | profils d'échec | M4 |
| F10 | flot optique + points rejetés aller-retour | fiabilité des appariements | M4 |
| F11 | carte de disparité + zone sans texture | limite de la stéréo | M5 |
| F12 | reconstruction 3D et erreur en fonction de $Z$ | dégradation quadratique | M5 |
| F13 | franges, phase déroulée, carte de hauteur | chaîne de la vision active | M5 |
| F14 | nuage ToF simulé vs vérité terrain | erreur métrique | M5 |

Toute figure est générée par un run ; aucune capture d'écran non reproductible. Une
figure d'un module non réalisé n'est pas produite.

## 5. Soutenance (15 minutes)

| Temps | Contenu | Message clé |
|---|---|---|
| 0:00–1:30 | problème industriel, pourquoi normal-only | « on ne peut pas énumérer les défauts » |
| 1:30–4:00 | données, split, L0/L1/L2 | « le test n'a jamais été regardé avant le gel » |
| 4:00–6:30 | trois méthodes M1, résultat principal + IC | « ce que j'ai mesuré, avec son incertitude » |
| 6:30–11:30 | chapitres 1–4 : une démonstration par chapitre réellement réalisé | « chaque notion du cours a une réalisation mesurée » |
| 11:30–13:00 | analyse d'erreurs et limites | « voici où le système échoue et pourquoi » |
| 13:00–14:00 | démonstration hors ligne | une image → score + heatmap |
| 14:00–15:00 | état réel et perspectives | « voici ce qui est fini, partiel, non commencé » |

Règle : une idée par diapositive, un chiffre par affirmation, une source par chiffre.
Une diapositive de module non réalisé annonce le statut, pas une promesse.

## 6. Questions probables du jury

| Question | Réponse courte attendue |
|---|---|
| Pourquoi ne pas entraîner un CNN supervisé ? | pas de défauts étiquetés en production ; la question est l'absence de supervision |
| Pourquoi PatchCore-lite et pas PatchCore ? | simplification documentée (ResNet18, pas de re-weighting) ; le nom dit la fidélité |
| Comment savez-vous qu'il n'y a pas de fuite ? | split figé + L0/L1/L2 + `fit()` refuse les chemins de test + seuils calibrés sur validation normale |
| Pourquoi un AUROC de 0,9 avec 63 images est-il crédible ? | il ne l'est qu'avec son IC ; on ne classe pas deux méthodes à 3 points d'écart |
| Un défaut de 20 pixels est-il détectable ? | dépend de la résolution et de la taille de région ; mesuré, pas supposé |
| Pourquoi la quantification K-Means dégrade-t-elle ? | elle moyenne les teintes et efface les faibles écarts LAB des défauts |
| Pourquoi le 1-NN OCR et pas Tesseract ? | le chapitre exige la classification par templates ; Tesseract ne démontre pas la chaîne |
| Pourquoi MOG2 absorbe-t-il un objet immobile ? | le modèle statistique finit par l'intégrer au fond |
| Pourquoi une erreur en degrés pour le SfM ? | l'échelle monoculaire n'est pas observable |
| Pourquoi la lumière structurée est-elle simulée ? | pas de matériel ; les formules et l'erreur sont vérifiées numériquement, et c'est dit |
| Quelle est la limite principale du projet ? | une catégorie, 83 images de test, données 3D/vidéo synthétiques : aucune généralisation industrielle |
| Qu'est-ce qui n'a pas été fait ? | la réponse est dans `STATUS.md`, module par module |

## 7. Règles de rédaction

1. Un chiffre sans `run_id` ne va pas dans le rapport.
2. « Meilleur » exige un critère et un intervalle de confiance.
3. Une observation qualitative est étiquetée comme telle.
4. Un résultat synthétique est étiqueté « simulation » et accompagné de sa limite.
5. Une limite est écrite au même endroit que le résultat qu'elle concerne.
6. Le vocabulaire du cours est employé correctement : sur-segmentation, fermeture,
   validation aller-retour, chéirality, déroulement de phase.
7. Un module non réalisé est nommé comme tel, sans section vide ni résultat inventé.

## 8. Checklist avant impression

- [ ] Chaque section de résultats a un `run_id`, une taille d'échantillon et un IC.
- [ ] Les sections des modules non réalisés disent leur statut et la raison.
- [ ] Toutes les figures ont un numéro, une légende et une commande de génération.
- [ ] La section limites est présente et non vide.
- [ ] Aucune promesse de production, de certification ou de temps réel.
- [ ] Les références sont complètes (auteurs, titre, venue, année).
- [ ] Le rapport tient dans la limite de pages imposée.
- [ ] La démonstration fonctionne hors ligne, sans réseau.
- [ ] `docs/STATUS.md` et le rapport racontent la même chose.
