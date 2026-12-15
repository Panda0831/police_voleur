# Démarrage et affichage de l'interface du jeu.

import math

import pygame

from ..moteur.partie import Partie
from ..moteur.regles import (
    appliquer_coup_police,
    coups_legaux_police,
    coups_legaux_voleur,
)
from ..plateau.graphe import POSITIONS_NOEUDS
from ..reseau import decoder_etat
from .policiers import dessiner_policiers
from .voleur import dessiner_voleur, dessiner_parcours_voleur

pygame.init()

# Le plateau (ovale jusqu'à x=1054, y=652) et le HUD (y=682) doivent tenir
# entièrement dans la fenêtre, sinon les liaisons entre nœuds semblent coupées.
LARGEUR_FENETRE, HAUTEUR_FENETRE = 1100, 740
ecran = pygame.display.set_mode((LARGEUR_FENETRE, HAUTEUR_FENETRE))
pygame.display.set_caption("Plateau géométrique - Police-Voleur")

BLANC = (250, 248, 242)
GRILLE = (226, 222, 213)
GRILLE_PRINCIPALE = (205, 199, 187)
NOIR = (39, 48, 58)
BLEU = (39, 112, 176)
ORANGE = (220, 137, 55)
ROUGE = (195, 69, 67)

CENTRE_X = 550
CENTRE_Y = 350
ECHELLE_X = 155
ECHELLE_Y = 155

police_caractere = pygame.font.SysFont("Arial", 16)
police_noeud = pygame.font.SysFont("Arial", 14, bold=True)
police_pion = pygame.font.SysFont("Arial", 16, bold=True)
police_titre = pygame.font.SysFont("Arial", 22)
police_sous_titre = pygame.font.SysFont("Arial", 17)

# Ordre des nœuds de l'ovale extérieur : les paires consécutives sont
# exactement les arêtes de l'ovale extérieur définies dans graphe.py.
BOUCLE_EXTERIEURE = ("N10", "N15", "N16", "N11", "N17", "N18",
              "N12", "N19", "N20", "N13", "N21", "N14")

EVENEMENT_COUPE = pygame.USEREVENT + 1
DELAI_COUPE_MS = 800

partie = Partie()
jeu_automatique = False
policier_selectionne = None
client_reseau = None
role_joueur = None
joueurs_connectes = {"police": True, "voleur": True}
message_reseau = ""
pygame.time.set_timer(EVENEMENT_COUPE, DELAI_COUPE_MS)
horloge = pygame.time.Clock()


def vers_ecran(position):
    x, y = position
    return (int(CENTRE_X + x * ECHELLE_X), int(CENTRE_Y - y * ECHELLE_Y))


def dessiner_grille():
    for i in range(-3, 4):
        x = CENTRE_X + i * ECHELLE_X
        pygame.draw.line(ecran, GRILLE_PRINCIPALE if i == 0 else GRILLE,
                         (x, 60), (x, 660), 1)

    for i in range(-4, 5):
        valeur_y = i / 2
        y = CENTRE_Y - valeur_y * ECHELLE_Y
        pygame.draw.line(ecran, GRILLE_PRINCIPALE if i == 0 else GRILLE,
                         (55, y), (1045, y), 1)


def dessiner_arc_ellipse(centre, rayon_x, rayon_y, angle_depart, angle_arrivee, couleur=NOIR, epaisseur=3, etapes=100):
    centre_x, centre_y = centre
    points = []
    for etape in range(etapes + 1):
        angle = angle_depart + (angle_arrivee - angle_depart) * etape / etapes
        position = (centre_x + rayon_x * math.cos(angle), centre_y + rayon_y * math.sin(angle))
        points.append(vers_ecran(position))
    pygame.draw.lines(ecran, couleur, False, points, epaisseur)


def dessiner_courbe_fermee(points, couleur=NOIR, epaisseur=3, echantillons=24):
    """Courbe fermée passant exactement par tous les points (Catmull-Rom)."""
    nombre = len(points)
    courbe = []
    for indice in range(nombre):
        point_0 = points[(indice - 1) % nombre]
        point_1 = points[indice]
        point_2 = points[(indice + 1) % nombre]
        point_3 = points[(indice + 2) % nombre]
        for etape in range(echantillons):
            t = etape / echantillons
            t_carre, t_cube = t * t, t * t * t
            x = 0.5 * (2 * point_1[0] + (-point_0[0] + point_2[0]) * t
                       + (2 * point_0[0] - 5 * point_1[0] + 4 * point_2[0] - point_3[0]) * t_carre
                       + (-point_0[0] + 3 * point_1[0] - 3 * point_2[0] + point_3[0]) * t_cube)
            y = 0.5 * (2 * point_1[1] + (-point_0[1] + point_2[1]) * t
                       + (2 * point_0[1] - 5 * point_1[1] + 4 * point_2[1] - point_3[1]) * t_carre
                       + (-point_0[1] + 3 * point_1[1] - 3 * point_2[1] + point_3[1]) * t_cube)
            courbe.append((int(round(x)), int(round(y))))
    pygame.draw.lines(ecran, couleur, True, courbe, epaisseur)


def dessiner_plateau():
    # L'ancienne ellipse ne passait pas par N14-N21 : les arêtes de l'ovale
    # n'étaient donc reliées à aucun trait. On trace la liaison réelle.
    dessiner_courbe_fermee([vers_ecran(POSITIONS_NOEUDS[identifiant_noeud]) for identifiant_noeud in BOUCLE_EXTERIEURE])

    pygame.draw.line(ecran, NOIR, vers_ecran((-3.35, 0)), vers_ecran((3.35, 0)), 3)
    pygame.draw.line(ecran, NOIR, vers_ecran((0, -2.25)), vers_ecran((0, 2.25)), 3)

    dessiner_arc_ellipse((0.0, 1.82), 0.55, 0.37, math.pi, 2 * math.pi)
    dessiner_arc_ellipse((0.0, -1.82), 0.55, 0.37, 0.0, math.pi)
    dessiner_arc_ellipse((3.0, 0.0), 0.65, 0.38, math.pi / 2, 3 * math.pi / 2)
    dessiner_arc_ellipse((-3., 0.0), 0.65, 0.38, -math.pi / 2, math.pi / 2)

    centre = vers_ecran((0.0, 0.0))
    pygame.draw.circle(ecran, NOIR, centre, int(0.50 * ECHELLE_X), 3)


def dessiner_noeuds():
    if role_joueur == "voleur":
        destinations_legales = set(coups_legaux_voleur(partie.etat))
    elif policier_selectionne is not None:
        destinations_legales = {
            destination for indice, destination in coups_legaux_police(partie.etat)
            if policier_selectionne == indice
        }
    else:
        destinations_legales = set()

    for identifiant_noeud, position in POSITIONS_NOEUDS.items():
        numero = int(identifiant_noeud[1:])
        x, y = vers_ecran(position)

        if numero == 1:
            couleur = ROUGE
        elif 10 <= numero <= 13:
            couleur = ORANGE
        else:
            couleur = BLEU

        if identifiant_noeud in destinations_legales:
            pygame.draw.circle(ecran, (130, 220, 170), (x, y), 14)
        pygame.draw.circle(ecran, NOIR, (x, y), 8)
        pygame.draw.circle(ecran, couleur, (x, y), 6)

        etiquette = police_noeud.render(identifiant_noeud, True, NOIR)
        ecran.blit(etiquette, (x + 10, y - 22))


def dessiner_interface(etat):
    ecran.blit(police_titre.render("POLICE / VOLEUR   •   COURSE AU RETOUR", True, NOIR),
                (25, 12))

    if role_joueur is None:
        ia = (f"IA voleur : minimax profondeur {partie.profondeur_voleur} "
              f"| évaluation {partie.score_voleur:+d}")
    else:
        role_francais = "police" if role_joueur == "police" else "voleur"
        adversaire = "connecté" if joueurs_connectes.get(
            "voleur" if role_joueur == "police" else "police", False
        ) else "en attente"
        ia = f"En ligne • votre camp : {role_francais} • adversaire {adversaire}"
        if not etat.vainqueur:
            tour_en_ligne = "à vous de jouer" if etat.joueur_actif == role_joueur else "tour adverse"
            ia += f" • {tour_en_ligne}"
        if message_reseau:
            ia += f" • {message_reseau}"
    ecran.blit(police_caractere.render(ia, True, BLEU), (25, 40))

    if etat.vainqueur == "voleur":
        objectif = "Gagne ! Le voleur est revenu sur N1."
        texte_banniere = "Le voleur a regagne sa case depart !"
        couleur_banniere = ROUGE
    elif etat.vainqueur == "police":
        if etat.raison == "limite":
            objectif = "Perdu ! Limite de tours atteinte : les policiers gagnent."
            texte_banniere = "Temps ecoule : les policiers gagnent !"
        else:
            objectif = "Perdu ! Les policiers ont coince le voleur."
            texte_banniere = "Les policiers ont coince le voleur !"
        couleur_banniere = BLEU
    elif not etat.a_quitte_depart:
        objectif = "Objectif : quitter N1 (case de depart)"
    else:
        objectif = "Objectif : revenir sur N1 (case de depart)"

    texte_policiers = ",".join(etat.policiers)
    statut = (f"{objectif}   |   Voleur : {etat.voleur}   |   "
              f"Police : {texte_policiers}   |   Tour : {etat.tour}")
    ecran.blit(police_sous_titre.render(statut, True,
                                     couleur_banniere if etat.vainqueur else NOIR),
                (25, 662))

    mode = "auto" if jeu_automatique else "manuel"
    if role_joueur == "voleur":
        commandes = "Cliquez une case verte pour déplacer le voleur"
    elif role_joueur == "police":
        commandes = "Cliquez un policier puis une case verte pour le déplacer"
    else:
        commandes = ("Cliquez un policier puis une case verte pour jouer   |   "
                     f"A : police IA ({mode})   |   R : recommencer")
    ecran.blit(police_caractere.render(commandes, True, NOIR), (25, 682))

    if etat.vainqueur:
        banniere = pygame.Rect(300, 100, 500, 50)
        pygame.draw.rect(ecran, BLANC, banniere)
        pygame.draw.rect(ecran, couleur_banniere, banniere, 3)
        texte = police_titre.render(texte_banniere, True, couleur_banniere)
        ecran.blit(texte, (banniere.centerx - texte.get_width() // 2,
                           banniere.centery - texte.get_height() // 2))


def actualiser_titre_fenetre():
    if role_joueur is not None:
        pygame.display.set_caption(f"Police-Voleur en ligne | Votre camp : {role_joueur}")
        return
    mode = "auto" if jeu_automatique else "manuel"
    pygame.display.set_caption(f"Police-Voleur | Police {mode} | Voleur IA")


def lancer(client=None, role=None, serveur=None):
    """Démarre la boucle d'affichage et de gestion des commandes."""
    global jeu_automatique, policier_selectionne, client_reseau, role_joueur
    global joueurs_connectes, message_reseau

    client_reseau = client
    role_joueur = role
    joueurs_connectes = {"police": role is None, "voleur": role is None}
    message_reseau = ""

    actualiser_titre_fenetre()
    en_cours = True
    while en_cours:
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                en_cours = False
            elif evenement.type == EVENEMENT_COUPE:
                if client_reseau is None and (
                    partie.etat.joueur_actif == "voleur" or jeu_automatique
                ):
                    partie.etape()
            elif (evenement.type == pygame.MOUSEBUTTONDOWN
                  and evenement.button == 1 and role_joueur == "voleur"
                  and not partie.etat.est_terminale()
                  and partie.etat.joueur_actif == "voleur"):
                noeud_clique = min(
                    POSITIONS_NOEUDS,
                    key=lambda noeud: pygame.Vector2(evenement.pos).distance_to(
                        vers_ecran(POSITIONS_NOEUDS[noeud])
                    ),
                )
                if (pygame.Vector2(evenement.pos).distance_to(
                        vers_ecran(POSITIONS_NOEUDS[noeud_clique])) <= 24
                        and noeud_clique in coups_legaux_voleur(partie.etat)):
                    client_reseau.envoyer_coup_voleur(noeud_clique)
            elif evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
                if (role_joueur in (None, "police") and not jeu_automatique
                        and not partie.etat.est_terminale()
                        and partie.etat.joueur_actif == "police"):
                    noeud_clique = min(
                        POSITIONS_NOEUDS,
                        key=lambda noeud: pygame.Vector2(evenement.pos).distance_to(vers_ecran(POSITIONS_NOEUDS[noeud]))
                    )
                    if pygame.Vector2(evenement.pos).distance_to(vers_ecran(POSITIONS_NOEUDS[noeud_clique])) <= 24:
                        if policier_selectionne is not None:
                            coup = next((coup for coup in coups_legaux_police(partie.etat)
                                         if coup == (policier_selectionne, noeud_clique)), None)
                            if coup is not None:
                                policier_selectionne = None
                                if client_reseau is None:
                                    partie.etat = appliquer_coup_police(partie.etat, coup)
                                    partie.historique_policiers.append(partie.etat.policiers)
                                    if not partie.etat.est_terminale():
                                        partie.etape()
                                else:
                                    client_reseau.envoyer_coup_police(*coup)
                            else:
                                policier_selectionne = next(
                                    (i for i, noeud in enumerate(partie.etat.policiers)
                                     if noeud == noeud_clique), None
                                )
                        else:
                            policier_selectionne = next(
                                (i for i, noeud in enumerate(partie.etat.policiers)
                                 if noeud == noeud_clique), None
                            )
            elif evenement.type == pygame.KEYDOWN:
                if evenement.key == pygame.K_SPACE and client_reseau is None:
                    if partie.etat.joueur_actif == "voleur":
                        partie.etape()
                elif evenement.key == pygame.K_a and client_reseau is None:
                    jeu_automatique = not jeu_automatique
                    policier_selectionne = None
                    actualiser_titre_fenetre()
                elif evenement.key == pygame.K_r and client_reseau is None:
                    partie.recommencer()
                    policier_selectionne = None

        if client_reseau is not None:
            for message in client_reseau.recevoir():
                if message.get("type") == "etat":
                    partie.etat = decoder_etat(message["etat"])
                    partie.historique = list(partie.etat.historique_voleur)
                    partie.historique_policiers = list(
                        partie.etat.historique_policiers
                    )
                    joueurs_connectes = message["joueurs_connectes"]
                    message_reseau = ""
                elif message.get("type") == "erreur":
                    message_reseau = message.get("message", "Coup refusé")
                elif message.get("type") == "deconnecte":
                    message_reseau = "connexion interrompue"

        ecran.fill(BLANC)
        dessiner_grille()
        dessiner_plateau()
        dessiner_parcours_voleur(ecran, pygame, POSITIONS_NOEUDS, vers_ecran, ROUGE, partie.historique)
        dessiner_noeuds()
        dessiner_policiers(ecran, pygame, POSITIONS_NOEUDS, vers_ecran,
                    partie.etat.policiers, BLEU, BLANC, police_pion)
        dessiner_voleur(ecran, pygame, POSITIONS_NOEUDS, vers_ecran, ROUGE, BLANC, police_pion,
                   partie.etat.voleur)
        dessiner_interface(partie.etat)

        pygame.display.flip()
        horloge.tick(60)

    pygame.quit()
    if client_reseau is not None:
        client_reseau.fermer()
    if serveur is not None:
        serveur.fermer()
