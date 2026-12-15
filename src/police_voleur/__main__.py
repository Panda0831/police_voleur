"""Point d'entrée du jeu local ou d'une partie réseau."""

import argparse

from .reseau import ClientPartie, ServeurPartie


def main():
    analyseur = argparse.ArgumentParser(description="Jeu Police-Voleur")
    modes = analyseur.add_mutually_exclusive_group()
    modes.add_argument(
        "--heberger", action="store_true", help="héberger une partie réseau"
    )
    modes.add_argument(
        "--rejoindre", metavar="ADRESSE", help="rejoindre l'adresse d'un hôte"
    )
    analyseur.add_argument("--port", type=int, default=5000)
    arguments = analyseur.parse_args()

    if arguments.heberger:
        serveur = ServeurPartie(port=arguments.port)
        _, port = serveur.demarrer()
        print(f"Partie hébergée sur le port {port}.")
        print("Partagez l'adresse IP de cette machine avec l'autre joueur.")
        try:
            client = ClientPartie("127.0.0.1", port, "police")
        except OSError:
            serveur.fermer()
            raise
        from .affichage.interface import lancer

        lancer(client, "police", serveur)
    elif arguments.rejoindre:
        client = ClientPartie(arguments.rejoindre, arguments.port, "voleur")
        from .affichage.interface import lancer

        lancer(client, "voleur")
    else:
        from .affichage.interface import lancer

        lancer()


if __name__ == "__main__":
    main()
