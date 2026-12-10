# Détection d'anomalies visuelles industrielles — MVTec AD `bottle`

**Projet de fin de semestre — Computer Vision, parcours IA**
**Auteur :** Julius · **Dépôt :** `industrial-anomaly-detection`
**Statut :** spécification v2.0 — aucun code, aucune donnée, aucun résultat mesuré à ce stade (cf. D-12).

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
officiel reste scellé jusqu'au gel des configurations.

## 2. Deux plans, une règle d'isolation

| Plan | Objet | Preuve attendue |
|---|---|---|
| **Cœur scientifique** | comparer trois méthodes de détection d'anomalies : HOG/LBP + One-Class SVM, features ResNet18 gelées, PatchCore | AUROC/AP image et pixel sur le test officiel |
| **Modules pédagogiques** | couvrir les quatre chapitres du cours sur le même fil industriel | métriques propres à chaque module, sur des données dédiées |

**Règle de non-interférence :** un module ne lit jamais le test scellé du cœur, ne
partage ni seuil ni feature, et possède son propre jeu de données et son propre
protocole. Les résultats du cœur ne dépendent donc jamais de l'état d'avancement des
modules. Voir [ADR-0017](docs/adr/ADR-0017-isolation-des-modules.md).

## 3. Modules

![Station d'inspection visuelle : un projet, cinq briques](docs/figures/station-inspection.svg)

[Version interactive](docs/figures/station-inspection.html) (zoom, traçage de
chemins, thème clair/sombre). Le SVG est une vue statique pour le README.

| Module | Chapitre | Techniques | Sortie principale |
|---|---|---|---|
| **M1 — DET** | — (cœur) | HOG/LBP + OC-SVM, ResNet18 gelé, PatchCore | score image + carte d'anomalie |
| **M2 — SEG** | 1. Segmentation | SLIC, RAG, fusion par seuil, K-Means | régions, score par région, ablation quantification |
| **M3 — OCR** | 2. Formes et OCR | templates 40×40, filtre médian, morphologie, 1-NN | chaîne de caractères + confiance |
| **M4 — VID** | 3. Vidéo et mouvement | différence temporelle, MOG2, KNN, Lucas-Kanade, MeanShift | masque de mouvement, flot, trajectoire |
| **M5 — 3D** | 4. Vision 3D | StereoSGBM, SfM (SIFT/RANSAC), lumière structurée, ToF | profondeur / nuage de points, erreur en mm |

Ancrage industriel des modules : segmentation pour des propositions de défauts
interprétables et la mesure de taille ; OCR pour vérifier un code lot/date imprimé ;
vidéo pour l'inspection sur convoyeur et le suivi ; 3D pour les défauts géométriques
(bombement, affaissement, hauteur de bouchon) que la 2D ne mesure pas.

## 4. Documentation

| Document | Question à laquelle il répond |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Comment le code est-il organisé, et quels contrats séparent les modules ? |
| [docs/COURSE_MAPPING.md](docs/COURSE_MAPPING.md) | Où chaque notion des chapitres 1–4 est-elle utilisée, et pourquoi ? |
| [docs/DATA_PROTOCOL.md](docs/DATA_PROTOCOL.md) | Quelles données, d'où, sous quelle licence, avec quel manifeste ? |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Comment mesure-t-on chaque module, avec quelles limites statistiques ? |
| [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) | Comment reproduire un run à l'identique ? |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Qu'est-ce qui est livré quand, et qu'est-ce qu'on sacrifie si le temps manque ? |
| [docs/REPORT_OUTLINE.md](docs/REPORT_OUTLINE.md) | Comment structurer le rapport et la soutenance, avec quelles figures ? |
| [docs/adr/](docs/adr/README.md) | Pourquoi chaque décision structurante a-t-elle été prise ? |
| [specs/](specs/) | Spécification scientifique d'origine (anglais) : périmètre, protocole, plan d'expériences |

## 5. Arborescence cible

```text
industrial-anomaly-detection/
  specs/                 # spécification scientifique (référence, anglais)
  docs/                  # documentation projet (français, ce dossier)
    adr/                 # décisions d'architecture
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
  outputs/               # runs générés (jamais versionnés)
  tests/                 # contrôles d'intégrité, de non-fuite et de contrats
  README.md
```

Les dossiers `configs/`, `src/`, `outputs/` et `tests/` **n'existent pas encore** :
la présente version est documentaire. Leur contenu est spécifié, pas implémenté.

## 6. Démarrage

Rien n'est exécutable à ce stade. La séquence prévue, après validation de cette
spécification, est :

1. créer l'environnement et vérifier les versions (voir `REPRODUCIBILITY.md`) ;
2. télécharger MVTec AD `bottle` conformément à sa licence et le placer hors du dépôt ;
3. construire le manifeste et le split déterministe ;
4. dérouler le plan de la semaine 1 de `ROADMAP.md`.

## 7. Règles de données

- Aucune image, aucun masque, aucun checkpoint, aucun secret dans Git.
- Aucun chemin absolu dépendant de la machine dans les configurations.
- Chaque jeu de données est identifié par un `dataset_id` versionné, un manifeste
  SHA-256 et une licence vérifiée avant usage.
- Le test officiel n'est lu que par le module d'évaluation, après gel des réglages.

## 8. Limites assumées

- Une seule catégorie (`bottle`) ; aucune généralisation revendiquée.
- 63 images défectueuses : les métriques ont des intervalles de confiance larges.
- Les modules M3, M4 et M5 s'appuient sur des données synthétiques ou des jeux
  publics ; leur lien avec la ligne d'inspection est un **cas d'usage**, pas une
  validation industrielle.
- Le projet est un prototype pédagogique. Il n'est ni certifié, ni déployé, ni
  temps réel.

## 9. Références

- MVTec AD — [page officielle](https://www.mvtec.com/research-teaching/datasets/mvtec-ad),
  [article](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf)
- PatchCore — [Roth et al., CVPR 2022](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf)
- SLIC — Achanta et al., *IEEE TPAMI* 34(11), 2012
- Lucas-Kanade — Lucas & Kanade, *IJCAI* 1981
- SIFT — Lowe, *IJCV* 60(2), 2004
- StereoSGBM — Hirschmüller, *IEEE TPAMI* 30(2), 2008
