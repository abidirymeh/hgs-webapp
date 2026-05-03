#  Home Guardian System (HGS) 
Application web Django pour la visualisation et le contrôle du système de sécurité domestique HGS.
---
##  À propos

Cette application web fait partie du projet **Home Guardian System (HGS)**. Elle permet de :

- Visualiser en temps réel les données des capteurs (température, fumée, gaz, CO, inondation, porte)
- Consulter l'historique des alertes et événements
- Contrôler à distance les actionneurs (éclairage, alarme , )
- Recevoir et afficher les données provenant d'AWS IoT Core
Les données sont collectées par la passerelle (maquette) et envoyées vers AWS IoT Core. Cette application web se connecte à AWS IoT Core pour récupérer et afficher ces données via un client MQTT.
---

## Table des matières

- [🪧 À propos](#-à-propos)
- [📦 Prérequis](#-prérequis)
- [🚀 Installation](#-installation)
- [🛠️ Utilisation](#-utilisation)
- [🏗️ Architecture](#-architecture)
- [📡 Flux de données](#-flux-de-données)
- [🏗️ Construit avec](#-construit-avec)
- [📚 Documentation](#-documentation)
- [📝 Licence](#-licence)

---
## 📦 Prérequis

| Outil | Version | Description |
|-------|---------|-------------|
| [Python](https://www.python.org/downloads/) | 3.10.11 | Langage principal |
| [Django](https://www.djangoproject.com/) | 4.2.7 | Framework web |
| [AWS CLI](https://aws.amazon.com/cli/) | 2.1.11 | Interface AWS (environnement distant) |
| [Compte AWS](https://aws.amazon.com/) | - | Pour AWS IoT Core |

### Dépendances Python

```txt
Django==4.2.7
paho-mqtt==1.6.1
django-cors-headers==4.3.1
Pillow==10.1.0
channels==4.0.0
channels-redis==4.1.0
redis==7.4.0
asgiref==3.11.1
sqlparse==0.5.5
typing_extensions==4.15.0


🚀 Installation
1. Cloner le dépôt
git clone https://github.com/rimehabidi-rgb/hgs-webapp.git
cd hgs-webapp
2. Créer et activer l’environnement virtuel
Windows
python -m venv venv
venv\Scripts\activate
Linux / macOS
python3 -m venv venv
source venv/bin/activate
3. Installer les dépendances
pip install -r requirements.txt
4. Configurer les certificats AWS IoT Core

Placez les certificats fournis par AWS dans le dossier certs/

certs/
├── AmazonRootCA1.pem
├── certificate.pem.crt
└── private.pem.key
5. Configurer la connexion AWS

Modifiez le fichier hgs/settings.py avec l’endpoint AWS IoT Core :

AWS_IOT_ENDPOINT = "a3ks8vycyt0g22-ats.iot.us-east-1.amazonaws.com"
AWS_IOT_PORT = 8883
AWS_IOT_CERT_PATH = os.path.join(BASE_DIR, 'certs', 'certificate.pem.crt')
AWS_IOT_KEY_PATH = os.path.join(BASE_DIR, 'certs', 'private.pem.key')
AWS_IOT_CA_PATH = os.path.join(BASE_DIR, 'certs', 'AmazonRootCA1.pem')
6. Appliquer les migrations
python manage.py makemigrations
python manage.py migrate
7. Créer un superutilisateur
python manage.py createsuperuser
8. Lancer le serveur
python manage.py runserver

Accédez à l’application :

http://127.0.0.1:8000
🛠️ Utilisation
Connexion
Ouvrez http://127.0.0.1:8000
Connectez-vous avec vos identifiants
Interface Dashboard

Le tableau de bord affiche en temps réel :

🌡️ Température ambiante
🔥 Détection fumée
💨 Gaz LPG
☠️ Monoxyde de carbone (CO)
💧 Niveau d’eau / inondation
🚪 État de la porte d’entrée
💡 État de l’éclairage
🔔 État de l’alarme
Panneau de contrôle

Depuis l’interface, vous pouvez envoyer des commandes :

Commande	Action
Allumer	💡 Allumer la lampe
Éteindre	🌙 Éteindre la lampe
Toggle	🔄 Inverser l’état de la lampe
Désactiver alarme	🔕 Désactiver l’alarme


Page Historique

Consultez :

L’historique complet des alertes
Les graphiques de distribution des alertes
Les dernières alertes en temps réel
Export CSV des données
Endpoints API
Endpoint	Méthode	Description
/api/sensors/latest/	GET	Dernières données des capteurs
/api/alerts/history/	GET	Historique des alertes
/api/command/	POST	Envoyer une commande
/api/door/state/	GET	État de la porte
/api/alarm/state/	GET	État de l’alarme
/api/alarm/toggle/	POST	Activer / Désactiver l’alarme
/api/statistics/	GET	Statistiques globales
/api/mqtt/status/	GET	Statut de connexion MQTT
Script d’écoute MQTT (ecouter.py)

Pour vérifier que les données arrivent bien sur AWS IoT Core, utilisez le script suivant :

import paho.mqtt.client as mqtt
import ssl
import json

endpoint = "a3ks8vycyt0g22-ats.iot.us-east-1.amazonaws.com"
port = 8883
topic = "hgs/sensors/data"

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        print(f"\n📨 Message reçu sur {msg.topic}:")
        print(f"   {payload}")
    except Exception as e:
        print(f"Erreur: {e}")

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ Connecté à AWS IoT Core")
        print(f"📡 En écoute sur le topic : {topic}")
        client.subscribe(topic)
    else:
        print(f"❌ Erreur de connexion : {rc}")

client = mqtt.Client()

client.tls_set(
    ca_certs="AmazonRootCA1.pem",
    certfile="certificate.pem.crt",
    keyfile="private.pem.key"
)

client.on_connect = on_connect
client.on_message = on_message

client.connect(endpoint, port)

print("🚀 Démarrage de l’écoute...")
print("Appuyez sur Ctrl+C pour arrêter\n")

client.loop_forever()
Exécution du script
python ecouter.py
🏗️ Architecture du système
Le système HGS est composé de trois parties qui communiquent entre elles :

1. Maquette + Passerelle (collègue) : Simule les capteurs (température, fumée, gaz, CO, inondation, porte) et envoie les données vers AWS IoT Core.

2. AWS IoT Core : Plateforme cloud qui reçoit toutes les données sur le topic hgs/sensors/data via l'endpoint a3ks8vycyt0g22-ats.iot.us-east-1.amazonaws.com.

3. Application web Django (moi) : Se connecte à AWS IoT Core, récupère les données en temps réel et les affiche sur trois pages : Dashboard (vue temps réel), Historique (alertes passées) et Contrôle (envoi de commandes).

Flux des données

La maquette + passerelle simule les capteurs 
Les données sont publiées sur AWS IoT Core (hgs/sensors/data)
AWS IoT Core reçoit et stocke les données
Django se connecte via MQTT avec les certificats
Les données s’affichent en temps réel sur le dashboard
Les commandes sont envoyées vers AWS IoT Core

## 🏗️ Construit avec

| Technologie | Version | Description |
|-------------|---------|-------------|
| Django | 4.2.7 | Framework web Python |
| Python | 3.10.11 | Langage principal |
| paho-mqtt | 1.6.1 | Client MQTT Python |
| SQLite3 | - | Base de données |
| Chart.js | - | Graphiques et visualisation |
| Font Awesome | - | Icônes |
| AWS IoT Core | - | Plateforme cloud |


Structure du projet
hgs_webapp/
├── certs/
│   ├── AmazonRootCA1.pem
│   ├── certificate.pem.crt
│   └── private.pem.key
│
├── core/
│   ├── migrations/
│   ├── mqtt/
│   │   ├── __init__.py
│   │   └── client.py
│   │
│   ├── templates/
│   │   ├── dashboard.html
│   │   ├── historique.html
│   │   └── login.html
│   │
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
│
├── hgs/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── venv/
├── db.sqlite3
├── manage.py
├── ecouter.py
└── requirements.txt
📚 Documentation
Documentation Django
Documentation AWS IoT Core
Documentation paho-mqtt
📝 Licence
Ce projet est sous licence MIT — voir le fichier LICENSE.