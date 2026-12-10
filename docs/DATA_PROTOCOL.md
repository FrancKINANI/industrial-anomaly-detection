# Protocole de données

**Version :** 1.0 · **Statut :** spécifié, aucun téléchargement effectué
**Décisions liées :** [ADR-0002](adr/ADR-0002-normal-only-test-scelle.md),
[ADR-0017](adr/ADR-0017-isolation-des-modules.md)

---

## 1. Principes

1. **Un module, un registre.** Chaque jeu de données est déclaré par un
   `dataset_id` versionné ; aucun module ne devine un chemin.
2. **Rien dans Git.** Images, masques, poids, caches et sorties sont exclus.
3. **Intégrité vérifiée.** Chaque jeu possède un manifeste de compteurs et de
   SHA-256 ; une différence bloque le run.
4. **Licence connue avant usage.** Une donnée dont la licence n'est pas vérifiée
   n'entre pas dans le projet.
5. **Test scellé.** Le test officiel de M1 n'est lu que par `evaluation/`, après gel
   des configurations.

## 2. Registre

```yaml
# data/registry.yaml  (extrait)
datasets:
  mvtec-bottle-v1:
    source: mvtec_ad
    license: CC-BY-NC-SA-4.0
    root: data/raw/mvtec/bottle
    counts: {train_good: 209, test_good: 20, test_defect: 63}
    manifest: data/manifests/mvtec-bottle-v1.sha256
    modules: [M1]

  synth-conveyor-v1:
    source: generated
    license: internal
    root: data/synthetic/conveyor
    generator: src/data/synthetic/conveyor.py
    seed: 20260110
    modules: [M4]
```

Règles de validation :

- `root` est **relatif** au dépôt ou à une variable d'environnement `DATA_ROOT` ;
- les compteurs déclarés sont comparés aux compteurs observés à chaque chargement ;
- un `dataset_id` sans licence vérifiée provoque une erreur, pas un avertissement.

## 3. MVTec AD `bottle` (module M1)

### 3.1 Structure attendue

```text
bottle/
  train/good/                 # 209 images normales — seul matériel d'ajustement
  test/good/                  # 20 images normales
  test/broken_large/          # 20 images
  test/broken_small/          # 22 images
  test/contamination/         # 21 images
  ground_truth/<type>/        # masques binaires des défauts
```

### 3.2 Licence et diffusion

MVTec AD est distribué pour la recherche et l'enseignement, sous licence
**CC BY-NC-SA 4.0** (usage non commercial). Conséquences :

- aucune image ni masque n'est publié dans le dépôt ;
- le README renvoie vers la page officielle et décrit la procédure de placement ;
- toute figure du rapport contenant une image du dataset est créditée ;
- l'usage de ce projet reste non commercial ; la licence du code est choisie
  séparément et ne peut pas contredire celle des données.

*À revérifier sur la page officielle au moment du téléchargement : les conditions
peuvent évoluer.*

### 3.3 Split interne déterministe

Sur les 209 images de `train/good` :

- 80 % ajustement (167 images), 20 % validation normale (42 images) ;
- tirage sans remise, `seed = 20260110`, tri préalable des noms de fichiers pour
  rendre le tirage indépendant de l'ordre du système de fichiers ;
- listes sauvegardées dans `data/manifests/mvtec-bottle-v1-split.json` avec le seed
  et un hash du contenu ;
- reconstruction vérifiée par un test : relancer le générateur avec le même seed
  produit des listes identiques.

Le jeu de validation est **normal uniquement** : il sert à la calibration du seuil
et à un nombre limité de choix. Il n'est jamais présenté comme un test indépendant.

### 3.4 Interdits

- Lire un masque de `ground_truth/` avant l'étape d'évaluation finale.
- Utiliser le nom du dossier de défaut comme entrée du modèle.
- Recalculer des features sur le test et les réutiliser pour un réglage.
- Déplacer une image de test dans l'ajustement, même « temporairement ».

Ces interdits sont outillés par `tests/test_no_leakage.py` (contrat d'API :
`fit()` refuse un chemin hors partition d'ajustement).

## 4. Données synthétiques (modules M2–M5)

Le choix final des jeux réels est repoussé à l'implémentation. Les générateurs
synthétiques sont le socle par défaut : déterministes, hors ligne, à vérité terrain
exacte, sans question de licence.

| Générateur | Module | Entrée | Vérité terrain |
|---|---|---|---|
| `glyphs.py` | M3 | polices système (`fc-list`) | classe du chiffre, angle, bruit |
| `conveyor.py` | M4 | images MVTec normales + masques de l'objet | translation connue, donc flot exact et masque exact |
| `stereo.py` | M5 | scène synthétique (texture + profondeur) | carte de disparité exacte |
| `fringes.py` | M5 | carte de hauteur analytique | hauteur en mm |
| `tof.py` | M5 | profondeur + modèle de bruit $Z^2$ | nuage de points exact |

Règles :

- tout générateur prend un `seed` et écrit un manifeste de ses paramètres ;
- les paramètres (bruit, vitesse, période de frange, base stéréo) sont déclarés dans
  la config du run, pas codés en dur ;
- un jeu synthétique ne doit jamais être présenté comme une validation réelle : le
  rapport l'étiquette explicitement.

### 4.1 Vidéo convoyeur

Une image MVTec normale est translatée horizontalement à vitesse constante
$v$ px/frame sur $T$ frames, avec un fond fixe et une illumination contrôlée
(constante, puis variant sinusoïdalement). La vérité terrain fournit :

- le masque de l'objet par frame (pour IoU) ;
- le champ de déplacement $(u,v)=(v,0)$ (pour l'EPE de Lucas-Kanade).

Variantes prévues : arrêt de l'objet, occultation partielle, changement brutal
d'illumination. Ce sont les cas où MOG2, KNN et la différence simple doivent se
distinguer.

### 4.2 Stéréo

Deux caméras virtuelles (matrices intrinsèques et extrinsèques déclarées), base $B$
et focale $f$ connues, scène texturée. On génère la disparité exacte par
$d=fB/Z$ et on vérifie que `StereoSGBM` la retrouve à $\pm$ quelques pixels.
La scène inclut obligatoirement une zone sans texture : c'est là que la méthode
échoue, et le rapport doit le montrer.

### 4.3 Lumière structurée

Carte de hauteur analytique $h(x,y)$ (marches, rampe, sphère), projection de $N=4$
franges déphasées avec bruit gaussien. Le pipeline doit retrouver $h$ à une erreur
RMSE déclarée, et l'on mesure la dégradation quand le nombre de franges ou le
rapport signal/bruit baisse.

## 5. Jeux publics candidats

L'utilisateur a choisi de différer le choix. Critères de sélection, par ordre de
priorité :

| Critère | Exigence |
|---|---|
| Licence | compatible avec un dépôt public et un usage académique |
| Taille | téléchargement < 2 Go, utilisable sur CPU |
| Vérité terrain | masques/disparité/flot/étiquettes fournis |
| Réputation | utilisé dans la littérature, donc comparable |
| Format | images ou vidéos standards, sans outil propriétaire |

Candidats à évaluer le moment venu : Middlebury Stereo (paires + disparité),
KITTI Flow (flot réel), un jeu de chiffres manuscrits (SVHN/MNIST) pour situer le
1-NN, ETH3D pour la stéréo. **Aucun n'est retenu à ce stade.**

## 6. Stockage et hygiene

```text
data/
  raw/           # téléchargements d'origine, jamais modifiés
  processed/     # dérivés reproductibles (resize, rectification)
  synthetic/     # généré par script
  manifests/     # compteurs + sha256 + splits (versionnés)
```

- `data/raw` et `data/synthetic` sont dans `.gitignore` ; `data/manifests` ne l'est
  pas (ce sont des textes légers et nécessaires à la reproduction).
- Toute transformation écrit un fichier de paramètres à côté de sa sortie.
- Les chemins absolus sont interdits dans les configs et les manifestes.

## 7. Ce qui rendrait ce protocole invalide

- Une image de test utilisée pour choisir un hyperparamètre.
- Un masque lu pendant l'ajustement.
- Un split non reproductible (seed non enregistré, ordre non trié).
- Un jeu synthétique présenté comme représentatif du réel.
- Un dataset téléchargé sans vérifier sa licence.
