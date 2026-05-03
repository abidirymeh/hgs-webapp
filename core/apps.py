from django.apps import AppConfig
import threading

class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = 'Système HGS'
    
    def ready(self):
        """Démarrer le client MQTT au lancement de Django"""
        # Éviter de démarrer pendant les migrations
        import os
        if os.environ.get('RUN_MAIN') or not os.environ.get('DJANGO_AUTORELOAD'):
            self._start_mqtt_client()
    
    def _start_mqtt_client(self):
        """Démarrer le client MQTT dans un thread séparé"""
        try:
            from django.conf import settings
            from core.mqtt.client import mqtt_client
            
            def start():
                mqtt_client.connect(settings.AWS_IOT_ENDPOINT, settings.AWS_IOT_PORT)
            
            thread = threading.Thread(target=start, daemon=True)
            thread.start()
            print("🚀 Client MQTT démarré")
        except Exception as e:
            print(f"❌ Erreur démarrage MQTT: {e}")