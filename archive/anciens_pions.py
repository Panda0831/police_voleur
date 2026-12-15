"""Représentation et affichage des pions du jeu Police-Voleur."""

POSITIONS_POLICIERS = ["N2", "N7", "N5"]
POSITION_VOLEUR = "N1"


def dessiner_pions(ecran, pygame, noeuds, vers_ecran, bleu, rouge, blanc, police_caractere):
    """Dessine les trois policiers et le voleur sur leurs nœuds."""
    noir = (20, 20, 20)

    # Trois policiers
    for identifiant_noeud in POSITIONS_POLICIERS:
        x, y = vers_ecran(noeuds[identifiant_noeud])
        pygame.draw.circle(ecran, noir, (x, y), 17)
        pygame.draw.circle(ecran, bleu, (x, y), 14)

        etiquette = police_caractere.render("P", True, blanc)
        ecran.blit(
            etiquette,
            (x - etiquette.get_width() // 2, y - etiquette.get_height() // 2)
        )

    # Voleur au centre
    x, y = vers_ecran(noeuds[POSITION_VOLEUR])
    pygame.draw.circle(ecran, noir, (x, y), 19)
    pygame.draw.circle(ecran, rouge, (x, y), 16)

    etiquette = police_caractere.render("V", True, blanc)
    ecran.blit(
        etiquette,
        (x - etiquette.get_width() // 2, y - etiquette.get_height() // 2)
    )
