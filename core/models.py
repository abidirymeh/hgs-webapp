from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class SensorData(models.Model):
    timestamp = models.DateTimeField(default=timezone.now)
    temp = models.FloatField(default=22.0, help_text="Température en °C")
    smoke = models.FloatField(default=0, help_text="Fumée en ppm")
    lpg = models.FloatField(default=0, help_text="Gaz LPG en ppm")
    co = models.FloatField(default=0, help_text="Monoxyde de carbone en ppm")
    water_level = models.FloatField(default=0, help_text="Niveau d'eau 0-100%")
    door = models.BooleanField(default=False, help_text="Porte ouverte")
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.timestamp} - T:{self.temp}°C | CO:{self.co}ppm | Eau:{self.water_level}%"
class AlarmState(models.Model):
    is_disabled = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Alarme: {'DÉSACTIVÉE' if self.is_disabled else 'ACTIVE'}"
class Alert(models.Model):
    ALERT_TYPES = [
        ('FIRE', 'Incendie'),
        ('lpg', 'Fuite de gaz'),
        ('CO', 'Monoxyde de carbone'),
        ('FLOOD', 'Inondation'),
        ('INTRUSION', 'Intrusion'),
        ('TEMP_HIGH', 'Température élevée'),
    ]
    
    SEVERITY = [
        ('CRITICAL', 'Critique'),
        ('HIGH', 'Élevée'),
        ('MEDIUM', 'Moyenne'),
        ('LOW', 'Basse'),
    ]
    
    type = models.CharField(max_length=20, choices=ALERT_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITY, default='MEDIUM')
    value = models.CharField(max_length=100)
    action_taken = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_type_display()} - {self.created_at}"

class UserPreference(models.Model):
    MODE_CHOICES = [
        ('PRESENT', 'Présence'),
        ('AWAY', 'Absence'),
        ('NIGHT', 'Nuit'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='PRESENT')
    temp_max = models.FloatField(default=35.0)
    temp_min = models.FloatField(default=5.0)
    lpg_threshold = models.FloatField(default=1000)
    smoke_threshold = models.FloatField(default=800)
    co_threshold = models.FloatField(default=50)
    notifications_enabled = models.BooleanField(default=True)
    notification_email = models.EmailField(blank=True, null=True)
    
    def __str__(self):
        return f"Préférences de {self.user.username}"

class CommandHistory(models.Model):
    COMMAND_TYPES = [
        ('LIGHT_ON', 'Allumage lumière'),
        ('LIGHT_OFF', 'Extinction lumière'),
        ('SIREN_OFF', 'Désactivation sirène'),
    ]
    
    command = models.CharField(max_length=20, choices=COMMAND_TYPES)
    triggered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    executed_at = models.DateTimeField(default=timezone.now)
    success = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-executed_at']
    
    def __str__(self):
        return f"{self.get_command_display()} - {self.executed_at}"