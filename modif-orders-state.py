import requests
import time
import csv
import json
import os
import sys
from login_ing import get_login

# Récupération des identifiants de connexion via le module externe login_ing
headers = get_login()
if headers is None:
    input("Problème de login. Appuyez sur Entrée pour quitter...")
    sys.exit()

# Dictionnaire de correspondance entre les IDs de statut de commande et leurs noms en français
statut_commandes = {
    1: "En attente de paiement",
    2: "Erreur de paiement",
    3: "Paiement accepté",
    4: "Commande annulée",
    5: "Remboursé",
    6: "En attente de validation fichiers",
    7: "Fichiers non valides",
    8: "Préparation en cours",
    9: "Mise en impression",
    10: "Préparation pour le transport",
    14: "Expédié",
    15: "Livré",
    16: "Vérification fichiers en cours",
    17: "BAT en attente validation client",
    18: "BAT refusé",
    19: "BAT accepté",
    21: "En attente de paiement par chèque",
    22: "En attente de virement",
    23: "En attente de reception des fichiers",
    24: "Statut inconnu à corriger",
    25: "BAT en attente",
    26: "En attente nouveau fichier pour BAT",
    28: "Pris en charge par l'atelier",
    30: "SAV en cours",
    33: "SAV réimpression",
    36: "SAV Attente retour client",
    37: "Rappel de paiement J+3",
    40: "Rappel avant suppression"
}

# Fonction utilitaire pour retrouver l'ID d'un statut à partir de son nom
def get_status_key_by_value(value):
    for key, val in statut_commandes.items():
        if val == value:
            return key
    return None

# Gestion des dates pour le filtrage des commandes
date_du_jour = time.strftime("%Y-%m-%d")
# Calcul de la date il y a 60 jours (environ 2 mois)
date_deux_mois_avant = str(time.strftime("%Y-%m-%d", time.gmtime(time.time() - 60*60*24*60)))
# Date de début fixe pour la récupération des anciennes commandes
date_1_janvier_2020 = "2020-01-01"

# Paramètres de récupération des commandes
num_orders = "100000"
id = 0
num_order = ""
date_created = ""
statut = ""

# Construction de l'URL de l'API avec les filtres nécessaires (champs, relations, dates, imprimeurs)
url_get = f"""https://api.imprimerie-europeenne.com/v1/backend/orders?fields=id,order_no,printer_order_no,order_state_id,account_id,printer_id,services,invoice_id,name,total_amount_tax_exc,ordered_on,product_real_buying_price_tax_exc,quote_item_id,total_amount_tax_inc,discount_amount_tax_exc,product_amount_tax_exc,have_marker,created_at,updated_at,services_amount_tax_exc&contain=OrderStates,Accounts[id,account_code,account_name,company_name],Customers[id,firstname,lastname],CartItems,Printers[id,name,alias],Invoices.PaymentModes[id,name,icon],Invoices[id,invoice_no],OrderFiles[id,order_id,created_at] 
    &ordered_dates[]={date_1_janvier_2020}+00:00:00
    &ordered_dates[]={date_deux_mois_avant}+00:00:00
    &printers[]=48
    &printers[]=5
    &printers[]=6
    &printers[]=11
    &printers[]=2
    &printers[]=1
    &printers[]=7
    &printers[]=56
    &printers[]=15
    &printers[]=43
    &printers[]=16
    &printers[]=14
    &printers[]=46
    &have_marker=true&page=1
    &limit={num_orders}"""

# Nettoyage de l'URL pour supprimer les sauts de ligne et espaces superflus
url_get = url_get.replace("\n", "").replace(" ", "")

# Réinitialisation du fichier CSV de log pour les commandes présentant une anomalie
if os.path.exists('orders_bug.csv'):
    os.remove('orders_bug.csv')

with open('orders_bug.csv', mode='w', newline='') as file:
    csv_writer = csv.writer(file)
    csv_writer.writerow(['id', 'num_order', 'statut', 'date_created'])

# Appel à l'API pour récupérer les données des commandes
response = requests.get(url_get, headers=headers)
data = json.loads(response.text)['data']
compteur = 0
# Donnée pour désactiver le marqueur (marker) sur une commande
marker_off = {"have_marker": False}

# Itération sur chaque commande récupérée
for i in data:
    compteur = compteur + 1
    id = i['id']
    num_order = i['order_no']
    statut_name = statut_commandes.get(i['order_state_id'], "Inconnu")
    # Formatage de la date de création
    date_created = i['created_at'].split('T')[0] + " " + i['created_at'].split('T')[1].split('+')[0]
    
    # URL spécifique pour la mise à jour d'une commande
    url_order = f"https://api.imprimerie-europeenne.com/v1/backend/orders/{id}"
    
    # Préparation du nouvel état de commande (ID 15 = Livré)
    statut_update = {
        "id": id,
        "order_state_id": 15,
        "send_email": False,
        "email_template_id": None,
        "email": None
    }

    # Cas où un numéro de commande fournisseur (printer_order_no) existe
    if i['printer_order_no']:
        # Si la commande est déjà finalisée (Annulée, Remboursée, Livrée), on retire juste le marqueur
        if statut_name in ["Commande annulée", "Remboursé", "Livré"]:
            requests.put(url_order, headers=headers, json=marker_off)
    
        # Pour les SAV, on force l'état sur "Livré" et on retire le marqueur, puis on log dans le CSV
        elif statut_name in ["SAV en cours", "SAV réimpression", "SAV Attente retour client"]:
            print(f"Traitement SAV pour commande {num_order}")
            requests.put(url_order, headers=headers, json=statut_update)
            requests.put(url_order, headers=headers, json=marker_off)
            with open('orders_bug.csv', mode='a', newline='') as file:
                csv_writer = csv.writer(file)
                csv_writer.writerow([id, num_order, statut_name, date_created])

        # Pour les états de production/expédition, on force sur "Livré" et on retire le marqueur
        elif statut_name in ["Mise en impression", "Préparation en cours", "Expédié"]:
            print(f"Mise à jour statut production vers Livré pour {num_order}")
            requests.put(url_order, headers=headers, json=statut_update)
            requests.put(url_order, headers=headers, json=marker_off)
    
        # Pour les problèmes de fichiers ou paiement, on log simplement sans changer le statut
        elif statut_name in ["En attente nouveau fichier pour BAT", "Fichiers non valides", "Paiement accepté", "Statut inconnu à corriger"]:
            print(f"Log anomalie : {statut_name} pour {num_order}")
            with open('orders_bug.csv', mode='a', newline='') as file:
                csv_writer = csv.writer(file)
                csv_writer.writerow([id, num_order, statut_name, date_created])
        
        # Pour tout autre état avec numéro fournisseur, on force "Livré" et on retire le marqueur
        else:
            requests.put(url_order, headers=headers, json=statut_update)
            requests.put(url_order, headers=headers, json=marker_off)

    # Cas où il n'y a PAS de numéro de commande fournisseur
    else:
        # On log simplement les différents états d'attente (paiement, fichiers, BAT) sans modification
        if statut_name in ["En attente de paiement", "Erreur de paiement", "Rappel de paiement J+3", 
                           "Rappel avant suppression", "En attente de reception des fichiers", 
                           "BAT en attente validation client", "BAT refusé", "BAT accepté", 
                           "En attente nouveau fichier pour BAT"]:
            print(f"Log commande sans fournisseur : {statut_name} pour {num_order}")
            with open('orders_bug.csv', mode='a', newline='') as file:
                csv_writer = csv.writer(file)
                csv_writer.writerow([id, num_order, statut_name, date_created])

# Affichage du nombre total de commandes traitées
print(f"Nombre total de commandes traitées : {compteur}")



    

