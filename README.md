# Police-Voleur

Jeu de stratégie au tour par tour, écrit en Python avec Pygame. Le joueur
contrôle les policiers à la souris et affronte l’intelligence artificielle qui
joue le voleur.

## Installation et lancement

Python 3.10 ou plus récent est nécessaire.

```bash
python -m pip install -e .
python -m police_voleur
```

Pour jouer à deux sur le réseau, l'hôte lance `python -m police_voleur --heberger`.
L'autre joueur lance `python -m police_voleur --rejoindre ADRESSE_IP`. L'hôte
joue la police et l'invité le voleur. Le port TCP par défaut est **5000** ; on
peut le modifier avec `--port`, par exemple `--port 6000` des deux côtés.
Sur Internet, l'hôte doit rendre ce port accessible depuis l'extérieur de son
réseau (pare-feu et redirection de port si nécessaire).

## Règles

- Le voleur commence sur **N1**. Il doit quitter cette case, puis y revenir.
- Le joueur déplace un policier d’une arête par tour. Les policiers ne peuvent
  ni entrer sur la case du voleur ni se superposer.
- La police gagne si elle bloque toutes les sorties du voleur ou si la partie
  atteint 60 tours.
- Un pion ne peut pas faire plus de trois allers-retours consécutifs entre les
  mêmes deux cases.

## Commandes

- Cliquer sur un policier, puis sur une case verte pour le déplacer.
- **A** : activer ou désactiver le mode automatique pour les deux camps.
- **R** : recommencer la partie.
- **Espace** : laisser l’IA jouer son prochain coup.

## Organisation des fichiers

```text
src/police_voleur/
  moteur/
    regles.py    État de partie et règles
    ia.py        Évaluation et recherche de coups
    partie.py    Déroulement d'une partie
  plateau/       Positions des cases et liaisons entre elles
  affichage/     Interface, commandes et dessin des pions
  reseau.py      Connexion TCP, validation et diffusion des coups
  __main__.py    Point de lancement du jeu
docs/            Schéma éditable du plateau
archive/         Ancien dessin des pions, conservé à part
pyproject.toml   Configuration du paquet et dépendances
requirements.txt Dépendances pour pip
```

L’IA utilise un minimax avec élagage alpha-bêta, approfondissement itératif,
table de transpositions et limite de temps par recherche. Les noms du code et
les commentaires sont en français ; les noms imposés par Python et Pygame
restent ceux de leurs bibliothèques.
