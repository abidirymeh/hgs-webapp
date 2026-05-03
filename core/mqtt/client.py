import paho.mqtt.client as mqtt
import json
import os
import threading
import time
from django.conf import settings

class AWSIoTMQTTClient:
    _instance = None
    _client = None
    _connected = False
    _current_door_state = False  # Stocke l'état actuel
    _last_door_update = 0
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._client is None:
            self._client = mqtt.Client()
            self._setup_tls()
            self._setup_callbacks()
    
    def _setup_tls(self):
        """Configurer TLS pour AWS IoT Core avec vos certificats"""
        try:
            base_dir = settings.BASE_DIR
            ca_path = os.path.join(base_dir, 'certs', 'AmazonRootCA1.pem')
            cert_path = os.path.join(base_dir, 'certs', 'certificate.pem.crt')
            key_path = os.path.join(base_dir, 'certs', 'private.pem.key')
            
            self._client.tls_set(
                ca_certs=ca_path,
                certfile=cert_path,
                keyfile=key_path,
                cert_reqs=mqtt.ssl.CERT_REQUIRED,
                tls_version=mqtt.ssl.PROTOCOL_TLSv1_2
            )
            print("✅ TLS configuré avec succès")
        except Exception as e:
            print(f"❌ Erreur TLS: {e}")
    
    def _setup_callbacks(self):
        """Configurer les callbacks MQTT"""
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message
        self._client.on_disconnect = self._on_disconnect
    
    def _on_connect(self, client, userdata, flags, rc):
        """Callback appelé lors de la connexion"""
        if rc == 0:
            print("✅ Connecté à AWS IoT Core")
            self._connected = True
            self._client.subscribe("hgs/#")
            self._client.subscribe("hgs/actuators/door")      # État de la porte (NOUVEAU)

            self._client.subscribe("hgs/device/shadow/update/#")
        else:
            print(f"❌ Erreur de connexion: {rc}")
    
    def get_door_state(self):
        """Retourner l'état actuel de la porte"""
        return self._current_door_state
    
    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode('utf-8'))
            topic = msg.topic
            
            print(f"📨 Message reçu - Topic: {topic}")
            print(f"   Payload: {payload}")
            
            if topic == "hgs/actuators/door":
                door_state = payload.get('door', 'unknown')
                current_time = time.time()
                
                # Convertir en booléen
                is_open = (door_state == "opened" or door_state == "open")
                
                # Mettre à jour l'état stocké
                if is_open != self._current_door_state:
                    self._current_door_state = is_open
                    self._last_door_update = current_time
                    print(f"🚪 État porte CHANGÉ: {'OUVERTE' if is_open else 'FERMEE'}")
                    
                    # Mettre à jour la base de données
                    from core.models import SensorData
                    latest = SensorData.objects.first()
                    if latest:
                        latest.door = is_open
                        latest.save(update_fields=['door'])
                        print(f"✅ Base mise à jour")
                else:
                    print(f"🚪 État porte inchangé: {'OUVERTE' if is_open else 'FERMEE'}")
            
            # Traiter les capteurs
            if "sensors" in topic:
                self._process_sensor_data(payload)
                
        except Exception as e:
            print(f"❌ Erreur: {e}")
    def _on_disconnect(self, client, userdata, rc):
        """Callback appelé lors de la déconnexion"""
        print("⚠️ Déconnecté d'AWS IoT Core")
        self._connected = False
        time.sleep(5)
        self.connect(settings.AWS_IOT_ENDPOINT, 8883)
    def _process_actuator_feedback(self, data):
        
        # Gestion de la lampe
        if 'lamp' in data:
            lamp_state = data['lamp']
            print(f"💡 État de la lampe: {lamp_state}")
            
            # Option: Sauvegarder l'état en base
            try:
                from core.models import ActuatorState
                ActuatorState.objects.update_or_create(
                    name='lamp',
                    defaults={'state': lamp_state}
                )
            except:
                pass
        
        # Gestion de la porte (NOUVEAU)
        if 'door' in data:
            door_state = data['door']
            print(f"🚪 État de la porte: {door_state}")
            
            # Mettre à jour l'état dans SensorData ou ActuatorState
            try:
                from core.models import SensorData, ActuatorState
                
                # Option 1: Sauvegarder dans ActuatorState
                ActuatorState.objects.update_or_create(
                    name='door',
                    defaults={'state': door_state}
                )
                
                # Option 2: Mettre à jour la dernière entrée SensorData
                latest = SensorData.objects.first()
                if latest:
                    latest.door = (door_state == 'open' or door_state == True)
                    latest.save(update_fields=['door'])
                    print(f"✅ État porte mis à jour dans SensorData: {latest.door}")
                    
            except Exception as e:
                print(f"❌ Erreur mise à jour porte: {e}")
        
        # Gestion générique
        if 'state' in data:
            print(f"⚙️ État actionneur: {data['state']}")
    def _process_sensor_data(self, data):
        try:
            from core.models import SensorData, Alert
            
            # Sauvegarde directe (les noms correspondent déjà)
            sensor_data = SensorData.objects.create(
                temp=data.get('temp', 22.0),
                smoke=data.get('smoke', 0),
                lpg=data.get('lpg', 0),
                co=data.get('co', 0),
                water_level=data.get('water_level', 0),
                #door=data.get('door', False)
            )
            
            print(f"✅ Données sauvegardées: T={sensor_data.temp}°C | Fumée={sensor_data.smoke}ppm | Gaz={sensor_data.lpg}ppm | CO={sensor_data.co}ppm | Eau={sensor_data.water_level}%")
            
            # Vérifier les alertes
            self._check_thresholds(data)
            
        except Exception as e:
            print(f"❌ Erreur sauvegarde: {e}")
        
    def _check_thresholds(self, data):
        from core.models import Alert
        
        co_value = data.get('co', 0)
        smoke_value = data.get('smoke', 0)
        gas_value = data.get('lpg', 0)
        temp = data.get('temp', 22.0)
        water_value = data.get('water_level', 0)
        
        # ALERTE CO
        if co_value > 100:
            Alert.objects.create(
                type='CO',
                severity='CRITICAL',
                value=f"CO: {co_value} ppm - DANGER MORTEL !",
                action_taken="Évacuation"
            )
            print(f"💀 ALERTE CO CRITIQUE: {co_value} ppm")
        elif co_value > 50:
            Alert.objects.create(
                type='CO',
                severity='HIGH',
                value=f"CO: {co_value} ppm",
                action_taken="Aération"
            )
            print(f"⚠️ ALERTE CO: {co_value} ppm")
        
        # ALERTE INCENDIE
        if smoke_value > 800:
            Alert.objects.create(
                type='FIRE',
                severity='CRITICAL',
                value=f"Fumée: {smoke_value} ppm",
                action_taken="Sirène"
            )
            print(f"🔥 ALERTE INCENDIE: {smoke_value} ppm")
        
        # ALERTE GAZ
        if gas_value > 1000:
            Alert.objects.create(
                type='GAS',
                severity='HIGH',
                value=f"Gaz: {gas_value} ppm",
                action_taken="Coupure"
            )
            print(f"💨 ALERTE GAZ: {gas_value} ppm")
        
        # ALERTE INONDATION
        if water_value > 30:
            Alert.objects.create(
                type='FLOOD',
                severity='HIGH',
                value=f"Inondation: {water_value}%",
                action_taken="Coupure eau"
            )
            print(f"💧 ALERTE INONDATION: {water_value}%")
        
        # ALERTE TEMPÉRATURE
        if temp > 35:
            Alert.objects.create(
                type='TEMP_HIGH',
                severity='MEDIUM',
                value=f"Température: {temp}°C",
                action_taken="Ventilation"
            )
            print(f"🌡️ ALERTE CHALEUR: {temp}°C")
    
    def connect(self, endpoint, port=8883):
        """Connecter au broker AWS IoT Core"""
        try:
            self._client.connect(endpoint, port, 60)
            self._client.loop_start()
            return True
        except Exception as e:
            print(f"❌ Erreur de connexion: {e}")
            return False
    def publish_alarm_toggle(self):
        """Publier une commande pour toggler l'alarme (alterner on/off)"""
        if not self._connected:
            print("❌ Non connecté à AWS IoT Core")
            return False, None
        
        import os
        from django.conf import settings
        
        # Lire l'état actuel
        state_file = os.path.join(settings.BASE_DIR, "alarm_state.txt")
        if os.path.exists(state_file):
            with open(state_file, "r") as f:
                current_state = f.read().strip()
        else:
            current_state = "active"
        
        # Toggle
        new_state = "disabled" if current_state == "active" else "active"
        
        # Sauvegarder
        with open(state_file, "w") as f:
            f.write(new_state)
        
        # Publier la commande MQTT
        mqtt_state = "off" if new_state == "disabled" else "on"
        payload = json.dumps({"alarm": mqtt_state})
        topic = "hgs/actuators/alarm"
        result = self._client.publish(topic, payload, qos=1)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"🔔 Alarme togglée: {new_state} (publié {mqtt_state})")
            return True, new_state
        else:
            print(f"❌ Erreur publication: {result.rc}")
            return False, None
    def publish_lamp_command(self, state):
        """Publier une commande pour la lampe"""
        if not self._connected:
            print("❌ Non connecté à AWS IoT Core")
            return False
        
        payload = json.dumps({"lamp": state})
        result = self._client.publish("hgs/actuators/lamp", payload, qos=1)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"💡 Commande lampe publiée: {state}")
            return True
        else:
            print(f"❌ Erreur publication: {result.rc}")
            return False
    
    def publish_door_command(self, state):
        if not self._connected:
            print("❌ Non connecté à AWS IoT Core")
            return False
        
        payload = json.dumps({"door": state})
        result = self._client.publish("hgs/actuators/door", payload, qos=1)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"🚪 Commande porte publiée: {state}")
            return True
        else:
            print(f"❌ Erreur publication porte: {result.rc}")
            return False
    def publish_command(self, actuator, state):
        """Publier une commande générique vers un actionneur"""
        if not self._connected:
            print("❌ Non connecté à AWS IoT Core")
            return False
        
        topic = f"hgs/actuators/{actuator}"
        payload = json.dumps({"state": state})
        result = self._client.publish(topic, payload, qos=1)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"✅ Commande publiée: {topic} -> {state}")
            return True
        else:
            print(f"❌ Erreur publication: {result.rc}")
            return False
    def publish_lamp_toggle(self):
        """Publier une commande pour toggler la lampe (changer d'état)"""
        if not self._connected:
            print("❌ Non connecté à AWS IoT Core")
            return False
        
        # Lire l'état depuis le fichier ou la mémoire
        import os
        state_file = os.path.join(settings.BASE_DIR, "lamp_state.txt")
        
        # Lire le dernier état
        if os.path.exists(state_file):
            with open(state_file, "r") as f:
                last_state = f.read().strip()
        else:
            last_state = "off"
        
        # Toggle
        new_state = "off" if last_state == "on" else "on"
        
        # Sauvegarder le nouvel état
        with open(state_file, "w") as f:
            f.write(new_state)
        
        # Publier
        payload = json.dumps({"lamp": new_state})
        result = self._client.publish("hgs/actuators/lamp", payload, qos=1)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"💡 Lampe togglée: {new_state}")
            return True, new_state
        else:
            print(f"❌ Erreur publication: {result.rc}")
            return False, None
    def is_connected(self):
        return self._connected

# Instance globale
mqtt_client = AWSIoTMQTTClient()