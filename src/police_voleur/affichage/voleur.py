"""Pion et parcours du voleur."""

POSITION_INITIALE_VOLEUR = "N1"


def dessiner_voleur(ecran, pygame, noeuds, vers_ecran, rouge, blanc, police_caractere,
               position=POSITION_INITIALE_VOLEUR):
    """Dessine le voleur sur sa case actuelle."""
    noir = (20, 20, 20)
    x, y = vers_ecran(noeuds[position])

    pygame.draw.circle(ecran, noir, (x, y), 19)
    pygame.draw.circle(ecran, rouge, (x, y), 16)

    etiquette = police_caractere.render("V", True, blanc)
    ecran.blit(
        etiquette,
        (x - etiquette.get_width() // 2, y - etiquette.get_height() // 2)
    )


def dessiner_parcours_voleur(ecran, pygame, noeuds, vers_ecran, rouge, historique):
    """Trace le chemin déjà parcouru par le voleur."""
    if len(historique) < 2:
        return

    points = [vers_ecran(noeuds[identifiant_noeud]) for identifiant_noeud in historique]
    pygame.draw.lines(ecran, rouge, False, points, 3)
