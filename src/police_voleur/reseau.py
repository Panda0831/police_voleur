"""Échanges de coups et d'états de partie par socket TCP."""

import json
import ipaddress
import queue
import socket
import threading
from dataclasses import asdict

from .moteur.regles import (
    EtatPartie,
    TOUR_POLICE,
    TOUR_VOLEUR,
    appliquer_coup_police,
    appliquer_coup_voleur,
    etat_initial,
)


def encoder_etat(etat):
    """Convertit l'état de jeu en données JSON transmissibles."""
    return asdict(etat)


def decoder_etat(donnees):
    """Reconstruit un état de jeu depuis le message reçu."""
    donnees = dict(donnees)
    donnees["policiers"] = tuple(donnees["policiers"])
    donnees["historique_voleur"] = tuple(donnees["historique_voleur"])
    donnees["historique_policiers"] = tuple(
        tuple(positions) for positions in donnees["historique_policiers"]
    )
    return EtatPartie(**donnees)


def _envoyer_message(connexion, message, verrou=None):
    donnees = (json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8")
    if verrou is None:
        connexion.sendall(donnees)
    else:
        with verrou:
            connexion.sendall(donnees)


class _JoueurConnecte:
    def __init__(self, connexion, flux, role):
        self.connexion = connexion
        self.flux = flux
        self.role = role
        self.verrou_envoi = threading.Lock()

    def envoyer(self, message):
        _envoyer_message(self.connexion, message, self.verrou_envoi)


class ServeurPartie:
    """Serveur autoritaire : il valide les coups et diffuse l'état commun."""

    def __init__(self, adresse="0.0.0.0", port=5000):
        self.adresse = adresse
        self.port = port
        self.etat = etat_initial()
        self.joueurs = {TOUR_POLICE: None, TOUR_VOLEUR: None}
        self.verrou = threading.RLock()
        self.arret = threading.Event()
        self.prise = None
        self.fil_acceptation = None

    def demarrer(self):
        self.prise = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.prise.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.prise.bind((self.adresse, self.port))
        self.prise.listen(2)
        self.prise.settimeout(0.5)
        self.fil_acceptation = threading.Thread(
            target=self._accepter_joueurs, daemon=True
        )
        self.fil_acceptation.start()
        return self.prise.getsockname()

    def _accepter_joueurs(self):
        while not self.arret.is_set():
            try:
                connexion, adresse_distante = self.prise.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            try:
                connexion.settimeout(10)
                flux = connexion.makefile("r", encoding="utf-8")
                premier_message = flux.readline()
                donnees_joueur = json.loads(premier_message) if premier_message else {}
                role = (donnees_joueur.get("role")
                        if isinstance(donnees_joueur, dict) else None)
                connexion.settimeout(None)
                if role not in self.joueurs:
                    _envoyer_message(connexion, {"type": "erreur", "message": "Rôle invalide."})
                    connexion.close()
                    continue
                if (role == TOUR_POLICE
                        and not ipaddress.ip_address(adresse_distante[0]).is_loopback):
                    _envoyer_message(connexion, {
                        "type": "erreur",
                        "message": "Le rôle police est réservé à l'hôte.",
                    })
                    connexion.close()
                    continue

                joueur = _JoueurConnecte(connexion, flux, role)
                with self.verrou:
                    if self.joueurs[role] is not None:
                        joueur.envoyer({"type": "erreur", "message": "Ce rôle est déjà pris."})
                        connexion.close()
                        continue
                    self.joueurs[role] = joueur
                    self._diffuser_etat()

                threading.Thread(
                    target=self._lire_joueur, args=(joueur,), daemon=True
                ).start()
            except (OSError, ValueError, AttributeError, json.JSONDecodeError):
                connexion.close()

    def _lire_joueur(self, joueur):
        try:
            for ligne in joueur.flux:
                if self.arret.is_set():
                    break
                try:
                    message = json.loads(ligne)
                except json.JSONDecodeError:
                    joueur.envoyer({"type": "erreur", "message": "Message illisible."})
                    continue
                self._traiter_coup(joueur, message)
        except OSError:
            pass
        finally:
            with self.verrou:
                if self.joueurs.get(joueur.role) is joueur:
                    self.joueurs[joueur.role] = None
                    self._diffuser_etat()
            try:
                joueur.flux.close()
            except OSError:
                pass
            joueur.connexion.close()

    def _traiter_coup(self, joueur, message):
        with self.verrou:
            try:
                if not isinstance(message, dict):
                    raise ValueError("Le coup doit être un objet JSON.")
                if message.get("type") != "coup":
                    raise ValueError("Message de jeu inconnu.")
                if self.etat.joueur_actif != joueur.role:
                    raise ValueError("Ce n'est pas votre tour.")

                if joueur.role == TOUR_POLICE:
                    coup = (int(message["indice_policier"]), message["destination"])
                    self.etat = appliquer_coup_police(self.etat, coup)
                else:
                    self.etat = appliquer_coup_voleur(
                        self.etat, message["destination"]
                    )
            except (KeyError, TypeError, ValueError) as erreur:
                joueur.envoyer({"type": "erreur", "message": str(erreur)})
                return
            self._diffuser_etat()

    def _diffuser_etat(self):
        message = {
            "type": "etat",
            "etat": encoder_etat(self.etat),
            "joueurs_connectes": {
                role: joueur is not None for role, joueur in self.joueurs.items()
            },
        }
        for joueur in tuple(self.joueurs.values()):
            if joueur is not None:
                try:
                    joueur.envoyer(message)
                except OSError:
                    pass

    def fermer(self):
        self.arret.set()
        if self.prise is not None:
            self.prise.close()
        with self.verrou:
            for joueur in self.joueurs.values():
                if joueur is not None:
                    try:
                        joueur.connexion.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    joueur.connexion.close()
            self.joueurs = {TOUR_POLICE: None, TOUR_VOLEUR: None}


class ClientPartie:
    """Connexion d'un joueur ; les messages reçus sont lus sans bloquer Pygame."""

    def __init__(self, adresse, port, role):
        if role not in (TOUR_POLICE, TOUR_VOLEUR):
            raise ValueError("Le rôle doit être 'police' ou 'voleur'.")
        self.role = role
        self.messages = queue.Queue()
        self.prise = socket.create_connection((adresse, port), timeout=5)
        self.prise.settimeout(None)
        self.verrou_envoi = threading.Lock()
        _envoyer_message(self.prise, {"role": role}, self.verrou_envoi)
        self.flux = self.prise.makefile("r", encoding="utf-8")
        self.fil_lecture = threading.Thread(target=self._lire, daemon=True)
        self.fil_lecture.start()

    def _lire(self):
        try:
            for ligne in self.flux:
                try:
                    self.messages.put(json.loads(ligne))
                except json.JSONDecodeError:
                    self.messages.put({"type": "erreur", "message": "Réponse illisible."})
        except OSError:
            pass
        finally:
            self.messages.put({"type": "deconnecte"})

    def envoyer_coup_police(self, indice_policier, destination):
        _envoyer_message(self.prise, {
            "type": "coup",
            "indice_policier": indice_policier,
            "destination": destination,
        }, self.verrou_envoi)

    def envoyer_coup_voleur(self, destination):
        _envoyer_message(self.prise, {
            "type": "coup",
            "destination": destination,
        }, self.verrou_envoi)

    def recevoir(self):
        """Renvoie les messages disponibles sans attendre le réseau."""
        messages = []
        while True:
            try:
                messages.append(self.messages.get_nowait())
            except queue.Empty:
                return messages

    def fermer(self):
        try:
            self.prise.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.prise.close()
