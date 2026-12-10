# ADR-0018 — Hors périmètre explicite et conditions de réouverture

- **Statut :** Accepté
- **Date :** 2026-12-10
- **Portée :** dépôt entier
- **Lié à :** ADR-0001, ADR-0006

## Contexte

Un projet de vision par ordinateur attire naturellement les ajouts : API, interface,
Docker, cloud, temps réel, multi-datasets, ONNX, modèle entraîné de bout en bout.
Chaque ajout consomme du temps sans améliorer la question posée, et certains
créeraient des affirmations impossibles à mesurer dans le délai.

## Décision

Sont **hors périmètre** de la phase académique :

| Élément | Raison |
|---|---|
| Déploiement cloud, Docker, authentification | non nécessaires à la démonstration, coût d'exploitation |
| Interface web / Streamlit | la démo hors ligne suffit ; Streamlit est explicitement écarté |
| API REST | phase B, après modularisation |
| Temps réel garanti, latence industrielle | aucune mesure de ligne réelle |
| Multi-catégories / multi-datasets | une catégorie, un protocole |
| Entraînement from scratch, fine-tuning | budget, données, risque de fuite par tuning |
| Ajustement de faisceaux, SfM multi-vues | hors programme et hors budget |
| Reconstruction 3D dense (MVS) | idem |
| OCR par apprentissage profond | le chapitre exige le 1-NN |
| ONNX / quantification | optimisation après baseline mesurée |
| Certification, conformité, claims industriels | prototypage pédagogique uniquement |

**Conditions de réouverture** (toutes requises) :

1. la soutenance est passée ou le livrable scientifique est gelé ;
2. un besoin portfolio précis est formulé ;
3. la fonctionnalité a un contrat, un test et une mesure ;
4. elle n'introduit pas de dépendance qui rend la reproduction plus difficile.

## Alternatives considérées

| Option | Avantages | Inconvénients | Verdict |
|---|---|---|---|
| Périmètre ouvert | liberté, découverte | dispersion, promesses non tenues | rejeté |
| Périmètre fermé et documenté | focalisation, honnêteté | frustre les envies d'ajout | **retenu** |

## Conséquences

**Positives**

- Le temps reste consacré à la mesure et à l'analyse, pas à l'infrastructure.
- Le rapport ne promet rien qu'il ne démontre.
- La feuille de route phase B est crédible parce qu'elle est séparée.

**Négatives et coûts**

- Le dépôt paraît moins « produit » qu'un projet avec interface ; c'est assumé et
  expliqué.
- Un jury peut demander « et le déploiement ? » : la réponse est la feuille de route,
  pas une démonstration bâclée.

## Critères de révision

- Un ajout est accepté s'il satisfait les quatre conditions ci-dessus et fait l'objet
  d'un nouvel ADR.
- Une urgence pédagogique (exigence explicite de l'enseignant) prime, mais elle est
  documentée et datée.

## Références

- `specs/PROJECT_SPEC.md` §4, `docs/ROADMAP.md` §7
