# Reproductibilité

**Version :** 3.0 · **Statut :** spécifié, aucune expérience exécutée
**Décisions liées :** [ADR-0004](adr/ADR-0004-split-et-seuil.md),
[ADR-0006](adr/ADR-0006-budget-cpu-first.md)

---

## 1. Définition

Un run est reproductible si une personne disposant du dépôt, du dataset placé
conformément à `DATA_PROTOCOL.md` et des versions déclarées obtient **les mêmes
métriques**, à la tolérance près.

Trois niveaux, à ne pas confondre :

| Niveau | Ce qui est identique | Garantie |
|---|---|---|
| **bit-à-bit** | chaque octet de sortie | non garanti sur CPU multi-thread |
| **numérique** | métriques identiques à la tolérance déclarée | objectif des runs finaux |
| **scientifique** | mêmes données, mêmes choix, mêmes conclusions à la variabilité déclarée | objectif minimal |

Le projet vise le niveau **numérique** quand c'est possible, et déclare sinon la
tolérance observée (par exemple ±0,005 sur un AUROC, ±0,1 px sur une EPE).

## 2. Métadonnées minimales d'un run

Chaque run enregistre, sans exception :

| Catégorie | Champs |
|---|---|
| identification | `run_id`, date UTC, module, méthode, classe (`exploratory`/`validation`/`final`/`reproduction`) |
| données | `dataset_id`, version, hash du manifeste, hash du split, seed, compteurs |
| configuration | copie intégrale du YAML, hash de la config, valeurs de seuil et convention |
| environnement | OS, CPU, RAM, Python, versions des bibliothèques, commit Git |
| poids | identifiant ResNet18, source, hash ou URL ; couches utilisées |
| exécution | commande exacte, durée murale, mémoire max, threads |
| résultats | métriques agrégées, IC, effectifs, sorties par échantillon |
| incidents | avertissements, échecs, valeurs non calculées et raison |

Un run sans `metadata.json` complet n'est pas citable dans le rapport.

## 3. Seeds

| Bibliothèque | Réglage |
|---|---|
| Python `random` | `random.seed(seed)` |
| NumPy | `np.random.default_rng(seed)` (générateur explicite, pas l'état global) |
| PyTorch | `torch.manual_seed(seed)` ; `torch.use_deterministic_algorithms(True)` si disponible |
| OpenCV | `cv2.setRNGSeed(seed)` ; k-means initialisé explicitement (k-means++ avec seed) |

`seed = 20260110` par défaut, surchargeable par config, **toujours** écrit dans
`metadata.json`.

Limites honnêtes :

- le déterminisme bit-à-bit n'est pas garanti sur tous les backends CPU (threads,
  ordre de sommation flottante) ;
- les algorithmes non déterministes (RANSAC, k-means) sont rendus *reproductibles par
  seed*, pas *invariants* : on vérifie la stabilité par 3 répétitions et on rapporte
  la variabilité ;
- une différence de version majeure de bibliothèque invalide la comparaison : on
  documente, on ne mélange pas.

## 4. Structure d'un run

```text
outputs/runs/<module>/<run_id>/
  config.yaml        # copie bit-à-bit de la config d'entrée
  metadata.json      # dataset, hash, seed, split, versions, matériel, commit, classe
  metrics.json       # métriques + IC + effectifs
  per_item.csv       # une ligne par image / frame / paire / région / caractère
  maps/              # cartes de score ou masques si applicable
  figures/           # overlays et courbes
  log.txt            # commande, sorties, avertissements
  summary.md         # table prête à coller
```

- `run_id = <module>-<AAAAMMJJ>-<hash_court_config>` ; un run existant n'est jamais
  écrasé.
- Un run `final` est marqué `frozen: true`, avec la date de gel et le hash de la
  config. Après le début de l'évaluation scellée, plus aucune modification n'est
  acceptée dans ce dossier.
- Un run `reproduction` réutilise la config du `final`, avec un `run_id` distinct.

## 5. Determinisme d'un split

- Noms triés avant tirage ; seed enregistré ; listes persistées avec hash.
- Test automatisé : deux constructions successives donnent des listes identiques.
- Toute modification du split crée une nouvelle version de manifeste.

## 6. Commandes prévues

```bash
# une fois
python -m src.data.manifest build mvtec-bottle-v1
python -m src.data.splits build mvtec-bottle-v1 --seed 20260110

# M1
python -m src.det.run --config configs/det/hog_lbp_ocsvm.yaml
python -m src.det.run --config configs/det/resnet18_nn.yaml
python -m src.det.run --config configs/det/patchcore_lite.yaml

# évaluation scellée (une seule fois par config gelée)
python -m src.evaluation.evaluate_det --run outputs/runs/M1/<run_id>

# modules
python -m src.seg.run   --config configs/seg/slic_rag.yaml
python -m src.ocr.run   --config configs/ocr/templates_1nn.yaml
python -m src.vid.run   --config configs/vid/background_compare.yaml
python -m src.three_d.run --config configs/three_d/stereo_sgbm.yaml

# reproduction d'un run final
python -m src.det.run --config outputs/runs/M1/<run_id>/config.yaml --class reproduction
```

Ces commandes n'existent pas encore ; elles définissent le contrat d'usage.

## 7. Checklist avant évaluation finale

- [ ] Compteurs du dataset conformes au manifeste et hash vérifié.
- [ ] Split régénéré deux fois → listes identiques (test automatisé).
- [ ] Aucun `fit()` n'accepte un chemin de test (test automatisé).
- [ ] Config gelée et hashée ; seuils image et pixel issus de la validation normale.
- [ ] `metadata.json` complet : dataset, seed, split, versions, matériel, commit.
- [ ] Trois répétitions d'un run de contrôle donnent des métriques stables à ± la
      tolérance déclarée.
- [ ] Une reproduction en environnement propre a été tentée depuis les instructions.
- [ ] Les figures du rapport se régénèrent depuis `outputs/`.
- [ ] Le run est marqué `final` avant l'ouverture L2 du test.

## 8. Ce qui casse la reproductibilité

- Un notebook qui garde un état entre deux exécutions.
- Un paramètre modifié à la main dans le code plutôt que dans la config.
- Un split dépendant de l'ordre du système de fichiers.
- Un seuil choisi « à l'œil » après avoir vu le test.
- Un résultat copié dans le README sans `run_id`.
- Un dataset ou un manifeste mis à jour sans changer de version.
- Une figure retouchée hors du run.

## 9. Ce que ce document ne prétend pas

La reproductibilité bit-à-bit n'est pas garantie sur CPU multi-thread. La
reproductibilité **scientifique** — mêmes données, mêmes choix, mêmes conclusions à
la variabilité déclarée — est l'objectif, et elle est vérifiée par un run
`reproduction`, pas supposée.
