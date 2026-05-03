from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),  # Ajout de la vue logout
    path('historique/', views.historique_view, name='historique'),
    path('parametres/', views.parametres_view, name='parametres'),
    path('api/command/', views.send_command, name='send_command'),
    path('api/sensors/latest/', views.get_latest_sensors, name='latest_sensors'),
    path('api/alerts/history/', views.get_alerts_history, name='alerts_history'),
    path('api/door/state/', views.get_door_state, name='door_state'),
    path('api/alarm/state/', views.get_alarm_state, name='alarm_state'),
path('api/alarm/toggle/', views.disable_alarm, name='alarm_toggle'),
]