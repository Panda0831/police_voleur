"""Pions policiers du jeu Police-Voleur.

La liste des positions vient de l'état de la partie : elle est vide tant que
les policiers ne sont pas introduits dans le jeu.
"""


def dessiner_policiers(ecran, pygame, noeuds, vers_ecran, positions, bleu, blanc, police_caractere):
    """Dessine les policiers présents sur le plateau."""
    noir = (20, 20, 20)

    for identifiant_noeud in positions:
        x, y = vers_ecran(noeuds[identifiant_noeud])
        pygame.draw.circle(ecran, noir, (x, y), 17)
        pygame.draw.circle(ecran, bleu, (x, y), 14)

        etiquette = police_caractere.render("P", True, blanc)
        ecran.blit(
            etiquette,
            (x - etiquette.get_width() // 2, y - etiquette.get_height() // 2)
        )
