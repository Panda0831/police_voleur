"""Évaluation des positions et recherche de coups par minimax."""

import time
from collections import deque

from ..plateau.graphe import CASE_DEPART, voisins, distance_minimale
from .regles import (
    EtatPartie,
    LIMITE_TOURS,
    MAX_ALLERS_RETOURS,
    TOUR_POLICE,
    TOUR_VOLEUR,
    appliquer_coup_police,
    appliquer_coup_voleur,
    coups_legaux_police,
    coups_legaux_voleur,
)

SCORE_VICTOIRE = 10_000
DISTANCE_INACCESSIBLE = 10
POIDS_OBJECTIF = 10
POIDS_MOBILITE = 4
POIDS_PRESSION = 1
POIDS_PROXIMITE = 1
PORTEE_PROXIMITE = 4
PROFONDEUR_MAX_VOLEUR = 100
DELAI_VOLEUR = 0.35
PROFONDEUR_MAX_POLICE = 100
DELAI_POLICE = 0.25


class _RechercheInterrompue(Exception):
    """Arrête une profondeur incomplète en conservant le meilleur coup."""


def sorties_libres(etat, position):
    """Cases voisines d'une position encore libres pour le voleur."""
    return sum(voisin not in etat.policiers for voisin in voisins(position))


def distance_vers_depart(etat, position=None):
    """Distance réelle jusqu'à N1 en contournant les cases occupées.

    Renvoie DISTANCE_INACCESSIBLE si N1 est occupé ou si aucun chemin n'existe.
    """
    if position is None:
        position = etat.voleur
    if position == CASE_DEPART:
        return 0
    if CASE_DEPART in etat.policiers:
        return DISTANCE_INACCESSIBLE

    visites = {position}
    file_attente = deque([(position, 0)])

    while file_attente:
        actuel, distance = file_attente.popleft()
        for voisin in voisins(actuel):
            if voisin == CASE_DEPART:
                return distance + 1
            if voisin not in etat.policiers and voisin not in visites:
                visites.add(voisin)
                file_attente.append((voisin, distance + 1))

    return DISTANCE_INACCESSIBLE


def evaluer(etat):
    """Estime la position du point de vue du voleur (le plus grand est le mieux)."""
    if etat.vainqueur == "voleur":
        return SCORE_VICTOIRE - etat.tour  # gagner vite est préférable
    if etat.vainqueur == "police":
        return -SCORE_VICTOIRE + etat.tour

    sorties = sorties_libres(etat, etat.voleur)
    if sorties == 0:
        return -SCORE_VICTOIRE + etat.tour  # le voleur est coincé

    score = POIDS_MOBILITE * sorties

    if etat.a_quitte_depart:
        score -= POIDS_OBJECTIF * min(distance_vers_depart(etat), DISTANCE_INACCESSIBLE)

    adjacents = sum(
        distance_minimale(policier, etat.voleur) == 1
        for policier in etat.policiers
    )
    score -= POIDS_PRESSION * adjacents

    proches = sum(
        max(0, PORTEE_PROXIMITE - distance_minimale(policier, etat.voleur))
        for policier in etat.policiers
    )
    score -= POIDS_PROXIMITE * proches

    return score


def coups_voleur_ordonnes(etat):
    """Les coups qui rapprochent de N1 (ou dégagent le plus de sorties) d'abord."""
    coups = coups_legaux_voleur(etat)
    if CASE_DEPART in etat.policiers:
        return tuple(sorted(coups, key=lambda coup_candidat: (
            -sorties_libres(etat, coup_candidat),
            distance_vers_depart(etat, coup_candidat),
        )))
    return tuple(sorted(coups, key=lambda coup_candidat: (
        distance_vers_depart(etat, coup_candidat),
        -len(voisins(coup_candidat)),
    )))


def coups_police_ordonnes(etat):
    """Les coups les plus dangereux pour le voleur d'abord."""
    return tuple(sorted(coups_legaux_police(etat),
                        key=lambda coup_candidat: evaluer(
                            appliquer_coup_police(etat, coup_candidat))))


def minimax(etat, profondeur, alpha, beta, table_transpositions=None, echeance=None):
    """Minimax alpha-bêta avec table de transposition.

    Le voleur maximise, la police minimise. La table stocke des bornes
    (borne exacte, inférieure ou supérieure) pour éviter les recalculs.
    """
    if echeance is not None and time.perf_counter() >= echeance:
        raise _RechercheInterrompue
    if profondeur <= 0 or etat.est_terminale():
        return evaluer(etat)

    if etat.joueur_actif == TOUR_VOLEUR and not coups_legaux_voleur(etat):
        return -SCORE_VICTOIRE + etat.tour
    if etat.joueur_actif == TOUR_POLICE and not coups_legaux_police(etat):
        return evaluer(etat)

    if table_transpositions is not None:
        entree = table_transpositions.get(etat)
        if entree is not None and entree[0] >= profondeur:
            profondeur_stockee, valeur, borne = entree
            if borne == "BORNE_EXACTE":
                return valeur
            if borne == "BORNE_INFERIEURE":
                alpha = max(alpha, valeur)
            else:
                beta = min(beta, valeur)
            if alpha >= beta:
                return valeur

    alpha_initial, beta_initial = alpha, beta
    maximise = etat.joueur_actif == TOUR_VOLEUR
    coups = coups_voleur_ordonnes(etat) if maximise else coups_police_ordonnes(etat)

    if maximise:
        meilleur = float("-inf")
        for coup in coups:
            score = minimax(appliquer_coup_voleur(etat, coup), profondeur - 1,
                            alpha, beta, table_transpositions, echeance)
            meilleur = max(meilleur, score)
            alpha = max(alpha, meilleur)
            if beta <= alpha:
                break
    else:
        meilleur = float("inf")
        for coup in coups:
            score = minimax(appliquer_coup_police(etat, coup), profondeur - 1,
                            alpha, beta, table_transpositions, echeance)
            meilleur = min(meilleur, score)
            beta = min(beta, meilleur)
            if beta <= alpha:
                break

    if table_transpositions is not None:
        borne = ("BORNE_EXACTE" if alpha_initial < meilleur < beta_initial else
                 "BORNE_INFERIEURE" if meilleur >= beta_initial else "BORNE_SUPERIEURE")
        table_transpositions[etat] = (profondeur, meilleur, borne)

    return meilleur


def rechercher_coup_racine(etat, profondeur, maximise, table_transpositions, echeance=None):
    """Renvoie (meilleur coup, meilleur score) à une profondeur donnée."""
    coups = coups_voleur_ordonnes(etat) if maximise else coups_police_ordonnes(etat)
    meilleur_coup = coups[0] if coups else None
    meilleur_score = float("-inf") if maximise else float("inf")
    alpha, beta = float("-inf"), float("inf")

    for coup in coups:
        if maximise:
            score = minimax(appliquer_coup_voleur(etat, coup), profondeur - 1,
                            alpha, beta, table_transpositions, echeance)
            if score > meilleur_score:
                meilleur_score, meilleur_coup = score, coup
            alpha = max(alpha, meilleur_score)
        else:
            score = minimax(appliquer_coup_police(etat, coup), profondeur - 1,
                            alpha, beta, table_transpositions, echeance)
            if score < meilleur_score:
                meilleur_score, meilleur_coup = score, coup
            beta = min(beta, meilleur_score)

    return meilleur_coup, meilleur_score


def recherche_approfondissement_iteratif(etat, maximise, profondeur_max, limite_temps):
    """Approfondissement itératif : on garde le meilleur coup entièrement calculé."""
    coups = (coups_voleur_ordonnes(etat) if maximise
             else coups_police_ordonnes(etat))
    if not coups:
        return None, 0, 0

    # Même si la première profondeur dépasse le budget, on rend un coup
    # raisonnable, déjà ordonné par la fonction d'évaluation.
    meilleur_coup = coups[0]
    meilleur_score = 0
    profondeur_atteinte = 0
    table_transpositions = {}
    depart = time.perf_counter()
    echeance = depart + max(0.0, limite_temps)

    for profondeur in range(2, profondeur_max + 1, 2):
        if time.perf_counter() >= echeance:
            break

        try:
            coup, score = rechercher_coup_racine(etat, profondeur, maximise, table_transpositions, echeance)
        except _RechercheInterrompue:
            break
        if coup is not None:
            meilleur_coup, meilleur_score, profondeur_atteinte = coup, score, profondeur
        if abs(score) >= SCORE_VICTOIRE // 2:  # victoire ou défaite certaine
            break

    return meilleur_coup, meilleur_score, profondeur_atteinte


def choisir_coup_voleur(etat, profondeur_max=PROFONDEUR_MAX_VOLEUR, limite_temps=DELAI_VOLEUR):
    """Choisit le meilleur coup pour le voleur (minimax approfondi)."""
    coup, score, profondeur = recherche_approfondissement_iteratif(etat, True, profondeur_max, limite_temps)
    return coup, score, profondeur


def choisir_coup_police(etat, profondeur_max=PROFONDEUR_MAX_POLICE,
                       limite_temps=DELAI_POLICE):
    """Choisit le meilleur coup pour la police."""
    coup, score, profondeur = recherche_approfondissement_iteratif(etat, False, profondeur_max, limite_temps)
    return coup


