# Feuille de route

**Version :** 3.4 · **Statut :** planifié ; M1, M2 et R1/R1.1 terminés dans leurs périmètres déclarés, M3–M5 non commencés
**Périmètre cible :** M1–M5 + extension transverse R1 · **État réel à ce jour :** M1 `completed` (évaluation scellée mesurée, réserve déclarée), M2 `completed` (runs synthétiques et normaux enregistrés), R1 `completed` (banc synthétique v1.0 archivé + R1.1 de référence à calibration disjointe, 4 + 4 runs, limites écrites), M3–M5 `not_started`
**Hypothèse de calendrier :** 13–15 h/semaine, soutenance fin janvier — hypothèse, pas engagement ; le calendrier du §5 est indicatif, seules les dépendances du §1.1 et les preuves de sortie font foi

---

## 1. Politique de périmètre et de progression

Trois choses distinctes, à ne jamais confondre :

| Notion | Définition |
|---|---|
| **Objectif global** | couvrir M1 à M5, sans réduction préalable du périmètre |
| **Ordre d'exécution** | M1 d'abord, puis M2, puis R1 (robustesse transverse M1/M2), puis M3, M4, M5, chacun time-boxé |
| **État réel** | statut de chaque module, avec preuves, à la date de rendu |

Le temps disponible détermine la **profondeur** et le **niveau d'achèvement**, pas la
liste des modules. Si le calendrier se resserre, les modules non commencés restent
`not_started` et sont présentés comme tels ; ils ne sont ni supprimés de la
documentation, ni maquillés en livrables. Aucun résultat non obtenu n'est revendiqué.

R1 est un banc de robustesse transverse à M1 et M2 : il réutilise leurs données et
détecteurs sans modifier leurs configs gelées ni leurs résultats officiels. M3 ne
démarre qu'après l'analyse des résultats M2 et R1.

### 1.1 Dépendances réelles

Les dates ne créent aucun droit à déclarer un module terminé. Les dépendances
ci-dessous sont les conditions d'entrée effectives ; le calendrier du §5 n'est
qu'une projection indicative.

| Étape | Dépendance réelle (bloquante) | Preuve qui autorise l'étape suivante |
|---|---|---|
| M1 | split et manifeste vérifiés ; gel avant ouverture du test | 3 méthodes, L2 unique, `M1_RESULTS.md`, gel `23603f59…`, réserve déclarée |
| M2 | évaluation finale M1 enregistrée (ordre de priorité) ; split M2 indépendant | `M2_RESULTS.md`, 5 runs M2, limites synthétiques écrites |
| R1 | configs et évaluations M1/M2 gelées ; config R1 pré-déclarée | 4 runs R1.1 (référence), `ROBUSTNESS_RESULTS_R1_1.md`, limites et diversité des données ; R1 v1.0 archivé dans `results/R1/` |
| M3 | **M2 et R1 analysés** (pas seulement exécutés) | aucun travail M3 tant que cette condition n'est pas satisfaite |
| M4 | M3 livré ou `blocked` documenté | — |
| M5 | M4 livré ou `blocked` documenté | — |

Vocabulaire partagé (identique dans `PROJECT_SPEC.md`, `STATUS.md` et les ADR) :

| Statut | Signification |
|---|---|
| `not_started` | aucun travail expérimental |
| `in_progress` | travail commencé, critères de sortie non atteints |
| `partially_completed` | certaines expériences validées, d'autres manquantes |
| `completed` | critères de sortie vérifiés, preuves disponibles |
| `blocked` | une dépendance empêche la progression |

Un statut n'est valide qu'avec une preuve : commande exécutable, configuration,
résultat enregistré ou figure régénérable.

## 2. Estimation, temps disponible, engagement

| Quantité | Nature |
|---|---|
| **Estimation** (~84–90 h) | entrée de planification, révisable, pas une garantie |
| **Temps disponible** | semaines de calendrier × heures réelles par semaine |
| **Engagement** | livrer ce qui est terminé, à son statut réel, avec preuves |

Les 84–90 h ne sont ni une promesse de livraison des cinq modules, ni une condition
de validité du rendu. Un projet qui livre M1 complet et M2 `partially_completed`, en
le disant, est valide. Un projet qui annonce cinq modules et n'en prouve aucun ne
l'est pas.

## 3. Budget estimé

| Bloc | Détail | Heures |
|---|---|---|
| M1 données | registre, manifeste, split, contrôles, exploration | 5 |
| M1 HOG/LBP + OC-SVM | features locales, tuning borné, cartes de score | 7 |
| M1 ResNet18 gelé | extraction, banque de patches, scoring | 8 |
| M1 PatchCore-lite | mémoire, coreset, scoring, comparaison | 11 |
| M1 évaluation | seuils, métriques, overlays, analyse d'erreurs | 5 |
| M2 segmentation | SLIC, RAG, fusion, score de région, ablation K-Means, métriques | 6 |
| M3 OCR | templates, médian, morphologie, 1-NN, métriques | 6 |
| M4 vidéo | 3 fonds, morphologie, LK, MeanShift, métriques | 10 |
| M5 3D | SGBM, ToF, SfM, lumière structurée | 12 |
| Rapport et soutenance | rédaction, figures, répétition, nettoyage | 14 |
| **Total estimé** | | **84** |

Fourchette honnête : **84–90 h** selon les aléas (téléchargement, debug OpenCV,
reproduction). Le budget du rapport n'est pas compressible : il inclut l'analyse
d'erreurs et la vérification de reproductibilité.

R1 (banc de robustesse transverse M1/M2) n'est pas un module supplémentaire du
budget initial : son exécution et son analyse sont couvertes par la marge 84–90 h.

## 4. Ordre et time-boxes

| Ordre | Module | Time-box | Condition d'entrée | Condition de sortie (résumé) |
|---|---|---|---|---|
| 1 | **M1 — DET** | 36 h | données contrôlées, split gelé | 3 méthodes, métriques image/pixel, test ouvert une fois, erreurs analysées |
| 2 | **M2 — SEG** | 6 h | M1 évaluation finale enregistrée | SLIC/RAG/fusion, score de région, GT synthétique, ablation K-Means |
| 3 | **R1 — ROBUSTESSE** | inclus dans la marge | évaluations M1 et M2 enregistrées, config R1 pré-déclarée | 3 méthodes M1 + M2, par condition, banque `clean` vs `augmented`, IC block bootstrap, limites écrites |
| 4 | **M3 — OCR** | 6 h | M2 et R1 analysés (ou `blocked` documenté) | polices disjointes, 1-NN, robustesse bruit/rotation, taux de rejet |
| 5 | **M4 — VID** | 10 h | M3 livré ou `blocked` documenté | 3 fonds, LK + FB, MeanShift, scénarios d'échec, FPS |
| 6 | **M5 — 3D** | 12 h | M4 livré ou `blocked` documenté | SGBM, SfM, lumière structurée, ToF, erreurs en unités déclarées |

Les modules n'ont pas de dépendance logicielle entre eux : l'ordre est une priorité,
pas une contrainte technique. On ne commence pas M2 avant que M1 ait produit son
évaluation finale, ni M3 avant l'analyse de M2 et R1, pour ne pas déplacer le temps
du cœur scientifique. R1 ne modifie ni les configs gelées ni les résultats officiels
M1/M2.

## 5. Calendrier indicatif (6 semaines de production + 1 semaine tampon)

Le calendrier est **indicatif et subordonné au §1.1** : une semaine peut glisser et
aucune date ne remplace une preuve de sortie. Si le temps se resserre, les modules
non commencés restent `not_started` et sont déclarés comme tels. Ce qui ne glisse
pas : M1 est clos avant le démarrage des modules, le gel précède l'ouverture du test,
et M3 ne démarre qu'après l'analyse de M2 et R1. La semaine tampon n'est pas comptée
dans l'estimation de 84–90 h ; elle absorbe les aléas ou prolonge le rapport.

**État au 2026-12-24 :** semaines 1 à 4 réalisées dans leurs périmètres déclarés
(M1 clos avec réserve, M2 clos dans son périmètre synthétique, R1 clos dans son
périmètre synthétique) ; la suite du calendrier (M3–M5) reste une projection non
commencée — `not_started` — et ne démarre qu'après l'analyse de M2 et R1.

### Semaine 1 — M1 données et baseline (14 h)

- Environnement, versions, `pyproject.toml`, structure `src/`.
- Téléchargement MVTec, placement hors dépôt, manifeste + compteurs + SHA-256.
- Split déterministe 167/42, test de régénération, garde-fou anti-fuite.
- Exploration : luminance, histogrammes, dimensions ; **aucun accès aux défauts de test**.
- M1 : HOG/LBP locaux, scaler, One-Class SVM, carte de patches.
- M1 : distribution des scores sur la validation normale (sans test).

**Preuve :** manifeste validé, split régénéré à l'identique, baseline M1 enregistrée.

### Semaine 2 — M1 features profondes (14 h)

- M1 : ResNet18 gelé, banque de patches normaux, scoring NN.
- M1 : mémoire PatchCore-lite, coreset déterministe, scoring, coût mémoire.
- Profilage temps et mémoire sur le matériel déclaré.

**Preuve :** trois méthodes M1 exécutables, runs `exploratory`/`validation`.

### Semaine 3 — M1 gel et évaluation scellée (14 h)

- Gel des configs, des seuils image et pixel, hash et date.
- **Une** évaluation sur le test officiel (L2) : métriques, IC bootstrap, overlays.
- Analyse d'erreurs : faux positif, défaut manqué, bonne localisation.
- `STATUS.md` : M1 `completed` ou `partially_completed` avec manques nommés.

**Preuve :** run `final` M1, `metrics.json`, `per_item.csv`, figures, analyse.

### Semaine 4 — M2 et R1 (14 h)

- M2 : SLIC + RAG + fusion, courbe $N(\lambda)$ sur images normales, score de région,
  GT synthétique, métriques, ablation K-Means.
- R1 : exécuter le banc `synth-bottle-robust-v1.1` (perturbations photométriques et
  flou, calibration `tau_N3` disjointe de l'évaluation), comparer banque `clean`
  (167 images) et `augmented` (251 images) pour les 3 méthodes M1 et M2, IC par block
  bootstrap, limites écrites ; R1 v1.0 reste archivé avec sa réserve de chevauchement.

**Preuve :** runs M2 et R1/R1.1 enregistrés, figures et tableaux ; analyse M2/R1
disponible avant le démarrage de M3.

### Semaine 5 — M3 et début M4 (14 h)

- M3 : templates, médian, morphologie, 1-NN, robustesse, rejet.
- M4 : générateur convoyeur, différence temporelle, MOG2, KNN, IoU.

**Preuve :** M3 complet ; M4 en cours.

### Semaine 6 — fin M4, M5 et rapport (14 h)

- M4 : LK + EPE, MeanShift, scénarios d'échec, FPS.
- M5 : paires stéréo synthétiques, StereoSGBM, ToF, SfM, lumière structurée ;
  erreurs dans les unités déclarées.
- Rapport : sections mesurées, figures, limites.
- Mise à jour finale de `STATUS.md` et `EXPERIMENT_TRACKER.md`.

**Preuve :** M4 complet ; M5 mesuré ou statut réel déclaré ; rapport en cours de
relecture.

### Semaine 7 — tampon, reproduction, soutenance

- Absorber le retard d'un module, sans déplacer le gel M1 déjà effectué.
- Reproduction en environnement propre, checklist `REPRODUCIBILITY.md`.
- Relecture du rapport, répétition de la soutenance, démonstration hors ligne.
- `STATUS.md` final : chaque module à son état réel.

**Preuve :** dépôt livrable, rapport, soutenance répétée.

## 6. Niveaux de profondeur (au lieu d'un ordre de sacrifice)

Il n'y a **pas** de liste de modules à supprimer. Si le temps manque, on réduit
d'abord les variantes optionnelles **à l'intérieur** du module courant, puis on laisse
les modules suivants `not_started`.

| Module | Noyau non compressible (statut `partially_completed` possible) | Extensions qui font passer à `completed` |
|---|---|---|
| M1 | 3 méthodes, split, seuils, métriques image/pixel, 1 évaluation scellée | IC bootstrap, résultats par type de défaut, ablations, coûts complets |
| M2 | SLIC + RAG + fusion, score de région, GT synthétique, 1 métrique de localisation | courbe $\lambda$ complète, ASA/UE sur GT géométrique, ablation K-Means |
| R1 (extension M1/M2) | 4 runs R1 (3 M1 + M2), métriques par condition, banque `clean` vs `augmented` | block bootstrap par source, traitements test-time déclarés, limites écrites |
| M3 | templates disjoints, 1-NN, accuracy + matrice de confusion | robustesse bruit/rotation, top-3, taux de rejet |
| M4 | 3 fonds comparés, IoU, 1 scénario d'échec | LK + EPE, MeanShift + IoU suivi, 5 scénarios, FPS |
| M5 | SGBM + une autre modalité (ToF ou lumière structurée) | les quatre modalités, erreurs par distance, SfM complet |

**Jamais retiré, quel que soit le temps :** split déterministe, non-fuite, évaluation
scellée, seuils gelés, analyse d'erreurs, distinction réel/synthétique, run enregistré.

## 7. Jalons de vérification

| Jalon | Critère de passage | Preuve attendue |
|---|---|---|
| J1 — données | compteurs conformes, split régénéré à l'identique | `manifest.json`, `split.json`, test vert |
| J2 — M1 baseline | scores normaux calculés sans accès test | run `M1/` avec `metrics.json` partiel |
| J3 — M1 complet | trois méthodes, contrats identiques, coûts mesurés | 3 runs + tableau comparatif |
| J4 — gel | configs hashées, seuils figés, test non lu | `frozen: true`, hash, date |
| J5 — évaluation | test ouvert une fois, métriques + IC | `metrics.json`, `per_item.csv`, figures |
| J6 — modules | chaque module livré a métriques + figure + commande | `STATUS.md` + runs M2–M5 |
| J6-R1 — robustesse | 4 runs R1.1 (référence) + 4 runs R1 v1.0 archivés, métriques par condition, IC par bloc, limites écrites | `results/R1_1/` et `results/R1/` (copies versionnées), `outputs/runs/R1/`, `docs/ROBUSTNESS_RESULTS_R1_1.md`, `docs/ROBUSTNESS_RESULTS.md`, `STATUS.md` |
| J7 — livraison | reproduction propre, rapport relu, soutenance répétée | checklist `REPRODUCIBILITY.md` |

## 8. Risques

| Risque | Probabilité | Impact | Réponse |
|---|---|---|---|
| Licence/téléchargement MVTec | moyenne | élevé | vérifier la page officielle avant de planifier finement |
| SGBM instable sur surfaces sans texture | haute | moyen | inclure une zone non texturée et documenter l'échec |
| SfM sensible au choix des vues | haute | moyen | 2 vues contrôlées, erreurs angulaires, pas de mètres |
| Déroulement de phase fragile | moyenne | moyen | commencer par 3 fréquences contrôlées, bruit déclaré |
| Dérive du périmètre | moyenne | élevé | statut réel par module ; aucune réduction silencieuse |
| Résultats M1 décevants | moyenne | faible | un résultat honnête et analysé vaut mieux qu'un chiffre gonflé |
| Surinterprétation de R1 | moyenne | moyen | R1/R1.1 = perturbations synthétiques de 14 bases, pas de nouvelles acquisitions ; IC par bloc indicatifs ; limites écrites ; R1.1 corrige le chevauchement de calibration sans changer les AUROC/AP |
| Confusion augmentation / nouvelles données | moyenne | moyen | R1 distingue 84 variantes de sources `fit` de vrais échantillons indépendants ; aucune généralisation revendiquée |
| Temps insuffisant | haute | moyen | profondeur réduite, modules non commencés déclarés `not_started` |

## 9. Après la soutenance (phase B)

Non conditionné à la note : modularisation complète, API REST, interface moderne
(hors Streamlit), tests étendus, benchmarks latence/mémoire, ONNX mesuré, support
progressif d'autres catégories. Voir `specs/PROJECT_SPEC.md` §4.

## 10. Règle de vérité

Aucun jalon ne se valide sur une impression visuelle. Un jalon est atteint quand un
fichier de sortie le prouve et qu'une commande le régénère. Un module est `completed`
quand ses critères de sortie sont vérifiés, pas quand son code « tourne ».
