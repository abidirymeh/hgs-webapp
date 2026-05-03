from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
import json

# Importation des modèles
from .models import SensorData, Alert, UserPreference, CommandHistory
from .forms import LoginForm, UserPreferenceForm

# Vue de login
def login_view(request):
    if request.user.is_authenticated:
        return redirect('/')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('/')
        else:
            return render(request, 'login.html', {'error': 'Identifiants invalides'})
    
    return render(request, 'login.html')

# Vue de logout personnalisée
def logout_view(request):
    logout(request)
    return redirect('/login/')

# Vue dashboard
def dashboard_view(request):
    if not request.user.is_authenticated:
        return redirect('/login/')
    
    # Récupérer toutes les données capteurs
    all_sensors = SensorData.objects.all()[:20]  # Derniers 20 enregistrements
    latest_data = SensorData.objects.first()
    active_alerts = Alert.objects.filter(is_resolved=False)[:5]
    
    context = {
        'user_name': request.user.username,
        'active_alerts': active_alerts,
        'latest_data': latest_data,
        'all_sensors': all_sensors,
        'user_prefs': None,
    }
    return render(request, 'dashboard.html', context)

# Vue historique
def historique_view(request):
    if not request.user.is_authenticated:
        return redirect('/login/')
    
    # Récupérer toutes les alertes et toutes les données
    alert_type = request.GET.get('type', '')
    if alert_type:
        alerts = Alert.objects.filter(type=alert_type)
    else:
        alerts = Alert.objects.all()
    
    sensor_history = SensorData.objects.all()[:100]
    
    context = {
        'alerts': alerts,
        'sensor_history': sensor_history,
        'selected_type': alert_type,
        'alert_choices': Alert.ALERT_TYPES,
    }
    return render(request, 'historique.html', context)

# Vue paramètres
def parametres_view(request):
    if not request.user.is_authenticated:
        return redirect('/login/')
    
    user_prefs, created = UserPreference.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = UserPreferenceForm(request.POST, instance=user_prefs)
        if form.is_valid():
            form.save()
            return JsonResponse({'status': 'success', 'message': 'Paramètres sauvegardés'})
        else:
            return JsonResponse({'status': 'error', 'errors': form.errors}, status=400)
    
    form = UserPreferenceForm(instance=user_prefs)
    return render(request, 'parametres.html', {'form': form, 'user_prefs': user_prefs})

# API commandes
@csrf_exempt
@require_http_methods(["POST"])
def send_command(request):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'error', 'message': 'Non authentifié'}, status=401)
    
    try:
        data = json.loads(request.body)
        command = data.get('command')
        
        from core.models import CommandHistory
        from core.mqtt.client import mqtt_client
        
        CommandHistory.objects.create(
            command=command.upper(),
            triggered_by=request.user
        )
        
        # Commandes
        if command == 'light_on':
            success = mqtt_client.publish_lamp_command('on')
            message = '💡 Lampe allumée'
            
        elif command == 'light_off':
            success = mqtt_client.publish_lamp_command('off')
            message = '🌙 Lampe éteinte'
            
        elif command == 'light_toggle':
            success, new_state = mqtt_client.publish_lamp_toggle()
            message = f'💡 Lampe togglée: {"allumée" if new_state == "on" else "éteinte"}'
            
        elif command == 'door_open':
            success = mqtt_client.publish_door_command('open')
            message = '🚪 Porte ouverte'
            
        elif command == 'door_close':
            success = mqtt_client.publish_door_command('close')
            message = '🚪 Porte fermée'
            
        elif command == 'siren_off':
            success = mqtt_client.publish_command('siren', 'off')
        elif command == 'alarm_toggle':
            success, new_state = mqtt_client.publish_alarm_toggle()
            message = f'🔔 Alarme {"désactivée" if new_state == "disabled" else "réactivée"}'
            message = '🔇 Sirène désactivée'
        elif command == 'alarm_off':
            success = mqtt_client.publish_alarm_command('off')
            message = '🔔 Alarme désactivée'
            # Optionnel: Sauvegarder l'état dans un fichier ou base
            import os
            from django.conf import settings
            alarm_file = os.path.join(settings.BASE_DIR, "alarm_state.txt")
            with open(alarm_file, "w") as f:
                f.write("disabled")
            
        else:
            return JsonResponse({'status': 'error', 'message': 'Commande inconnue'}, status=400)
        
        return JsonResponse({'status': 'success' if success else 'error', 'message': message})
        
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
# API dernières données (CORRIGÉE avec import)
def get_alarm_state(request):
    """Récupérer l'état de l'alarme"""
    from core.models import AlarmState
    alarm_state = AlarmState.objects.first()
    if not alarm_state:
        alarm_state = AlarmState.objects.create(is_disabled=False)
    
    return JsonResponse({
        'disabled': alarm_state.is_disabled,
        'status': 'disabled' if alarm_state.is_disabled else 'active'
    })

def disable_alarm(request):
    """API pour désactiver/réactiver l'alarme"""
    if request.method == 'POST':
        try:
            from core.models import AlarmState
            alarm_state = AlarmState.objects.first()
            if not alarm_state:
                alarm_state = AlarmState.objects.create(is_disabled=False)
            
            # Basculer l'état
            alarm_state.is_disabled = not alarm_state.is_disabled
            alarm_state.save()
            
            return JsonResponse({
                'status': 'success',
                'disabled': alarm_state.is_disabled,
                'message': 'Alarme désactivée' if alarm_state.is_disabled else 'Alarme réactivée'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})
def get_latest_sensors(request):
    """Récupérer les dernières données des capteurs"""
    latest = SensorData.objects.first()
    
    if latest:
        return JsonResponse({
            'temp': float(latest.temp),          
            'smoke': float(latest.smoke),        
            'lpg': float(latest.lpg),             
            'co': float(latest.co),              
            'water_level': float(latest.water_level),  
            #'door': latest.door,
            'timestamp': latest.timestamp.strftime('%H:%M:%S'),
            'datetime': latest.timestamp.strftime('%d/%m/%Y %H:%M:%S')
        })
    
    return JsonResponse({
        'temp': 22.5,
        'smoke': 0.0,
        'lpg': 0.0,
        'co': 0.0,
        'water_level': 0.0,
        'door': False,
        'timestamp': '--:--:--',
        'datetime': '--/--/---- --:--:--'
    })
# API toutes les données des capteurs 
def get_all_sensors(request):
    """Récupérer toutes les données des capteurs"""
    sensors = SensorData.objects.all()[:50]
    data = []
    for sensor in sensors:
        data.append({
            'id': sensor.id,
            'timestamp': sensor.timestamp.strftime('%d/%m/%Y %H:%M:%S'),
            'smoke': sensor.smoke,
            'lpg': sensor.lpg,
            'co': sensor.co if hasattr(sensor, 'co') else 0,
            'water_level': sensor.water_level,
            'door': sensor.door,
            'temp': sensor.temp
        })
    return JsonResponse({'sensors': data, 'count': len(data)})

# API historique alertes
def get_alerts_history(request):
    """Récupérer TOUT l'historique des alertes"""
    alerts = Alert.objects.all().order_by('-created_at')
    
    data = [{
        'type': alert.get_type_display(),
        'severity': alert.severity, 
        'value': alert.value,
        'action_taken': alert.action_taken,
        'created_at': alert.created_at.strftime('%d/%m/%Y %H:%M:%S'),
        'is_resolved': alert.is_resolved
    } for alert in alerts]
    
    return JsonResponse({'alerts': data})
@csrf_exempt
def get_door_state(request):
    """Récupérer l'état actuel de la porte depuis le client MQTT"""
    from core.mqtt.client import mqtt_client
    
    # Priorité à l'état du client MQTT
    mqtt_state = mqtt_client.get_door_state()
    
    # Fallback sur la base de données
    from core.models import SensorData
    latest = SensorData.objects.first()
    db_state = latest.door if latest else False
    
    # Utiliser l'état MQTT s'il existe, sinon la base
    door_state = mqtt_state if mqtt_state is not None else db_state
    
    return JsonResponse({
        'door': door_state,
        'status': 'open' if door_state else 'closed'
    })
def get_lamp_state(request):
    """Récupérer l'état de la lampe depuis le fichier"""
    import os
    from django.conf import settings
    
    state_file = os.path.join(settings.BASE_DIR, "lamp_state.txt")
    
    if os.path.exists(state_file):
        with open(state_file, "r") as f:
            lamp_state = f.read().strip()
    else:
        lamp_state = "off"
    
    return JsonResponse({
        'lamp': lamp_state,
        'status': 'on' if lamp_state == 'on' else 'off'
    })
# API statistiques (NOUVEAU)
def get_statistics(request):
    """Récupérer les statistiques des capteurs"""
    total_readings = SensorData.objects.count()
    
    # Dernière valeur
    latest = SensorData.objects.first()
    
    # Valeurs max
    max_temp = SensorData.objects.order_by('-temp').first()
    max_smoke = SensorData.objects.order_by('-smoke').first()
    max_lpg = SensorData.objects.order_by('-lpg').first()
    max_co = SensorData.objects.order_by('-co').first()
    
    # Nombre d'alertes
    active_alerts = Alert.objects.filter(is_resolved=False).count()
    total_alerts = Alert.objects.count()
    
    return JsonResponse({
        'total_readings': total_readings,
        'latest': {
            'temp': latest.temp if latest else 0,
            'smoke': latest.smoke if latest else 0,
            'lpg': latest.lpg if latest else 0,
            'co': latest.co if latest and hasattr(latest, 'co') else 0,
        },
        'max': {
            'temp': max_temp.temp if max_temp else 0,
            'smoke': max_smoke.smoke if max_smoke else 0,
            'lpg': max_lpg.lpg if max_lpg else 0,
            'co': max_co.co if max_co and hasattr(max_co, 'co') else 0,
        },
        'alerts': {
            'active': active_alerts,
            'total': total_alerts
        }
    })

# API statut MQTT
def mqtt_status(request):
    from core.mqtt.client import mqtt_client
    return JsonResponse({
        'connected': mqtt_client.is_connected(),
        'status': 'Connecté à AWS IoT Core' if mqtt_client.is_connected() else 'Déconnecté'
    })