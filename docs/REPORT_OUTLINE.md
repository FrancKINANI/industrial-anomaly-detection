# Plan du rapport et de la soutenance

**Version :** 1.0 · **Statut :** planifié
**But :** garantir que le rapport et l'oral couvrent le cahier des charges et les
quatre chapitres, sans jamais affirmer un résultat non mesuré.

---

## 1. Structure du rapport (12–18 pages)

| Section | Contenu | Longueur | Source |
|---|---|---|---|
| 1. Introduction | problème industriel, normal-only, question de recherche | 1 p. | `README.md` §1 |
| 2. État de l'art court | anomalies industrielles, PatchCore, segmentation, OCR, mouvement, 3D | 1,5 p. | `COURSE_MAPPING.md` |
| 3. Données et protocole | MVTec, split, non-fuite, données synthétiques, licence | 1,5 p. | `DATA_PROTOCOL.md` |
| 4. Cœur M1 | trois méthodes, features, scoring, seuils | 3 p. | `specs/` + runs |
| 5. Chapitre 1 — M2 | SLIC, RAG, fusion, K-Means, résultats | 1,5 p. | `COURSE_MAPPING.md` §2 |
| 6. Chapitre 2 — M3 | templates, médian, morphologie, 1-NN, résultats | 1,5 p. | §3 |
| 7. Chapitre 3 — M4 | trois fonds, LK, MeanShift, résultats | 1,5 p. | §4 |
| 8. Chapitre 4 — M5 | SGBM, SfM, lumière structurée, ToF, résultats | 2 p. | §5 |
| 9. Analyse d'erreurs | faux positifs, défauts manqués, causes | 1,5 p. | `EVALUATION.md` §7 |
| 10. Limites et honnêteté | échantillon, simulation, une catégorie, pas de production | 1 p. | `README.md` §8 |
| 11. Conclusion et perspectives | acquis, phase B | 0,5 p. | `ROADMAP.md` §7 |

Chaque section de résultats suit le même gabarit : **question → méthode → protocole →
tableau avec IC → figure → interprétation → limite**.

## 2. Figures minimales

| # | Figure | Ce qu'elle doit prouver |
|---|---|---|
| F1 | chaîne complète (données → méthodes → évaluation) | vue d'ensemble lisible en 10 s |
| F2 | exemples normaux vs défectueux + masques | compréhension du problème |
| F3 | courbes score normal/validation | séparation et seuil |
| F4 | overlays M1 : succès, faux positif, défaut manqué | honnêteté de la localisation |
| F5 | SLIC → RAG → fusion, avec $\lambda$ | compromis segmentation |
| F6 | courbe $J(K)$ et perte de contraste | ce que la quantification détruit |
| F7 | exemples OCR avant/après médian + morphologie | rôle de chaque opération |
| F8 | matrice de confusion OCR | où le 1-NN échoue |
| F9 | masques de mouvement des trois méthodes | différences de profil d'échec |
| F10 | flot optique + points rejetés aller-retour | fiabilité des appariements |
| F11 | carte de disparité + zone sans texture | limite de la stéréo |
| F12 | reconstruction 3D et erreur en fonction de $Z$ | dégradation quadratique |
| F13 | franges, phase déroulée, carte de hauteur | chaîne de la vision active |
| F14 | nuage ToF simulé vs vérité terrain | erreur métrique |

Toute figure est générée par un run ; aucune capture d'écran non reproductible.

## 3. Soutenance (15 minutes)

| Temps | Contenu | Message clé |
|---|---|---|
| 0:00–1:30 | problème industriel, pourquoi normal-only | « on ne peut pas énumérer les défauts » |
| 1:30–4:00 | données, split, non-fuite | « le test n'a jamais été regardé avant le gel » |
| 4:00–6:30 | trois méthodes M1, résultat principal + IC | « ce que j'ai mesuré, avec son incertitude » |
| 6:30–11:30 | chapitres 1–4 : une démonstration par chapitre | « chaque notion du cours a une réalisation mesurée » |
| 11:30–13:00 | analyse d'erreurs et limites | « voici où le système échoue et pourquoi » |
| 13:00–14:00 | démonstration hors ligne | une image → score + heatmap |
| 14:00–15:00 | perspectives phase B | séparation mesure / ingénierie |

Règle : une idée par diapositive, un chiffre par affirmation, une source par chiffre.

## 4. Questions probables du jury

| Question | Réponse courte attendue |
|---|---|
| Pourquoi ne pas entraîner un CNN supervisé ? | pas de défauts étiquetés en production ; la question est justement l'absence de supervision |
| Pourquoi PatchCore plutôt que PaDiM ? | mémoire locale interprétable, référence récente, coût CPU maîtrisé ; PaDiM écarté pour le budget |
| Comment savez-vous qu'il n'y a pas de fuite ? | split figé + test scellé + `fit()` refuse les chemins de test + seuil calibré sur validation normale |
| Pourquoi un AUROC de 0,9 avec 63 images est-il crédible ? | il ne l'est qu'avec son IC ; on ne classe pas deux méthodes à 3 points d'écart |
| Un défaut de 20 pixels est-il détectable ? | dépend de la résolution et de la taille de région ; mesuré, pas supposé |
| Pourquoi la quantification K-Means dégrade-t-elle ? | elle moyenne les teintes et efface les faibles écarts LAB des défauts |
| Pourquoi le 1-NN OCR et pas Tesseract ? | le chapitre exige la classification par templates ; Tesseract ne démontre pas la chaîne |
| Pourquoi MOG2 absorbe-t-il un objet immobile ? | le modèle statistique finit par l'intégrer au fond |
| Pourquoi une erreur en degrés pour le SfM ? | l'échelle monoculaire n'est pas observable |
| Pourquoi la lumière structurée est-elle simulée ? | pas de matériel ; les formules et l'erreur sont vérifiées numériquement, et c'est dit |
| Quelle est la limite principale du projet ? | une catégorie, 83 images de test, données 3D/vidéo synthétiques : aucune généralisation industrielle |

## 5. Règles de rédaction

1. Un chiffre sans `run_id` ne va pas dans le rapport.
2. « Meilleur » exige un critère et un intervalle de confiance.
3. Une observation qualitative est étiquetée comme telle.
4. Un résultat synthétique est étiqueté « simulation ».
5. Une limite est écrite au même endroit que le résultat qu'elle concerne, pas
   reléguée en annexe.
6. Le vocabulaire du cours est employé correctement : sur-segmentation, fermeture,
   validation aller-retour, chéirality, déroulement de phase.

## 6. Checklist avant impression

- [ ] Toutes les figures ont un numéro, une légende et une commande de génération.
- [ ] Tous les tableaux indiquent taille d'échantillon et IC.
- [ ] La section limites est présente et non vide.
- [ ] Aucune promesse de production, de certification ou de temps réel.
- [ ] Les références sont complètes (auteurs, titre, venue, année).
- [ ] Le rapport tient dans la limite de pages imposée.
- [ ] La démonstration fonctionne hors ligne, sans réseau.
