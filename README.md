# Détection d'anomalies visuelles industrielles — MVTec AD `bottle`

**Projet de fin de semestre — Computer Vision, parcours IA**
**Auteur :** Julius · **Dépôt :** `industrial-anomaly-detection`
**CI :** [![CI](https://github.com/FrancKINANI/industrial-anomaly-detection/actions/workflows/ci.yml/badge.svg)](https://github.com/FrancKINANI/industrial-anomaly-detection/actions/workflows/ci.yml)
**Statut :** **M1 et M2 terminés — M1 : trois méthodes mesurées sur le test scellé ;
M2 : SLIC/RAG/fusion, score de région et ablation mesurés sur données synthétiques.
R1 — robustesse : 4 runs R1.1 de référence (calibration disjointe de l'évaluation)
et 4 runs R1 v1.0 archivés sur perturbations synthétiques (périmètre limité).
Résultats et limites dans [docs/M1_RESULTS.md](docs/M1_RESULTS.md),
[docs/M2_RESULTS.md](docs/M2_RESULTS.md),
[docs/ROBUSTNESS_RESULTS_R1_1.md](docs/ROBUSTNESS_RESULTS_R1_1.md) (R1.1) et
[docs/ROBUSTNESS_RESULTS.md](docs/ROBUSTNESS_RESULTS.md) (R1 v1.0, archive).**
M3–M5 sont `not_started` ; l'état réel est tenu dans [docs/STATUS.md](docs/STATUS.md).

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
| **Ordre** | M1 (cœur scientifique), puis M2, puis R1 (robustesse transverse), puis M3, M4, M5, chacun time-boxé |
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
| **M1 — DET** | — (cœur) | HOG/LBP local + OC-SVM, ResNet18 gelé, PatchCore-lite | score image + carte d'anomalie | `completed` * |
| **M2 — SEG** | 1. Segmentation | SLIC, RAG, fusion par seuil, K-Means | régions, score par région, ablation | `completed` |
| **M3 — OCR** | 2. Formes et OCR | templates 40×40, filtre médian, morphologie, 1-NN | caractères + confusion + rejet | `not_started` |
| **M4 — VID** | 3. Vidéo et mouvement | différence temporelle, MOG2, KNN, Lucas-Kanade, MeanShift | masque, flot, suivi, FPS | `not_started` |
| **M5 — 3D** | 4. Vision 3D | StereoSGBM, SfM (SIFT/RANSAC), lumière structurée, ToF | profondeur / nuage, erreur en mm | `not_started` |

\* M1 est `completed` avec une réserve de protocole déclarée : l'évaluation scellée a
été lue par deux processus à la suite d'un crash de configuration, seuils et choix
inchangés, hash du gel vérifié dans les deux cas. Détail dans
[docs/M1_RESULTS.md](docs/M1_RESULTS.md) §7.

**Extension R1 — robustesse (mesurée dans un périmètre synthétique).** Un jeu de
perturbations photométriques (`synth-bottle-robust-v1.1`, 476 images issues de 14 bases
sources, 28 images de calibration disjointes des 14 bases d'évaluation) et un runner
évaluent si une banque normale augmentée (84 copies perturbées ajoutées à 167 images
`fit`) améliore la robustesse de M1 et du score de région M2 aux variations
d'éclairage, de contraste, de bruit et de flou. Les 4 runs R1.1 de référence sont
enregistrés (`results/R1_1/`) ; les 4 runs R1 v1.0 restent archivés (`results/R1/`)
avec la réserve de chevauchement calibration/évaluation sur `tau_N3`. Les IC par bloc
restent indicatifs (14 bases) et rien ne prouve une robustesse industrielle : voir
[docs/ROBUSTNESS_RESULTS_R1_1.md](docs/ROBUSTNESS_RESULTS_R1_1.md) (référence),
[docs/ROBUSTNESS_RESULTS.md](docs/ROBUSTNESS_RESULTS.md) (v1.0, archive) et
[docs/ROBUSTNESS_PROTOCOL.md](docs/ROBUSTNESS_PROTOCOL.md).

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
| [docs/M2_RESULTS.md](docs/M2_RESULTS.md) | Qu'a réellement mesuré M2, et ce que la fusion détruit ? |
| [docs/ROBUSTNESS_RESULTS_R1_1.md](docs/ROBUSTNESS_RESULTS_R1_1.md) | Que mesure R1.1 (référence, calibration `tau_N3` disjointe de l'évaluation) et quelles limites ? |
| [docs/ROBUSTNESS_RESULTS.md](docs/ROBUSTNESS_RESULTS.md) | Que mesurait R1 v1.0 (archive), avec quelle réserve de chevauchement et quelles limites ? |
| [docs/ROBUSTNESS_PROTOCOL.md](docs/ROBUSTNESS_PROTOCOL.md) | Comment mesure-t-on la robustesse de M1/M2 aux perturbations lumineuses et au flou (R1) ? |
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

## 6. Arborescence

```text
industrial-anomaly-detection/
  specs/                 # spécification scientifique (référence, anglais)
  docs/                  # documentation projet (français, ce dossier)
    adr/                 # décisions d'architecture
    figures/             # schéma d'architecture
  configs/det/           # configurations M1 + gel m1_freeze.json (+ .sha256)
  configs/seg/           # configuration M2 + gel m2_freeze.json (+ .sha256)
  configs/robust/        # configuration R1 (robustesse : conditions, traitements, banque augmentée)
  .github/workflows/     # CI : pytest sur fixtures (sans dataset MVTec)
  src/
    shared/              # RunRecord : runs immuables, hash de config, métadonnées
    data/                # registre, manifestes, split, accès normal-only, synthétiques M2
    det/                 # M1 : HOG/LBP, ResNet18 1-NN, PatchCore-lite
    seg/                 # M2 : SLIC/RAG/fusion, score de région, quantize, run_m2, gel
    evaluation/          # métriques M1 + m2_metrics, gel, évaluation scellée M1, runner R1
    demo/                # démonstration hors ligne : score, verdict, carte
    # ocr/ (M3), vid/ (M4), three_d/ (M5) : spécifiés, pas encore créés
  results/               # preuves versionnées des runs cités : M1/M2/R1/R1_1 + reproductibilité
    M1/ M2/ R1/ R1_1/    # copie minimale des runs cités (config, metrics, figures...)
    reproducibility/     # requirements.lock, résultats pytest, runs CI
  outputs/               # runs complets et cache, créés à l'exécution, ignorés par Git
  tests/                 # intégrité, non-fuite, contrats, métriques, robustesse (87 tests)
  README.md
```

Existent aujourd'hui : `src/{data,det,evaluation,shared,demo,seg}`,
`src/data/synthetic/` (générateurs M2 et robustesse R1), `configs/{det,seg,robust}`,
`tests/`, `.github/workflows/ci.yml`, `data/manifests/` (manifestes et splits
M1/M2, plus `synth-bottle-robust-v1.sha256.json` et `synth-bottle-robust-v1.1.sha256.json`) et `results/` (preuves des runs cités
versionnées). `outputs/` est créé par les runs et n'est **pas versionné** ; les
sorties complètes y restent, tandis que `results/` conserve la preuve minimale
citée. Les dossiers `src/{ocr,vid,three_d}` et `configs/{ocr,vid,three_d}` restent
spécifiés, non créés : l'état réel par module est dans
[docs/STATUS.md](docs/STATUS.md).

## 7. Démarrage

Prérequis : Python 3.12 et `uv`, dataset MVTec `bottle` placé hors dépôt
(`DATA_ROOT=/chemin/data`, structure dans `docs/DATA_PROTOCOL.md`).

```bash
uv pip install --python .venv/bin/python -e ".[dev,ml,deep]"
.venv/bin/python -m pytest                   # 87 tests

# données — déjà gelées pour M1 : manifeste 355 fichiers, split 167/42
DATA_ROOT=/chemin/data .venv/bin/python -m data.build_manifest
DATA_ROOT=/chemin/data .venv/bin/python -m data.build_split

# M1 — validation normale, gel des seuils, évaluation scellée
DATA_ROOT=/chemin/data .venv/bin/python -m det.run_m1 --method hog-lbp --nu 0.1
DATA_ROOT=/chemin/data .venv/bin/python -m det.run_m1 --method resnet-nn
DATA_ROOT=/chemin/data .venv/bin/python -m det.run_m1 --method patchcore-lite
.venv/bin/python -m evaluation.freeze
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.sealed_eval

# M2 — données, validation/fusion, gel λ, puis E1–E5
DATA_ROOT=/chemin/data .venv/bin/python -m data.build_split --dataset mvtec-bottle-m2-v1 --seed 20260111
DATA_ROOT=/chemin/data .venv/bin/python -m data.synthetic.m2_defects
.venv/bin/python -m data.synthetic.geom_shapes
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e2
.venv/bin/python -m seg.freeze_m2
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e1
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e3
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e4
DATA_ROOT=/chemin/data .venv/bin/python -m seg.run_m2 --experiment e5

# démonstration hors ligne : un score, un verdict, une carte
DATA_ROOT=/chemin/data .venv/bin/python -m demo.detect \
  --image /chemin/data/mvtec/bottle/test/broken_large/000.png --method resnet-nn
```

La reproduction détaillée de M1 est dans [docs/M1_RESULTS.md](docs/M1_RESULTS.md) §9,
celle de M2 dans [docs/M2_RESULTS.md](docs/M2_RESULTS.md) §8, celle de R1.1 (référence)
dans [docs/ROBUSTNESS_RESULTS_R1_1.md](docs/ROBUSTNESS_RESULTS_R1_1.md) §7, celle de
R1 v1.0 (archive) dans [docs/ROBUSTNESS_RESULTS.md](docs/ROBUSTNESS_RESULTS.md), le
contrat général dans
[docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) §6. M3–M5 n'ont pas encore de
commande. La suite `pytest` (87 tests) tourne aussi en CI GitHub Actions
(`.github/workflows/ci.yml`) sur fixtures synthétiques, sans dataset MVTec ; les runs
CI vérifiés et les versions sont conservés dans `results/reproducibility/`. Les runs
M1/M2/R1/R1.1 complets restent locaux (dataset hors dépôt).

```bash
# R1 — robustesse (exécuté ; 4 runs finaux)
DATA_ROOT=/chemin/data .venv/bin/python -m data.synthetic.robustness
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --method hog-lbp
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --method resnet-nn
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --method patchcore-lite
DATA_ROOT=/chemin/data .venv/bin/python -m evaluation.run_robust --method m2
```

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
- R1 (robustesse) est mesuré dans un périmètre **synthétique** limité : 14 bases
  sources, perturbations photométriques et flou seulement, IC par bloc indicatifs ;
  les 84 copies augmentées ne sont pas de nouveaux échantillons indépendants. Aucune
  robustesse industrielle n'est revendiquée.
- PatchCore est visé comme **PatchCore-lite (ResNet18)**, pas comme une reproduction
  fidèle de l'article.
- Le projet est un prototype pédagogique. Il n'est ni certifié, ni déployé, ni temps
  réel. **Conclusion déclarée : le système n'est pas prêt pour une utilisation
  industrielle réelle à ce stade.** Geler M1 (ne pas relancer le test scellé ni
  chercher immédiatement un dataset plus grand), analyser honnêtement les limites de
  généralisation, puis décider d'une éventuelle acquisition de données réelles (R2 :
  multi-éclairages, caméras, catégories) sans la présenter comme acquise.

## 10. Références

- MVTec AD — [page officielle](https://www.mvtec.com/research-teaching/datasets/mvtec-ad),
  [article](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf)
- PatchCore — [Roth et al., CVPR 2022](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf)
- SLIC — Achanta et al., *IEEE TPAMI* 34(11), 2012
- Lucas-Kanade — Lucas & Kanade, *IJCAI* 1981
- SIFT — Lowe, *IJCV* 60(2), 2004
- StereoSGBM — Hirschmüller, *IEEE TPAMI* 30(2), 2008
