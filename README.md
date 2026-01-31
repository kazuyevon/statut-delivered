# Statut Livré

Ce projet permet d'automatiser la mise à jour des états de commandes vers "Livré" via l'API de l'Imprimerie Européenne.

## Problématique Métier

La gestion manuelle de la clôture des commandes anciennes est une tâche chronophage et sujette aux erreurs. Ce script résout cette problématique en **évitant de le faire à la main**. Il permet de traiter massivement des milliers de commandes d'un seul coup, garantissant ainsi que l'historique des commandes est à jour sans intervention humaine répétitive.

## Fonctionnalités

- **Authentification centralisée** : Utilise le module `login_ing` pour la gestion des tokens.
- **Filtrage intelligent** : Cible les commandes selon leur date, leur imprimeur et leur état actuel.
- **Log des anomalies** : Génère un fichier `orders_bug.csv` pour les commandes nécessitant une intervention manuelle (problèmes de fichiers, paiements en attente, etc.).
- **Mise à jour automatique** : Change le statut des commandes en production ou expédiées vers "Livré".

## Prérequis

- Python 3.x
- Les dépendances listées dans `requirements.txt`

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Le script nécessite un fichier `config.data` à la racine contenant :
```text
login=votre_login
password=votre_password
your_api_key=votre_cle_api
```

## Utilisation

Pour lancer la mise à jour des états de commandes :
```bash
python modif-orders-state.py
```

## Structure du Projet

- `modif-orders-state.py` : Script principal de mise à jour des états.
- `login_ing.py` : Module gérant la connexion à l'API.
- `requirements.txt` : Liste des dépendances Python.
- `.gitignore` : Liste des fichiers et dossiers à ignorer par Git.
- `orders_bug.csv` : (Auto-généré) Rapport des commandes présentant des anomalies.
