# M1 — Résultats mesurés (détection d'anomalies)

**Date :** 2026-12-14 · **Statut du module :** terminé, avec une réserve de protocole (§7)
**Dataset :** MVTec AD `bottle`, `real_dataset`, licence CC BY-NC-SA 4.0 (non redistribuée)
**Gel :** `configs/det/m1_freeze.json`, sha256 `23603f59bb62c81becaf1cf08746ba3ef003fb6e9e1fc8d1d8bd4d2e68529d49`
**Split :** `fit` 167 images normales (hash `540721e0…`), `normal_val` 42 (hash `7e340e2b…`), seed `20260110`
**Test :** 20 normales + 63 défauts (20 `broken_large`, 22 `broken_small`, 21 `contamination`)

Ce document ne contient que des chiffres produits par du code, à partir des runs
listés au §8. Aucun chiffre n'est arrondi « à la main » : les valeurs sont celles des
`metrics.json`, arrondies à l'affichage seulement.

---

## 1. Ce qui a été mesuré, et dans quel ordre

| Étape | Ce qui est lu | Ce qui est décidé |
|---|---|---|
| L0 — audit | noms, tailles, SHA-256 de tous les fichiers | manifeste et split gelés |
| L1 — validation | 167 `train/good` (fit) + 42 `train/good` (validation) | seuils image et pixel, choix des hyperparamètres |
| L2 — évaluation | 83 images de `test/` + 63 masques | rien : les seuils sont déjà gelés |

L'ordre est contraint par l'ADR-0002 : toute lecture du test après le gel est une
évaluation, pas un réglage. Le test n'a donc influencé aucun paramètre.

## 2. Niveau image

Seuil `tau_img` = $Q_{0{,}95}$ des 42 scores de validation normale (interpolation
linéaire, type 7), décision `score >= tau`. Les scores sont orientés « plus grand =
plus anormal ».

| Méthode | tau_img | AUROC [IC 95 %] | AP [IC 95 %] | Rappel | Précision | F1 [IC 95 %] | Fausses alertes |
|---|---|---|---|---|---|---|---|
| HOG/LBP + OC-SVM | 4,2587 | 0,940 [0,872–0,984] | 0,980 [0,957–0,995] | 0,778 (49/63) | 0,961 | 0,860 [0,788–0,924] | 2/20 |
| ResNet18 gelé + 1-NN | 0,0815 | 1,000 [1,000–1,000] | 1,000 [1,000–1,000] | 1,000 (63/63) | 0,984 | 0,992 [0,977–1,000] | 1/20 |
| PatchCore-lite (ResNet18) | 0,0686 | 1,000 [1,000–1,000] | 1,000 [1,000–1,000] | 1,000 (63/63) | 0,969 | 0,984 [0,962–1,000] | 2/20 |

Rappel par type de défaut (seuil `tau_img`, intervalle de Wilson 95 %) :

| Type | HOG/LBP | ResNet18 1-NN | PatchCore-lite |
|---|---|---|---|
| `broken_large` (20) | 20/20 = 1,000 [0,839–1,000] | 20/20 | 20/20 |
| `broken_small` (22) | 16/22 = 0,727 [0,518–0,868] | 22/22 | 22/22 |
| `contamination` (21) | 13/21 = 0,619 [0,409–0,792] | 21/21 | 21/21 |

**Lecture.** Les défauts francs (`broken_large`) sont trouvés par les trois méthodes.
L'écart se creuse sur les défauts petits (`broken_small`) et peu contrastés
(`contamination`) : c'est là que le descripteur global par patch perd l'information.
L'AUROC de 0,940 de HOG/LBP dit que le classement est déjà bon ; c'est le **seuil
absolu** qui coûte 14 défauts manqués, pas l'ordre des scores.

**Réserve sur les IC.** Pour les deux méthodes profondes, l'IC bootstrap de l'AUROC
vaut `[1,000–1,000]`. Ce n'est pas une précision parfaite : c'est la dégénérescence
du bootstrap quand la séparation est totale (1000 rééchantillonnages donnent 1000 fois
1,0). L'IC ne dit **rien** sur la variabilité réelle ; il faut lire les effectifs
d'erreurs (1 et 2 fausses alertes) et le §6.

## 3. Niveau pixel

Seuil `tau_pix` = médiane des $Q_{0{,}995}$ des 42 cartes de validation normales,
cartes ramenées à la résolution native. Les masques sont comparés en
plus-proche-voisin ; l'AUROC et l'AP pixel sont calculés une fois sur tous les pixels
empilés. Le Dice et l'IoU sont calculés sur les 63 défauts, à `tau_pix`.

| Méthode | AUROC pixel | AP pixel | Dice moyen | IoU moyen | Surface fausse sur les 20 normales : médiane [IQR], max |
|---|---|---|---|---|---|
| HOG/LBP + OC-SVM | 0,753 | 0,153 | 0,184 | 0,108 | 0,04 % [0–8,3 %], max 36,4 % |
| ResNet18 gelé + 1-NN | 0,980 | 0,674 | 0,399 | 0,262 | 1,27 % [0,11–3,07 %], max 7,4 % |
| PatchCore-lite | 0,979 | 0,658 | 0,379 | 0,245 | 0,56 % [0,14–3,27 %], max 6,2 % |

Par type de défaut (AUROC pixel / AP pixel / Dice à `tau_pix`) :

| Type | HOG/LBP | ResNet18 1-NN | PatchCore-lite |
|---|---|---|---|
| `broken_large` | 0,657 / 0,151 / 0,253 | 0,968 / 0,739 / 0,477 | 0,966 / 0,722 / 0,455 |
| `broken_small` | 0,786 / 0,078 / 0,137 | 0,989 / 0,667 / 0,299 | 0,988 / 0,645 / 0,278 |
| `contamination` | 0,681 / 0,245 / 0,169 | 0,969 / 0,641 / 0,431 | 0,969 / 0,629 / 0,413 |

Sensibilité au seuil pixel (Dice moyen) : ResNet18 1-NN 0,387 à $Q_{0{,}99}$ et 0,412
à $Q_{0{,}999}$ ; PatchCore-lite 0,365 et 0,394 ; HOG/LBP 0,186 et 0,184. Le Dice ne
s'améliore pas franchement en durcissant le seuil : l'erreur n'est pas un simple
décalage de niveau, elle est spatiale.

**Lecture.** L'AUROC pixel élevé (0,98) et l'AP pixel bas (0,66) ne se contredisent
pas : les défauts occupent une petite fraction de l'image, donc **le fond bien classé
domine l'AUROC**, tandis que l'AP punit toute surface de fond au-dessus du seuil. Un
Dice de 0,38–0,40 signifie que la carte est un détecteur de zone, pas une
segmentation. C'est cohérent avec la résolution de la carte : grille 32×32 puis 7×7,
interpolée — un défaut de 10 px de large tombe dans une cellule et la frontière est
forcément floue. **Aucune des trois méthodes ne remplace le module M2.**

## 4. Coût mesuré

Machine : 4 vCPU, Linux 7.3.6-17-omarchy x86_64, Python 3.12.14, torch 2.9.1+cpu,
pas de GPU. Un seul thread de mesure d'inférence par image (boucle séquentielle).

| Méthode | Fit (167 images) | Latence médiane | Latence p95 | Pic RSS |
|---|---|---|---|---|
| HOG/LBP + OC-SVM | 106,2 s | 608 ms | 643 ms | 591 Mio |
| ResNet18 gelé + 1-NN | 21,4 s | 572 ms | 1 004 ms | 1,23 Gio |
| PatchCore-lite | 220,7 s | 231 ms | 388 ms | 1,46 Gio |

Le run d'ajustement de PatchCore-lite paie le coreset glouton k-center (1 710
itérations sur 171 008 patches) ; c'est un coût **hors ligne**. En inférence, la
banque réduite divise la latence par ~2,5 par rapport à la banque complète, pour une
qualité image identique sur cette catégorie (§6). Le pic RSS est mesuré pendant les
runs `exploratory` : les runs finaux n'enregistrent pas ce champ (réserve §7).

## 5. Analyse d'erreurs (obligatoire)

### 5.1 Fausse alerte commune : `test/good/006.png`

Score 4,886 (tau 4,259) pour HOG/LBP, 0,1089 (tau 0,0815) pour ResNet18 1-NN,
0,0735 (tau 0,0686) pour PatchCore-lite. C'est la **même image** qui déclenche le plus
fortement les trois méthodes, et l'overlay
(`outputs/runs/M1/M1-20261214-3108dfa4/figures/hog-lbp_false_positive.png`) montre une
bande chaude en bas de l'image, sous la silhouette de la bouteille.

Cause probable : les patches du bord bas contiennent un mélange fond/reflet/ombre qui
n'existe pas dans `train/good` à cet endroit. Ce n'est pas une erreur de méthode mais
une **ambiguïté de données** : trois représentations très différentes (histogrammes
locaux, features profondes, voisinage) échouent au même endroit, ce qui pointe vers le
contenu, pas vers le modèle. Une correction honnête serait d'augmenter la couverture
du fond dans `fit`, pas de régler le seuil sur cette image — ce qui serait du réglage
sur le test.

### 5.2 Défaut manqué : `test/contamination/004.png` (HOG/LBP)

Score 1,086, le plus bas des 63 défauts, très en dessous de `tau_img` = 4,259 ; 13 des
20 normales de test ont un score supérieur à ce défaut. La contamination est une
traînée brune peu contrastée, souvent fine : dans un patch 64×64, elle déplace à peine
les histogrammes HOG/LBP, alors qu'elle déplace fortement une feature profonde
sensible à la texture et à la couleur locale. Le descripteur classique est
**invariant à ce qui compte ici** — c'est la limite structurelle de la méthode, pas un
manque de réglage : 6 des 14 défauts manqués sont des `broken_small`, 8 des
`contamination`.

### 5.3 Bonne localisation : `test/contamination/020.png` (ResNet18 1-NN)

Dice 0,474, meilleur cas de la méthode. L'overlay
(`.../M1-20261214-b7b25d6d/figures/resnet-nn_best_localisation.png`) montre la traînée
chaude qui suit la contamination jusqu'au bord de l'image. La carte reste plus large
que le masque : le patch 32×32 « déborde » autour du défaut, ce qui plafonne le Dice
même quand la détection est correcte.

### 5.4 Localisation faible : `test/contamination/018.png` (ResNet18 1-NN)

Dice 0,060 pour un score image élevé (défaut détecté). Le masque est un petit bloc à
mi-hauteur à droite ; le maximum de la carte est décalé de quelques cellules
(`figures/resnet-nn_weak_or_missed.png`). C'est le cas typique qui explique l'écart
AUROC pixel 0,98 ↔ Dice 0,40 : la méthode sait **qu'il y a** une anomalie et
approximativement **où**, pas **quel contour**.

## 6. Ce que les chiffres autorisent à conclure

1. **Sur cette catégorie**, des features ImageNet gelées séparent normales et défauts
   presque parfaitement au niveau image : 0 défaut manqué, 1 à 2 fausses alertes sur
   20 normales. HOG/LBP reste non trivial (AUROC 0,94) mais manque 14 défauts au seuil.
2. **ResNet18 1-NN et PatchCore-lite ne sont pas distinguables** avec cet échantillon :
   AUROC identiques (1,000), corrélation de rang de Spearman 0,992 sur les 83 scores,
   F1 0,992 vs 0,984 avec IC qui se recouvrent largement. Le coreset à 1 % agit ici
   comme une **compression**, pas comme un gain de précision ; son intérêt mesuré est
   la latence (231 ms vs 572 ms).
3. **La localisation est le point faible**, pas la détection. Dice 0,38–0,40, AP pixel
   0,66 : la carte est une carte de zone, interpolée depuis une grille grossière. Le
   projet a donc une raison mesurée de faire M2 (segmentation par régions) plutôt
   qu'un empilement de détecteurs.
4. **Le coût d'ajustement de PatchCore-lite est hors ligne** (221 s) ; en ligne, les
   trois méthodes tournent entre 0,2 s et 1 s par image sur 4 vCPU sans GPU.

## 7. Ce que les chiffres n'autorisent pas à conclure, et les écarts au protocole

- **Aucune généralisation** au-delà de `bottle`. Une AUROC de 1,000 sur une catégorie
  facile ne prédit rien sur `carpet`, `grid` ou `transistor` ; le protocole ne teste
  qu'une catégorie, et c'est écrit partout où le chiffre apparaît.
- **Pas une reproduction de PatchCore.** Backbone ResNet18 au lieu de WideResNet50,
  pas de re-weighting local, coreset plafonné : la méthode est nommée
  « PatchCore-lite (ResNet18) » et ne doit jamais être citée comme PatchCore.
- **Pas de temps réel.** 231 ms/image au mieux, sur une machine de bureau, sans
  parallelisation ni quantization.
- **Pas de validation industrielle** : 83 images de test, un seul type d'objet, un
  seul éclairage.
- **Réserve de protocole — le test a été lu par deux processus.** Le premier
  (`M1-20261214-3108dfa4`) a évalué HOG/LBP puis s'est arrêté sur un bug de
  configuration (`nu=None` pour les méthodes sans OC-SVM) **avant** de scorer les deux
  autres méthodes. Le second processus a évalué ResNet18 1-NN et PatchCore-lite. Le
  hash du gel a été vérifié par le code dans les deux cas, et aucun seuil,
  hyperparamètre ou choix de méthode n'a été modifié entre les deux : la sélection
  était gelée avant la première lecture. Cela reste un écart au critère « test ouvert
  une seule fois ». Pourquoi l'écart subsiste même si les résultats sont valides : la
  garantie « aucune information du test n'a influencé les réglages » repose sur deux
  pièces — un contrôle procédural (une seule lecture, après gel) et un contrôle par
  hash (le fichier de gel n'a pas bougé). Ici le second tient, mais le premier a
  échoué : entre la lecture de HOG/LBP et celle des deux autres méthodes, du code a
  été modifié (corriger `nu=None`, sans lien avec un score). Un tiers ne peut pas
  déduire du seul dépôt que cette modification était indépendante du résultat
  observé ; il doit nous croire. On déclare donc l'écart et on ne prétend pas que le
  test a été ouvert une seule fois. Le corriger après coup — par exemple en
  réécrivant l'historique — détruirait la traçabilité au lieu de restaurer la
  garantie.
- **Champs manquants dans les runs finaux** : `peak_rss_kb` et `git_commit` ne sont pas
  dans leur `metadata.json` (le writer ne les capturait pas encore). Le pic RSS est
  donc celui des runs `exploratory`, et le code exécuté est le commit `822048e` plus
  le correctif `nu` (commité juste après, sans changement de comportement sur HOG/LBP).
  Le writer capture désormais commande, commit, propreté du dépôt, threads et pic RSS.
- **Pas d'IC bootstrap sur les métriques pixel** : choix documenté dans
  `docs/EVALUATION.md` (coût), pas un oubli silencieux.

## 8. Runs cités

| run_id | Classe | Méthode | Rôle |
|---|---|---|---|
| `M1-20261214-b74e4576` | `exploratory` | HOG+LBP, nu 0,1 | scores de validation → `tau_img`, `tau_pix` |
| `M1-20261214-595447c6` | `exploratory` | HOG+LBP, nu 0,05 | comparaison de `nu` |
| `M1-20261214-8cd03da9` | `exploratory` | HOG seul, nu 0,1 | ablation |
| `M1-20261214-18398413` | `exploratory` | LBP seul, nu 0,1 | ablation |
| `M1-20261214-e58eca85` | `exploratory` | ResNet18 1-NN | scores de validation → seuils |
| `M1-20261214-32c8f3cf` | `exploratory` | PatchCore-lite | scores de validation → seuils |
| `M1-20261214-3108dfa4` | `final` | HOG/LBP | L2 |
| `M1-20261214-b7b25d6d` | `final` | ResNet18 1-NN | L2 |
| `M1-20261214-8a553e63` | `final` | PatchCore-lite | L2 |

Chaque run contient `config.yaml`, `metadata.json`, `metrics.json`, `per_item.csv`,
`summary.md`, `log.txt` et, pour les runs finaux, `figures/` (bonne localisation,
fausse alerte, localisation faible). Les sorties de travail restent sous `outputs/`
(ignoré par Git) ; la copie versionnée des preuves des runs finaux cités est dans
`results/M1/` et se régénère par les commandes ci-dessous.

## 9. Reproduction

```bash
# dépendances
uv pip install --python .venv/bin/python -e ".[dev,ml,deep]"

# L0 : manifeste et split (déjà gelés, à ne pas régénérer sans décision)
DATA_ROOT=/chemin/data python -m data.build_manifest
DATA_ROOT=/chemin/data python -m data.build_split

# L1 : scores de validation normale (6 runs)
DATA_ROOT=/chemin/data python -m det.run_m1 --method hog-lbp --nu 0.1 --run-class exploratory
DATA_ROOT=/chemin/data python -m det.run_m1 --method resnet-nn --run-class exploratory
DATA_ROOT=/chemin/data python -m det.run_m1 --method patchcore-lite --run-class exploratory

# gel des seuils (écrit m1_freeze.json + .sha256)
python -m evaluation.freeze

# L2 : une évaluation scellée (vérifie le hash du gel avant de lire le test)
DATA_ROOT=/chemin/data python -m evaluation.sealed_eval

# démonstration hors ligne : un score, une carte, un verdict
DATA_ROOT=/chemin/data python -m demo.detect \
  --image /chemin/data/mvtec/bottle/test/broken_large/000.png --method resnet-nn
```

La démonstration reproduit exactement les scores du run final
(`test/broken_large/000.png` → 0,338801 ; `test/good/006.png` → 0,108872), ce qui
fournit un contrôle de déterminisme indépendant du runner d'évaluation.
