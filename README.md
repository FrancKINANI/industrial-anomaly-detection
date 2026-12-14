# Détection d'anomalies visuelles industrielles — MVTec AD `bottle`

**Projet de fin de semestre — Computer Vision, parcours IA**
**Auteur :** Julius · **Dépôt :** `industrial-anomaly-detection`
**Statut :** **M1 terminé — trois méthodes mesurées sur le test scellé, résultats et
limites dans [docs/M1_RESULTS.md](docs/M1_RESULTS.md).** M2–M5 sont `not_started` ;
l'état réel est tenu dans [docs/STATUS.md](docs/STATUS.md).

---

## 1. Le problème

Une ligne d'inspection doit écarter des produits défectueux, mais les défauts sont
rares, variés et impossibles à énumérer à l'avance. Un modèle supervisé classique
exigerait des exemples de chaque panne : c'est précisément ce qu'une usine ne peut
pas fournir.

Le projet apprend donc **l'apparence du normal** sur 209 bouteilles saines (MVTec AD,
catégorie `bottle`) puis signale et localise ce qui s'en écarte sur 83 images de test
(20 normales, 63 défectueuses : `broken_large`, `broken_small`, `contamination`).

Contrainte structurante : **aucune image, étiquette ou masque de défaut n'entre dans
l'ajustement** (features, seuils, choix d'hyperparamètres, banque de mémoire). Le test
officiel reste scellé jusqu'au gel des configurations, puis est ouvert après ce gel
(niveaux L0/L1/L2, ADR-0002). L'ouverture effective, ses écarts et ses réserves sont
consignés dans [docs/M1_RESULTS.md](docs/M1_RESULTS.md) §7.

## 2. Périmètre, ordre et état

| Notion | Décision |
|---|---|
| **Objectif** | couvrir M1 à M5 ; le périmètre n'est pas réduit à l'avance |
| **Ordre** | M1 (cœur scientifique), puis M2, M3, M4, M5, chacun time-boxé |
| **Profondeur** | déterminée par le temps disponible, pas par une réduction silencieuse |
| **État** | statut réel par module, avec preuves, dans `docs/STATUS.md` |

Les 84–90 h de la feuille de route sont une **estimation de planification**, pas une
garantie de livraison. Un module non terminé est déclaré `not_started`,
`in_progress` ou `partially_completed` ; il n'est jamais présenté comme livré.

## 3. Deux plans, une règle d'isolation

| Plan | Objet | Preuve attendue |
|---|---|---|
| **Cœur scientifique** | comparer trois méthodes : HOG/LBP local + One-Class SVM, features ResNet18 gelées, PatchCore-lite | AUROC/AP image et pixel sur le test officiel |
| **Modules pédagogiques** | couvrir les quatre chapitres du cours sur le même fil industriel | métriques propres à chaque module, sur des données dédiées |

**Règle d'isolation :** les protocoles, seuils, annotations et résultats ne circulent
jamais entre modules. Les utilitaires génériques sont partagés via `shared/` ; une
même image source peut être utilisée par deux modules si le partage est déclaré et
les protocoles indépendants. M2 ne lit jamais les masques de test de M1. Voir
[ADR-0017](docs/adr/ADR-0017-isolation-des-modules.md).

## 4. Modules

![Station d'inspection visuelle : un projet, cinq briques](docs/figures/station-inspection.svg)

[Version interactive](docs/figures/station-inspection.html) (zoom, traçage de
chemins, thème clair/sombre). Le SVG est une vue statique pour le README.

| Module | Chapitre | Techniques | Sortie principale | Statut |
|---|---|---|---|---|
| **M1 — DET** | — (cœur) | HOG/LBP local + OC-SVM, ResNet18 gelé, PatchCore-lite | score image + carte d'anomalie | `not_started` |
| **M2 — SEG** | 1. Segmentation | SLIC, RAG, fusion par seuil, K-Means | régions, score par région, ablation | `not_started` |
| **M3 — OCR** | 2. Formes et OCR | templates 40×40, filtre médian, morphologie, 1-NN | caractères + confusion + rejet | `not_started` |
| **M4 — VID** | 3. Vidéo et mouvement | différence temporelle, MOG2, KNN, Lucas-Kanade, MeanShift | masque, flot, suivi, FPS | `not_started` |
| **M5 — 3D** | 4. Vision 3D | StereoSGBM, SfM (SIFT/RANSAC), lumière structurée, ToF | profondeur / nuage, erreur en mm | `not_started` |

Ancrage industriel des modules : segmentation pour des propositions de défauts
interprétables et la mesure de taille ; OCR pour vérifier un code lot/date imprimé ;
vidéo pour l'inspection sur convoyeur et le suivi ; 3D pour les défauts géométriques
(bombement, affaissement, hauteur de bouchon) que la 2D ne mesure pas.

## 5. Comment lire ce dépôt

Deux couches, deux rôles :

| Couche | Langue | Rôle |
|---|---|---|
| [`specs/`](specs/) | anglais | **référence technique normative** : périmètre, protocole expérimental, plan d'implémentation |
| [`docs/`](docs/) | français | **documentation pédagogique et opérationnelle** : explications, protocoles de données, évaluation, reproductibilité, rapport |

En cas de contradiction, la spécification anglaise et l'ADR le plus récent
tranchent ; la documentation française est corrigée. Ce README est une **porte
d'entrée**, pas une seconde feuille de route.

| Document | Question à laquelle il répond |
|---|---|
| [docs/STATUS.md](docs/STATUS.md) | Où en est réellement chaque module ? |
| [docs/M1_RESULTS.md](docs/M1_RESULTS.md) | Qu'a réellement mesuré M1, avec quelles erreurs et quelles limites ? |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Dans quel ordre, avec quel budget, et que signifie « terminé » ? |
| [docs/DATA_PROTOCOL.md](docs/DATA_PROTOCOL.md) | Quelles données, d'où, sous quelle licence, avec quel manifeste ? |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Comment mesure-t-on chaque module, avec quelles limites ? |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Quels contrats séparent les modules, et comment un run est-il structuré ? |
| [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) | Comment reproduire un run, et avec quelles métadonnées ? |
| [docs/REPORT_OUTLINE.md](docs/REPORT_OUTLINE.md) | Comment structurer le rapport et la soutenance ? |
| [docs/EXPERIMENT_TRACKER.md](docs/EXPERIMENT_TRACKER.md) | Quels runs ont été exécutés, et qu'ont-ils conclu ? |
| [docs/COURSE_MAPPING.md](docs/COURSE_MAPPING.md) | Où chaque notion des chapitres 1–4 est-elle utilisée ? |
| [docs/adr/](docs/adr/README.md) | Pourquoi chaque décision structurante a-t-elle été prise ? |
| [specs/PROJECT_SPEC.md](specs/PROJECT_SPEC.md) | Quel est le périmètre normatif et les critères de sortie ? |
| [specs/EXPERIMENT_PLAN.md](specs/EXPERIMENT_PLAN.md) | Quel protocole exact pour chaque expérience ? |
| [specs/IMPLEMENTATION_PLAN.md](specs/IMPLEMENTATION_PLAN.md) | Dans quel ordre implémenter, avec quels tests ? |

## 6. Arborescence cible

```text
industrial-anomaly-detection/
  specs/                 # spécification scientifique (référence, anglais)
  docs/                  # documentation projet (français, ce dossier)
    adr/                 # décisions d'architecture
    figures/             # schéma d'architecture
  configs/               # un YAML par module et par run
  src/
    shared/              # io, config, seeds, logging, visualisation, métriques
    data/                # registre, manifestes, splits, générateurs synthétiques
    det/                 # M1
    seg/                 # M2
    ocr/                 # M3
    vid/                 # M4
    three_d/             # M5
    evaluation/          # loaders scellés, métriques, rapports
  outputs/runs/M1..M5/   # runs générés (jamais versionnés)
  tests/                 # intégrité, non-fuite, contrats, métriques
  README.md
```

`src/data/` et `tests/` existent (registre, manifeste, split, garde-fous). `configs/`,
`outputs/` et les dossiers de méthodes n'existent pas encore : leur contenu est
spécifié, pas implémenté.

## 7. Démarrage (quand l'implémentation commencera)

Seule la couche données est exécutable : `python -m data.build_manifest` construit le
manifeste SHA-256 et le split 167/42, et refuse tout dossier non conforme. Le reste
est décrit dans [docs/ROADMAP.md](docs/ROADMAP.md) §5 (semaine 1) et
[docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) §6.

## 8. Règles de données

- Aucune image, aucun masque, aucun checkpoint, aucun secret dans Git.
- Aucun chemin absolu dépendant de la machine dans les configurations.
- Chaque jeu est identifié par un `dataset_id` versionné, un manifeste SHA-256 et une
  licence vérifiée avant usage.
- Le test officiel n'est lu que par le module d'évaluation, après gel des réglages.
- Chaque résultat déclare `real_dataset` ou `synthetic_dataset`.

## 9. Limites assumées

- Une seule catégorie (`bottle`) ; aucune généralisation revendiquée.
- 63 images défectueuses : les métriques ont des intervalles de confiance larges.
- M3, M4 et M5 s'appuient sur des données synthétiques ; leur lien avec la ligne
  d'inspection est un **cas d'usage**, pas une validation industrielle.
- M2 mesure la localisation sur des défauts synthétiques, pas sur les défauts MVTec.
- PatchCore est visé comme **PatchCore-lite (ResNet18)**, pas comme une reproduction
  fidèle de l'article.
- Le projet est un prototype pédagogique. Il n'est ni certifié, ni déployé, ni temps
  réel.

## 10. Références

- MVTec AD — [page officielle](https://www.mvtec.com/research-teaching/datasets/mvtec-ad),
  [article](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf)
- PatchCore — [Roth et al., CVPR 2022](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf)
- SLIC — Achanta et al., *IEEE TPAMI* 34(11), 2012
- Lucas-Kanade — Lucas & Kanade, *IJCAI* 1981
- SIFT — Lowe, *IJCV* 60(2), 2004
- StereoSGBM — Hirschmüller, *IEEE TPAMI* 30(2), 2008
