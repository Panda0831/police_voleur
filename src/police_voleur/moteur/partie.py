"""Coordination d'une partie et des coups joués par les deux camps."""

from dataclasses import replace

from .ia import choisir_coup_police, choisir_coup_voleur
from .regles import (
    LIMITE_TOURS,
    TOUR_POLICE,
    TOUR_VOLEUR,
    EtatPartie,
    appliquer_coup_police,
    appliquer_coup_voleur,
    coups_legaux_voleur,
    etat_initial,
)


class Partie:
    """Une partie : IA de chaque camp, un coup chacun par tour."""

    def __init__(self):
        self.recommencer()

    def recommencer(self):
        self.etat = etat_initial()
        self.score_voleur = 0
        self.profondeur_voleur = 0
        self.historique = [self.etat.voleur]
        self.historique_policiers = [self.etat.policiers]
        return self.etat

    def etape(self):
        """Joue UN seul coup, en alternant : voleur, un policier, voleur, ..."""
        if self.etat.est_terminale():
            return self.etat

        if self.etat.joueur_actif == TOUR_VOLEUR:
            if not coups_legaux_voleur(self.etat):
                # Plus aucune sortie autorisée (blocage ou règle anti-boucle).
                self.etat = replace(self.etat, vainqueur="police",
                                     raison="blocage")
                return self.etat

            coup, score, profondeur = choisir_coup_voleur(self.etat)
            self.score_voleur = score
            self.profondeur_voleur = profondeur
            if coup is not None:
                self.etat = appliquer_coup_voleur(self.etat, coup)
                self.historique.append(self.etat.voleur)
            return self.etat

        # C'est au tour d'un seul policier : les deux autres ne bougent pas.
        coup = choisir_coup_police(self.etat)
        if coup is not None:
            self.etat = appliquer_coup_police(self.etat, coup)
            self.historique_policiers.append(self.etat.policiers)
        else:
            # Aucun coup disponible : la police passe son tour.
            # À la limite, c'est une victoire de la police, jamais un nul.
            tours_ecoules = self.etat.tour + 1
            vainqueur = "police" if tours_ecoules >= LIMITE_TOURS else None
            self.etat = replace(self.etat, joueur_actif=TOUR_VOLEUR,
                                 tour=tours_ecoules, vainqueur=vainqueur,
                                 raison="limite" if vainqueur else None,
                                 historique_policiers=self.etat.historique_policiers
                                 + (self.etat.policiers,))

        return self.etat

    def jouer_jusqua_fin(self):
        while not self.etat.est_terminale():
            self.etape()
        return self.etat


if __name__ == "__main__":
    partie = Partie()
    while not partie.etat.est_terminale():
        partie.etape()
        print(f"Tour {partie.etat.tour:2d} | voleur {partie.etat.voleur:3s} "
              f"| police {', '.join(partie.etat.policiers)} | gagnant {partie.etat.vainqueur}")
    print("Vainqueur final :", partie.etat.vainqueur)
