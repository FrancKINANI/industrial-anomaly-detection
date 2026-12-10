# Feuille de route

**Version :** 1.0 · **Statut :** planifié, non exécuté
**Hypothèse de départ :** 13–15 h/semaine, soutenance vers la fin janvier.

---

## 1. Contrainte honnête

Le cahier des charges initial prévoyait 40–60 h pour le seul cœur M1 (trois
méthodes, évaluation, analyse d'erreurs, démonstration). Ajouter quatre modules de
cours **ne rentre pas** dans ce budget : le total réaliste est de l'ordre de 80–90 h.

Trois scénarios, à trancher maintenant :

| Scénario | Durée | Contenu | Verdict |
|---|---|---|---|
| A — 4 semaines, 15 h/sem | 60 h | M1 complet + M2 et M4 en version courte | défendable mais deux chapitres seulement |
| **B — 6 semaines, 14 h/sem** | **84 h** | **M1 complet + M2–M5 en profondeur minimale** | **recommandé** |
| C — 8 semaines et plus | 110 h | tout en profondeur nominale, SfM et lumière structurée complets | si la date de soutenance le permet |

Le reste de ce document décrit le scénario B.

## 2. Budget horaire

| Bloc | Détail | Heures |
|---|---|---|
| M1 données | registre, manifeste, split, contrôles, exploration | 5 |
| M1 HOG/LBP + OC-SVM | features, tuning borné, cartes de score | 7 |
| M1 ResNet18 gelé | extraction, banque de patches, scoring | 8 |
| M1 PatchCore | mémoire, coreset, scoring, comparaison | 11 |
| M1 évaluation | seuils, métriques, overlays, analyse d'erreurs | 5 |
| M2 segmentation | SLIC, RAG, fusion, ablation K-Means, métriques | 6 |
| M3 OCR | templates, médian, morphologie, 1-NN, métriques | 6 |
| M4 vidéo | 3 fonds, morphologie, LK, MeanShift, métriques | 10 |
| M5 3D | SGBM, ToF, SfM, lumière structurée | 12 |
| Rapport et soutenance | rédaction, figures, répétition, nettoyage | 14 |
| **Total** | | **84** |

## 3. Plan semaine par semaine

### Semaine 1 — socle et segmentation (14 h)

- Environnement, versions, `pyproject.toml`, structure `src/`.
- Téléchargement MVTec, placement hors dépôt, manifeste + compteurs + SHA-256.
- Split déterministe, test de régénération, `test_no_leakage.py` vide mais branché.
- Exploration : luminance, histogrammes, dimensions, lecture des masques **sans
  modèle**.
- M2 : SLIC + RAG + fusion, courbe $N(\lambda)$ sur images normales.

**Sortie :** manifeste validé, split gelé, premières figures SLIC/RAG.

### Semaine 2 — baseline classique et OCR (14 h)

- M1 : HOG + LBP sur tuiles, scaler, One-Class SVM, cartes de score.
- M1 : distribution des scores sur la validation normale (sans test).
- M3 : générateur de templates, normalisation 40×40, médian, morphologie, 1-NN.
- M3 : matrice de confusion sur polices disjointes.

**Sortie :** première méthode M1 complète, OCR fonctionnel avec métriques.

### Semaine 3 — représentation profonde et mouvement (14 h)

- M1 : ResNet18 gelé, extraction par lots, banque de patches normaux, scoring NN.
- M4 : générateur de séquence convoyeur à vérité terrain.
- M4 : différence temporelle, MOG2, KNN + morphologie ; IoU par frame.

**Sortie :** deux méthodes M1, comparaison des trois fonds M4.

### Semaine 4 — PatchCore et flot optique (14 h)

- M1 : mémoire PatchCore, coreset déterministe, scoring, coût mémoire.
- M4 : Shi-Tomasi + Lucas-Kanade + validation aller-retour, EPE.
- M4 : MeanShift sur histogramme HSV, IoU de suivi.

**Sortie :** trois méthodes M1, M4 complet.

### Semaine 5 — 3D et ablation (14 h)

- M2 : ablation K-Means (perte de contraste LAB), score par région.
- M5 : paires stéréo synthétiques, StereoSGBM, bad-pixel rate.
- M5 : ToF simulé, rétroprojection, RMSE du nuage.
- M5 : SfM (SIFT, ratio de Lowe, $E$, RANSAC, triangulation), erreurs angulaires.

**Sortie :** M5 stéréo + ToF + SfM, M2 complet.

### Semaine 6 — gel, évaluation scellée, livraison (14 h)

- Gel des configs et des seuils (validation normale uniquement).
- **Une** évaluation sur le test officiel ; métriques, IC bootstrap, overlays.
- M5 : lumière structurée (franges, déroulement, RMSE mm) — dégradée si retard.
- Analyse d'erreurs, rapport, README, répétition de soutenance.
- Reproduction en environnement propre.

**Sortie :** dépôt livrable, rapport, démonstration hors ligne.

## 4. Ordre de sacrifice (à appliquer sans négocier)

Si le temps manque, on retire dans cet ordre — jamais l'évaluation scellée.

1. **SfM complet** → démonstration analytique sur 2 vues, sans ajustement de
   faisceaux (déjà hors périmètre).
2. **Lumière structurée** → une seule fréquence, déroulement par code de Gray
   simplifié, une carte de hauteur.
3. **PatchCore** → sous-échantillonnage aléatoire documenté au lieu du coreset
   k-center, avec écart explicite à la référence.
4. **M2 fusion** → SLIC + RAG sans courbe $\lambda$ complète.
5. **M3 polices** → 4 polices au lieu de 8, matrice de confusion conservée.
6. **M4 MeanShift** → suivi par barycentre de masque, documenté comme simplification.
7. **Tuning** → suppression de toute comparaison d'hyperparamètres non indispensable.

**Jamais retiré :** split déterministe, non-fuite, évaluation sur test scellé,
intervalles de confiance, analyse d'erreurs.

## 5. Jalons de vérification

| Jalon | Critère de passage |
|---|---|
| J1 — données | compteurs conformes, split régénéré à l'identique |
| J2 — M1 baseline | scores normaux stables, aucun accès test |
| J3 — M1 complet | trois méthodes, contrats identiques, coûts mesurés |
| J4 — modules | chaque module produit métriques + figure |
| J5 — gel | configs hashées, seuils figés, test non lu |
| J6 — livraison | reproduction propre, rapport relu, soutenance répétée |

## 6. Risques

| Risque | Probabilité | Impact | Réponse |
|---|---|---|---|
| Téléchargement/licence MVTec | moyenne | élevé | vérifier la page officielle avant toute planification fine |
| SGBM instable sur surfaces sans texture | haute | moyen | inclure une zone non texturée et documenter l'échec |
| SfM sensible au choix des vues | haute | moyen | 2 vues contrôlées, rapport d'erreur angulaire, pas de mètres |
| Déroulement de phase fragile | moyenne | moyen | commencer par une seule fréquence, bruit contrôlé |
| Dérive du périmètre | haute | élevé | ordre de sacrifice §4 appliqué sans discussion |
| Résultats M1 décevants | moyenne | faible | un résultat honnête et analysé vaut mieux qu'un chiffre gonflé |

## 7. Après la soutenance (phase B)

Non conditionné à la note : modularisation complète, API REST, interface moderne
(hors Streamlit), tests étendus, benchmarks latence/mémoire, ONNX mesuré, support
progressif d'autres catégories. Voir `specs/PROJECT_SPEC.md` §4.

## 8. Règle de vérité

Aucun jalon ne se valide sur une impression visuelle. Un jalon est atteint quand un
fichier de sortie le prouve et qu'une commande le régénère.
