# Protocole de données

**Version :** 3.3 · **Statut :** spécifié ; données M1 et M2 générées, validées et utilisées par leurs runs ; jeu de robustesse R1 v1.0 archivé et R1.1 généré, manifesté et évalué (4 + 4 runs) ; M3–M5 non générées
**Décisions liées :** [ADR-0002](adr/ADR-0002-normal-only-test-scelle.md),
[ADR-0004](adr/ADR-0004-split-et-seuil.md),
[ADR-0017](adr/ADR-0017-isolation-des-modules.md)

---

## 1. Principes

1. **Un module, un registre.** Chaque jeu est déclaré par un `dataset_id` versionné ;
   aucun module ne devine un chemin.
2. **Rien dans Git.** Images, masques, poids, caches et sorties sont exclus.
3. **Intégrité vérifiée.** Chaque jeu possède un manifeste de fichiers et de SHA-256 ;
   une différence bloque le run.
4. **Licence connue avant usage.** Une donnée dont la licence n'est pas vérifiée
   n'entre pas dans le projet.
5. **Deux étiquettes, jamais mélangées.** Chaque expérience déclare
   `real_dataset` ou `synthetic_dataset`. Un résultat synthétique n'est jamais
   présenté comme une performance industrielle.
6. **Séparation des rôles.** Les données d'ajustement, de calibration et
   d'évaluation sont distinctes et déclarées ; le test M1 suit les niveaux L0/L1/L2
   de l'ADR-0002.

## 2. Registre

```yaml
# data/registry.yaml (extrait)
datasets:
  mvtec-bottle-v1:
    source: mvtec_ad
    version: "1.0"
    license: CC-BY-NC-SA-4.0
    root: ${DATA_ROOT}/mvtec/bottle
    counts: {train_good: 209, test_good: 20, test_defect: 63}
    defect_dirs: {broken_large: 20, broken_small: 22, contamination: 21}
    seed: 20260110
    manifest: data/manifests/mvtec-bottle-v1.sha256.json
    modules: [M1]
    access: sealed_test          # L0/L1/L2 pour M1

  mvtec-bottle-m2-v1:
    source: mvtec_ad + generated
    version: "1.0"
    license: CC-BY-NC-SA-4.0
    root: ${DATA_ROOT}/mvtec/bottle
    generator: src/data/synthetic/m2_defects.py
    seed: 20260112
    manifest: data/manifests/mvtec-bottle-m2-v1.sha256.json
    modules: [M2]
    access: module_eval

  synth-seg-geom-v1:
    source: generated
    version: "1.0"
    license: internal
    root: data/synthetic/geom
    generator: src/data/synthetic/geom_shapes.py
    seed: 20260113
    manifest: data/manifests/synth-seg-geom-v1.sha256.json
    modules: [M2]
    access: module_eval

  synth-bottle-robust-v1:
    source: mvtec_ad + generated
    version: "1.0"
    license: CC-BY-NC-SA-4.0
    root: outputs/datasets/synth-bottle-robust-v1
    generator: src/data/synthetic/robustness.py
    seed: 20260131
    manifest: data/manifests/synth-bottle-robust-v1.sha256.json
    modules: [M1, M2]
    access: module_eval

  synth-bottle-robust-v1.1:
    source: mvtec_ad + generated
    version: "1.1"
    license: CC-BY-NC-SA-4.0
    root: outputs/datasets/synth-bottle-robust-v1.1
    generator: src/data/synthetic/robustness.py
    seed: 20260131
    manifest: data/manifests/synth-bottle-robust-v1.1.sha256.json
    modules: [M1, M2]
    access: module_eval

  synth-glyphs-v1:
    source: generated
    license: internal
    root: data/synthetic/glyphs
    generator: src/data/synthetic/glyphs.py
    seed: 20260114
    modules: [M3]
```

Règles de validation :

- `root` est relatif ou utilise `DATA_ROOT` ; aucun chemin absolu machine ;
- les compteurs déclarés sont comparés aux compteurs observés à chaque chargement ;
- un `dataset_id` sans licence vérifiée provoque une erreur, pas un avertissement ;
- un module ne peut référencer un `dataset_id` que si le registre le déclare pour lui.

Valeurs de `access` :

| Valeur | Signification |
|---|---|
| `sealed_test` | M1 : test officiel soumis aux niveaux L0/L1/L2 |
| `module_eval` | split d'évaluation propre au module, jamais utilisé pour l'ajustement |
| `train_only` | matière première normale, sans rôle d'évaluation |

## 3. Format du manifeste

Chaque manifeste est un JSON versionné, écrit par le constructeur :

```json
{
  "dataset_id": "mvtec-bottle-v1",
  "version": "1.0",
  "source": "mvtec_ad",
  "license": "CC-BY-NC-SA-4.0",
  "created_utc": "2026-12-12T10:00:00Z",
  "builder": "src.data.manifest",
  "seed": 20260110,
  "counts": {"train_good": 209, "test_good": 20, "test_defect": 63},
  "splits": {
    "fit": {"count": 167, "sha256": "..."},
    "normal_val": {"count": 42, "sha256": "..."}
  },
  "files": [
    {"path": "train/good/000.png", "sha256": "...", "bytes": 123456}
  ],
  "warnings": []
}
```

Le hash du manifeste est enregistré dans chaque run. Un manifeste modifié sans
changement de `dataset_id`/`version` invalide la comparaison des runs.

## 4. M1 — MVTec AD `bottle` (`real_dataset`)

### 4.1 Source, licence, structure

- Source : MVTec AD, catégorie `bottle`, page officielle et article cités en §11.
- Licence : **CC BY-NC-SA 4.0**, usage non commercial, **non redistribuable**. Aucune
  image ni masque dans le dépôt ; le README décrit le placement.
- Structure attendue :

```text
bottle/
  train/good/                 # 209 images normales — seul matériel d'ajustement
  test/good/                  # 20 images normales
  test/broken_large/          # 20 images
  test/broken_small/          # 22 images
  test/contamination/         # 21 images
  ground_truth/<type>/        # masques binaires des défauts
```

- Compteurs officiels : 209 / 20 / 20 / 22 / 21, soit 292 images et 63 défauts.
  Les 209 `train/good` et 20 `test/good` sont donc le matériel normal total
  (229 images normales) ; le test officiel M1 en contient 20.
- Cadrage et taille : images RGB 900 × 900 px, vue de dessus de bouteilles sur fond
  unique, sans variation multi-caméra/multi-éclairage dans le jeu source.
- Dimensions et format vérifiés au chargement (PNG, RGB) ; toute image illisible
  bloque le run.

### 4.2 Split interne

- Sur les 209 images de `train/good` : 167 ajustement, 42 validation normale.
- Tirage sans remise, noms triés avant tirage, `seed = 20260110`.
- Listes persistées dans `data/manifests/mvtec-bottle-v1-split.json` avec seed et
  hash ; un test vérifie que deux constructions successives sont identiques.
- La validation est **normale uniquement** ; elle sert à la calibration du seuil et
  à un nombre borné de choix. Elle n'est jamais un test indépendant.

### 4.3 Niveaux d'accès au test

| Niveau | Phase | Autorisé |
|---|---|---|
| **L0** | avant gel | contrôles d'intégrité seulement : dossiers, compteurs, dimensions, SHA-256. **Aucune** consultation des défauts ni des masques. |
| **L1** | gel | configs et seuils hashés ; le test reste fermé. |
| **L2** | évaluation finale, une fois | lecture des images et masques ; métriques, overlays, analyse d'erreurs. |

Après L2, toute modification motivée par les résultats crée un run `exploratory` ; le
run `final` reste la référence.

### 4.4 Interdits outillés

- Lire un masque de `ground_truth/` avant L2.
- Utiliser le nom du dossier de défaut comme entrée du modèle.
- Recalculer des features sur le test et s'en servir pour un réglage.
- Déplacer une image de test dans l'ajustement, même « temporairement ».
- Choisir un seuil ou un paramètre sur le test.

Contrôles : `tests/test_no_leakage.py`, `tests/test_contracts.py`,
`tests/test_splits.py`.

## 5. M2 — segmentation (`real_dataset` + `synthetic_dataset`)

### 5.1 Principe

M2 utilise des **images normales** MVTec `train/good` comme matière première. Il ne
lit jamais le test M1 ni ses masques. Les annotations de M2 sont **synthétiques** :
elles sont générées à partir des images normales, avec un masque exact connu.

### 5.2 Split M2

- Split propre, indépendant de celui de M1 : 209 images `train/good`, 167 pour le
  modèle normal de régions, 42 pour l'évaluation par défauts synthétiques.
- `seed = 20260111` (différent de M1), noms triés, listes persistées dans
  `data/manifests/mvtec-bottle-m2-v1-split.json` (hashes `fit` et `normal_val`).
- Reproduction du split : `DATA_ROOT=/chemin/data python -m data.build_split
  --dataset mvtec-bottle-m2-v1 --seed 20260111` (l'option `--seed` est explicite ;
  le split M1 reste `20260110`).
- L'évaluation M2 porte donc sur 42 images de base × 3 types de défaut = **126
  images synthétiques**. Aucune de ces annotations n'est utilisée pour ajuster le
  modèle normal.
- Les images sources M2 proviennent exclusivement de `train/good` ; certaines peuvent
  aussi appartenir au split M1 (fit ou validation), ce qui est autorisé : le partage
  porte sur des images **normales**, pas sur des annotations, seuils ou résultats.

### 5.3 Défauts synthétiques et masque exact

| Type | Forme | Taille | Contraste cible | Paramètres |
|---|---|---|---|---|
| `scratch` | segment fin, orientation aléatoire | largeur 1–3 px, longueur 30–150 px | $\Delta E_{76}$ 10–30 | position, angle, couleur |
| `blob` | ellipse pleine | grand axe 8–40 px | $\Delta E_{76}$ 10–30 | position, excentricité |
| `tint` | région basse fréquence | 40–120 px | $\Delta E_{76}$ 5–15 (subtil) | position, gaussian blob |

- Génération sur les images en résolution native ; masque binaire exact, sans
  anticrénelage (le masque de vérité est l'ensemble des pixels modifiés).
- `seed = 20260112` ; une image peut recevoir un seul défaut par variante.
- Le manifeste enregistre image source, type, paramètres, hash du masque.
- Sorties non versionnées : images et masques dans
  `outputs/datasets/mvtec-bottle-m2-v1/` ; manifeste versionné
  `data/manifests/mvtec-bottle-m2-v1.sha256.json` (126 entrées, compteurs par type
  et `split_seed`). Commande :
  `DATA_ROOT=/chemin/data python -m data.synthetic.m2_defects`.

### 5.4 Qualité de segmentation : vérité terrain limitée

MVTec ne fournit pas de segmentation objet/part. Le protocole distingue :

1. **Jeu synthétique géométrique** (`synth-seg-geom-v1`, 100 images 512×512, formes
   et textures dont les frontières sont connues, `seed = 20260113`) : c'est le seul
   support des métriques ASA, compactness et undersegmentation error. Fichiers
   générés dans `data/synthetic/geom/` (ignoré par Git), manifeste versionné
   `data/manifests/synth-seg-geom-v1.sha256.json` (200 fichiers hashés) ; commande
   `.venv/bin/python -m data.synthetic.geom_shapes`.
2. **Images MVTec normales** : compacité et stabilité des régions seulement. Aucune
   ASA/UE n'est revendiquée sur ces images.
3. **Défauts synthétiques** : localisation (AUROC/AP pixel, précision/rappel des
   propositions) contre les masques exacts.

### 5.5 Étiquetage

- Les images de base sont `real_dataset` (MVTec).
- Les annotations et les images à défaut synthétique sont `synthetic_dataset`.
- Chaque tableau de résultats M2 porte les deux étiquettes et la phrase : « la
  localisation est mesurée sur des défauts synthétiques, pas sur les défauts MVTec ».

### 5.6 R1 — jeux de robustesse `synth-bottle-robust-v1.1` (référence) et `synth-bottle-robust-v1` (archive)

- Dérivé **exclusivement** du split M2 (`mvtec-bottle-m2-v1`, seed `20260111`) et des
défauts synthétiques M2 (seed `20260112`) : aucune image ni aucun masque du test M1.
- Deux versions de même contenu image/masque (mêmes 770 hashes de fichiers) :
  - **`synth-bottle-robust-v1.1`** (version `1.1`, référence) : manifeste
    `data/manifests/synth-bottle-robust-v1.1.sha256.json` (357 121 octets), qui
    déclare 14 `eval_bases` et 28 `calibration_bases` disjointes, union = 42
    `normal_val` ; config `configs/robust/r1_1_config.yaml` ; preuves dans
    `results/R1_1/` ;
  - **`synth-bottle-robust-v1`** (version `1.0`, archive) : manifeste
    `data/manifests/synth-bottle-robust-v1.sha256.json` (356 670 octets), qui ne
    déclare pas `calibration_bases` (calibration `tau_N3` sur 42 `normal_val` dont les
    14 bases d'évaluation) ; config `configs/robust/r1_config.yaml` ; preuves dans
    `results/R1/`.
- Matière première : `train/good` normales (`real_dataset`) ; perturbations
  photométriques et flou, puis défauts synthétiques M2 pour les images d'évaluation.
- Constitution (manifestes v1.0/v1.1, seed des conditions `20260131`, **476 images,
  294 masques, 770 fichiers**) :
  - `fit_augmented` : 84 copies perturbées de 84 sources `fit` distinctes (une copie
    par source, 14 par perturbation sur 6 perturbations) ; destinées uniquement à la
    banque augmentée ;
  - `eval_normal` : 14 sources `normal_val` × 7 conditions = 98 images ;
  - `eval_defect` : 14 sources × 3 défauts synthétiques M2 × 7 conditions = 294
    images (masques exacts conservés, perturbations sans transformation géométrique).
- Volumétrie exacte du jeu généré : **770 fichiers PNG** (476 images + 294 masques),
  **411 352 745 octets** de contenu (~392 Mio ; 395 Mo sur disque), plus le manifeste
  versionné v1.1 de 357 121 octets (v1.0 : 356 670 octets) listant 476 entrées et
  770 fichiers.
- Conditions : `clean`, `dark`, `uneven_light`, `low_contrast`, `gaussian_noise`,
  `blur`, `combined` (paramètres dans `configs/robust/r1_1_config.yaml`, identiques
  à `configs/robust/r1_config.yaml`).
- Étiquetage : base `real_dataset` ; images perturbées et masques `synthetic_dataset`.
- Sorties générées sous `outputs/datasets/synth-bottle-robust-v1.1/` (et
  `outputs/datasets/synth-bottle-robust-v1/` pour l'archive), ignorées par Git ;
  commande v1.1 : `DATA_ROOT=/chemin/data python -m data.synthetic.robustness --config configs/robust/r1_1_config.yaml`.
- Détail complet du protocole, des traitements et des réserves :
  `docs/ROBUSTNESS_PROTOCOL.md`. Les quatre runs R1.1 (`hog-lbp`, `resnet-nn`,
  `patchcore-lite`, `m2`) sont exécutés, enregistrés et copiés dans `results/R1_1/` ;
  résultats et limites dans `docs/ROBUSTNESS_RESULTS_R1_1.md`. Les quatre runs R1
  v1.0 restent archivés dans `results/R1/` (`docs/ROBUSTNESS_RESULTS.md`).
- **Diversité :** les 84 copies `fit_augmented` sont des variantes synthétiques de
  84 sources `fit` (une copie par source), pas 84 nouveaux échantillons indépendants ;
  elles ne remplacent pas l'acquisition de données réelles supplémentaires (R2).

## 6. M3 — formes et OCR (`synthetic_dataset`)

### 6.1 Génération

- Chiffres **0–9 uniquement** (pas de lettres) ; rendu depuis des polices système
  listées par `fc-list`.
- 8 familles de polices : 5 pour l'entraînement, 3 pour le test, assignation
  déterministe après tri des familles et hash avec `seed = 20260114`. Les listes
  exactes sont gelées dans le manifeste.
- Taille de rendu : 24–48 px (uniforme) ; rotation : −15° à +15° ; anticrénelage
  activé ; recadrage sur la boîte englobante ; normalisation 40×40 avec marge 4 px.
- Pipeline de reconnaissance : médian 3×3 → normalisation de contraste → seuillage
  Otsu → ouverture → fermeture 3×3. L'ordre est validé empiriquement sur trois
  candidats (ADR-0010), pas affirmé a priori.

### 6.2 Volumes

| Ensemble | Composition | Volume |
|---|---|---|
| banque 1-NN | 10 classes × 5 polices × 100 variantes | 5 000 tuiles |
| test rotation/bruit | 10 classes × 3 polices × 10 variantes × 3 angles × 3 niveaux de bruit gaussien ($\sigma \in \{0,10,25\}$ niveaux de gris) | 2 700 tuiles |
| test poivre et sel | 10 classes × 3 polices × 10 variantes × 3 densités (0 %, 1 %, 3 %) | 900 tuiles |
| calibration du rejet | 500 échantillons de polices d'entraînement, disjoints de la banque | 500 tuiles |

- `seed = 20260114` ; paramètres écrits dans le manifeste.
- Aucune police de test n'apparaît dans la banque.

### 6.3 Rejet et caractères non détectés

- $\tau_{rejet} = Q_{0{,}95}$ des distances 1-NN correctes sur l'ensemble de
  calibration (convention d'interpolation de l'ADR-0004).
- Un caractère dont le plus proche voisin dépasse $\tau_{rejet}$ est **rejeté**, pas
  forcé. On rapporte : accuracy globale (rejet = erreur), couverture (proportion
  acceptée) et accuracy conditionnelle aux acceptés.
- Un caractère non détecté par le pipeline (composante vide) est compté comme erreur,
  jamais supprimé du dénominateur.

### 6.4 Limite déclarée

Une accuracy élevée sur des chiffres synthétiques ne prouve pas la lecture d'un code
imprimé sur une bouteille réelle. M3 est une démonstration pédagogique de la chaîne
formes/OCR, pas une validation OCR industrielle.

## 7. M4 — vidéo et mouvement (`synthetic_dataset`)

### 7.1 Séquences

- Format : 320×240, 25 fps, 100 frames, 5 séquences par scénario.
- Objet : une image normale MVTec `bottle`, détourée, composée sur un fond statique
  synthétique ; taille d'objet ~120×160 px.
- Mouvement de base : translation horizontale constante $v = 3$ px/frame
  (75 px/s).
- Éclairage : constant, puis sinusoïdal ±20 % (période 100 frames), puis marche
  +30 % à la frame 50 selon le scénario.

### 7.2 Scénarios d'échec (5)

| Scénario | Définition | Ce qu'il doit révéler |
|---|---|---|
| immobile | objet arrêté à la frame 50 | absorption dans le fond (MOG2) |
| éclairage | marche +30 % à la frame 50 | faux masque global |
| rapide | $v = 8$ px/frame | flou, LK hors fenêtre |
| occultation | rectangle 60×60, frames 40–60 | trou dans le masque, suivi |
| couleurs proches | $\Delta E_{objet-fond} < 10$ | MeanShift indiscernable |

### 7.3 Vérité terrain

- Masque binaire exact de l'objet par frame.
- Champ de déplacement exact : $(u,v)=(3,0)$ sur les pixels objet, $(0,0)$ sur le
  fond ; pour le scénario rapide, $(8,0)$.
- Les zones occultées sont marquées comme non évaluables pour le masque et le flot
  (elles ne sont ni fausses ni vraies).

### 7.4 Paramètres déclarés

| Composant | Paramètres |
|---|---|
| différence temporelle | $\Delta = 1$ frame, $\tau = 25$ niveaux de gris |
| MOG2 | `history=500`, `varThreshold=16`, `detectShadows=False` |
| KNN | `history=500`, `dist2Threshold=400`, `detectShadows=False` |
| morphologie | ouverture 3×3 puis fermeture 3×3, sur les masques |
| Shi-Tomasi | `maxCorners=200`, `qualityLevel=0.01`, `minDistance=7` |
| Lucas-Kanade | fenêtre 15×15, `maxLevel=3`, validation aller-retour à 1,0 px |
| MeanShift | initialisation sur la boîte vérité terrain frame 0 ; histogramme HSV H×S (16×8) ; arrêt centre < 1 px ou 20 itérations |

**Règle de mise à jour MeanShift.** La fenêtre garde sa taille initiale ; seul son
centre est déplacé vers le mode de la rétroprojection. Il n'y a pas d'adaptation
d'échelle. Si le coefficient de Bhattacharyya descend sous 0,5, la frame est marquée
« piste perdue » et l'IoU est rapporté avec cette information, pas masqué.

- `seed = 20260115` ; chaque séquence et son masque sont hashés.
- FPS : 100 frames, 10 frames d'échauffement, 3 répétitions, médiane, CPU déclaré.

## 8. M5 — vision 3D (`synthetic_dataset`)

### 8.1 Stéréo

- Images 640×480 ; focale $f = 500$ px ; base $B = 0{,}1$ m ; profondeur
  $Z \in [0{,}3; 1{,}0]$ m ; disparité $d = fB/Z \in [50; 167]$ px, plage SGBM
  arrondie à un multiple de 16.
- Scène texturée avec **une zone sans texture obligatoire** ; occultations générées
  par z-buffer.
- SGBM : bloc 5, $P_1 = 8\cdot3\cdot5^2 = 600$, $P_2 = 32\cdot3\cdot5^2 = 2400$,
  unicité 10, contrôle gauche-droite ±1 px, filtre de mouchetures 100/2.
- Vérité terrain : disparité exacte, masque d'occultation, masque invalide.
  Les pixels invalides ne sont ni imputés ni comptés comme corrects ; leur taux est
  rapporté.
- Métriques : bad-pixel rate à 1 px et 3 px, RMSE de disparité, RMSE de profondeur
  en mm, couverture.

### 8.2 SfM

- 2 vues 640×480, $f = 800$ px, matrice intrinsèque $K$ connue.
- 200 points 3D dans une boîte ; caméra 2 tournée de 10° (axe déclaré) et translatée
  de 0,2 m dans une direction connue.
- Aucune échelle métrique n'est observable : on rapporte l'erreur de rotation (°),
  l'erreur de direction de translation (°), l'erreur de reprojection (px), le taux
  d'inliers et le nombre de points triangulés. Pas de RMSE en mètres.
- `seed = 20260116`.

### 8.3 Lumière structurée

- 640×480, 4 pas de déphasage ($N=4$), 3 fréquences de période 64, 16 et 4 px,
  déphasage $2\pi k/N$.
- Déroulement de phase grossier → fin (multi-fréquences), pas de code de Gray.
- Hauteur simulée 0–30 mm ; calibration phase → hauteur $h = a + b\,\Delta\varphi$
  avec $a,b$ connus et enregistrés.
- Bruit gaussien $\sigma = 2$ niveaux de gris ; on rapporte RMSE de hauteur (mm),
  erreur max, et la dégradation quand le SNR ou le nombre de fréquences baisse.
- `seed = 20260117`.

### 8.4 ToF

- 320×240, $Z \in [0{,}5; 5]$ m.
- Modèle de bruit explicite : **écart-type** $\sigma_Z(Z) = \sigma_0 + \alpha Z^2$,
  avec $\sigma_0 = 5$ mm et $\alpha = 1{,}0$ mm/m². Ce n'est ni une variance ni un
  « bruit proportionnel à $Z^2$ » sans unité.
- Pixels invalides 2 %, pixels mixtes 1 % aux discontinuités, trajets multiples
  0,5 % (outliers de profondeur).
- Vérité terrain : profondeur et nuage exacts ; comparaison après rétroprojection
  avec $K$ connue. Métriques : RMSE du nuage (mm), biais par tranche de $Z$,
  taux d'invalides.
- `seed = 20260118`.

## 9. Jeux publics candidats (différés)

Aucun jeu public n'est retenu à ce stade. Critères, par priorité : licence
compatible avec un dépôt public et un usage académique ; téléchargement < 2 Go ;
vérité terrain fournie ; usage dans la littérature ; format standard. Candidats à
évaluer : Middlebury Stereo, KITTI Flow, ETH3D, un jeu de chiffres manuscrits
(SVHN/MNIST) pour situer le 1-NN. Tout ajout crée un `dataset_id` et un manifeste.

## 10. Stockage et hygiène

```text
data/
  raw/           # téléchargements d'origine, jamais modifiés
  processed/     # dérivés reproductibles (resize, rectification)
  synthetic/     # généré par script
  manifests/     # manifestes + splits + hashes (versionnés, légers)
```

- `data/raw`, `data/processed` et `data/synthetic` sont dans `.gitignore` ;
  `data/manifests` ne l'est pas. `outputs/` (dont
  `outputs/datasets/mvtec-bottle-m2-v1/`) est également ignoré et régénérable par
  les commandes ci-dessus.
- Toute transformation écrit un fichier de paramètres à côté de sa sortie.
- Les chemins absolus sont interdits dans les configs et les manifestes.

## 11. Références

- MVTec AD — [page officielle](https://www.mvtec.com/research-teaching/datasets/mvtec-ad),
  [article](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf)

## 12. Ce qui invaliderait ce protocole

- Une image de test utilisée pour choisir un hyperparamètre ou un seuil.
- Un masque lu pendant l'ajustement.
- Un split non reproductible (seed non enregistré, ordre non trié).
- M2 utilisant les masques de test M1.
- Un jeu synthétique présenté comme représentatif du réel.
- Un jeu augmenté (R1) présenté comme un échantillon indépendant ou utilisé pour
  régler un seuil ou un hyperparamètre.
- Un dataset téléchargé sans vérifier sa licence.
- Un manifeste modifié sans changement de version.
