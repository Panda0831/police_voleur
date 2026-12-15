# Définition du plateau et de ses liaisons.

CASE_DEPART = "N1"


POSITIONS_NOEUDS = {
    # N1 : centre
    "N1": (0.00, 0.00),

    # Cercle central : sens horaire
    "N2": (0.00, 0.50),
    "N3": (0.50, 0.00),
    "N4": (0.00,-0.50),
    "N5": (-0.50,0.00),

    # Intersections des demi-arcs : sens horaire
    "N6": (0.00, 1.45),
    "N7": (2.35, 0.00),
    "N8": (0.00,-1.45),
    "N9": (-2.35,0.00),

    # 4 extrémités oranges des axes : haut, droite, bas, gauche
    "N10": (0.00, 1.95),
    "N11": (3.25, 0.00),
    "N12": (0.00,-1.95),
    "N13": (-3.25,0.00),

    # 8 points bleus sur l'ovale extérieur : sens horaire
    "N14": (-0.55, 1.82),
    "N15": ( 0.55, 1.82),
    "N16": ( 3.00, 0.38),
    "N17": ( 3.00,-0.38),
    "N18": ( 0.55,-1.82),
    "N19": (-0.55,-1.82),
    "N20": (-3.00,-0.38),
    "N21": (-3.00, 0.38),
}


def obtenir_position_noeud(identifiant_noeud):
    return POSITIONS_NOEUDS.get(identifiant_noeud)


def verifier_noeuds():
    assert len(POSITIONS_NOEUDS) == 21

    for identifiant_noeud, coordonnees in POSITIONS_NOEUDS.items():
        assert len(coordonnees) == 2
        assert -3.35 <= coordonnees[0] <= 3.35
        assert -2.25 <= coordonnees[1] <= 2.25

    print("Représentation valide !")
    print(f"Nombre de sommets : {len(POSITIONS_NOEUDS)}")
ARETES = [
    # Cercle central : N2 -> N3 -> N4 -> N5 -> N2
    ("N2", "N3"),
    ("N3", "N4"),
    ("N4", "N5"),
    ("N5", "N2"),

    # Axe vertical : N10 - N6 - N2 - N1 - N4 - N8 - N12
    ("N10", "N6"),
    ("N6", "N2"),
    ("N2", "N1"),
    ("N1", "N4"),
    ("N4", "N8"),
    ("N8", "N12"),

    # Axe horizontal : N13 - N9 - N5 - N1 - N3 - N7 - N11
    ("N13", "N9"),
    ("N9", "N5"),
    ("N5", "N1"),
    ("N1", "N3"),
    ("N3", "N7"),
    ("N7", "N11"),

    # Ovale extérieur (passe par les 4 pointes oranges)
    ("N14", "N10"),
    ("N10", "N15"),
    ("N15", "N16"),
    ("N16", "N11"),
    ("N11", "N17"),
    ("N17", "N18"),
    ("N18", "N12"),
    ("N12", "N19"),
    ("N19", "N20"),
    ("N20", "N13"),
    ("N13", "N21"),
    ("N21", "N14"),

    # Arcs intérieurs (passent par N6, N7, N8 et N9)
    ("N14", "N6"),
    ("N6", "N15"),
    ("N16", "N7"),
    ("N7", "N17"),
    ("N18", "N8"),
    ("N8", "N19"),
    ("N20", "N9"),
    ("N9", "N21"),
]


def construire_adjacence():
    """Construit le graphe non orienté à partir de la liste des arêtes."""
    adjacence = {identifiant_noeud: set() for identifiant_noeud in POSITIONS_NOEUDS}

    for premier, deuxieme in ARETES:
        assert premier in adjacence and deuxieme in adjacence
        adjacence[premier].add(deuxieme)
        adjacence[deuxieme].add(premier)

    return adjacence


ADJACENCE = construire_adjacence()


def voisins(identifiant_noeud):
    """Renvoie les nœuds accessibles en un coup depuis cet emplacement."""
    return tuple(sorted(ADJACENCE[identifiant_noeud]))


def distance_minimale(depart, arrivee):
    """Distance minimale (en nombre d'arêtes) entre deux sommets."""
    if depart == arrivee:
        return 0

    visites = {depart}
    file_attente = [(depart, 0)]

    while file_attente:
        actuel, distance = file_attente.pop(0)
        for voisin in ADJACENCE[actuel]:
            if voisin == arrivee:
                return distance + 1
            if voisin not in visites:
                visites.add(voisin)
                file_attente.append((voisin, distance + 1))

    raise ValueError(f"Aucun chemin entre {depart} et {arrivee}")


if __name__ == "__main__":
    verifier_noeuds()
    for identifiant_noeud, position in POSITIONS_NOEUDS.items():
        print(f"{identifiant_noeud}: {position}")
