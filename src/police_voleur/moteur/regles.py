"""État de la partie et application des règles du jeu."""

from dataclasses import dataclass, replace

from ..plateau.graphe import CASE_DEPART, voisins

LIMITE_TOURS = 60
MAX_ALLERS_RETOURS = 3
POSITIONS_INITIALES_POLICIERS = ("N2", "N3", "N5")
TOUR_VOLEUR = "voleur"
TOUR_POLICE = "police"


@dataclass(frozen=True)
class EtatPartie:
    voleur: str = CASE_DEPART
    policiers: tuple[str, ...] = POSITIONS_INITIALES_POLICIERS
    a_quitte_depart: bool = False
    tour: int = 0
    joueur_actif: str = TOUR_VOLEUR
    vainqueur: str | None = None
    raison: str | None = None
    # Historique des positions, utilisé pour interdire les allers-retours.
    # Il fait partie de l'état : deux positions identiques avec des historiques
    # différents n'ont pas les mêmes coups légaux.
    historique_voleur: tuple[str, ...] = (CASE_DEPART,)
    historique_policiers: tuple[tuple[str, ...], ...] = (POSITIONS_INITIALES_POLICIERS,)

    def est_terminale(self):
        # Retour à N1, voleur coincé ou limite de sécurité.
        return self.vainqueur is not None or self.tour >= LIMITE_TOURS


def etat_initial():
    return EtatPartie()


def depasse_limite_allers_retours(historique, destination):
    """Vrai si le coup ferait dépasser 3 allers-retours entre deux cases.

    L'historique se termine par la position actuelle. On le remonte
    pendant qu'il alterne exactement entre cette position et ``destination`` :
    7 positions consécutives (A, B, A, B, A, B, A) représentent 3 allers et
    retours déjà joués, donc le coup vers B est interdit.
    """
    origine = historique[-1]
    if destination == origine:
        return True

    limite = 2 * MAX_ALLERS_RETOURS + 1
    serie = 0
    for position in reversed(historique):
        attendu = origine if serie % 2 == 0 else destination
        if position != attendu:
            break
        serie += 1
        if serie >= limite:
            return True
    return False


def coups_legaux_voleur(etat):
    """Le voleur avance d'une arête, sans traverser la police ni tourner en rond."""
    if etat.est_terminale() or etat.joueur_actif != TOUR_VOLEUR:
        return ()
    return tuple(coup for coup in voisins(etat.voleur)
                 if coup not in etat.policiers
                 and not depasse_limite_allers_retours(etat.historique_voleur, coup))


def coups_legaux_police(etat):
    """Un seul policier joue : (index du policier, nouvelle case)."""
    if etat.est_terminale() or etat.joueur_actif != TOUR_POLICE:
        return ()

    coups = []
    for indice, position in enumerate(etat.policiers):
        autres_policiers = etat.policiers[:indice] + etat.policiers[indice + 1:]
        historique_policier = tuple(positions[indice] for positions in etat.historique_policiers)
        for voisin in voisins(position):
            # Un policier ne peut ni entrer sur le voleur, ni se superposer,
            # ni faire plus de 3 allers-retours entre deux cases.
            if (voisin != etat.voleur and voisin not in autres_policiers
                    and not depasse_limite_allers_retours(historique_policier, voisin)):
                coups.append((indice, voisin))
    return tuple(coups)


def voleur_est_bloque(etat):
    """Vrai si toutes les sorties du voleur sont occupées par la police."""
    return all(voisin in etat.policiers for voisin in voisins(etat.voleur))


def appliquer_coup_voleur(etat, nouvelle_position):
    """Joue le coup du voleur puis passe la main à la police."""
    if nouvelle_position not in coups_legaux_voleur(etat):
        raise ValueError(f"Déplacement du voleur invalide : {etat.voleur} -> {nouvelle_position}")

    a_quitte_depart = etat.a_quitte_depart or nouvelle_position != CASE_DEPART
    vainqueur = "voleur" if a_quitte_depart and nouvelle_position == CASE_DEPART else None

    return replace(
        etat,
        voleur=nouvelle_position,
        a_quitte_depart=a_quitte_depart,
        joueur_actif=TOUR_POLICE if vainqueur is None else etat.joueur_actif,
        vainqueur=vainqueur,
        raison="retour" if vainqueur else None,
        historique_voleur=etat.historique_voleur + (nouvelle_position,),
    )


def appliquer_coup_police(etat, coup):
    """Joue le coup d'un policier, puis vérifie capture / blocage."""
    if coup not in coups_legaux_police(etat):
        raise ValueError(f"Déplacement de la police invalide : {coup}")

    indice, nouvelle_position = coup
    policiers = list(etat.policiers)
    policiers[indice] = nouvelle_position
    policiers = tuple(policiers)

    etat_suivant = replace(
        etat,
        policiers=policiers,
        tour=etat.tour + 1,
        joueur_actif=TOUR_VOLEUR,
        historique_policiers=etat.historique_policiers + (policiers,),
    )

    if voleur_est_bloque(etat_suivant):
        etat_suivant = replace(etat_suivant, vainqueur="police", raison="blocage")
    elif etat_suivant.tour >= LIMITE_TOURS:
        # Le voleur n'a pas rentré assez vite : victoire de la police, pas de nul.
        etat_suivant = replace(etat_suivant, vainqueur="police", raison="limite")

    return etat_suivant


