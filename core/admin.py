from django.contrib import admin
from .models import SensorData, Alert, UserPreference, CommandHistory

@admin.register(SensorData)
class SensorDataAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'temp', 'smoke', 'lpg', 'water_level', 'door']
    list_filter = ['timestamp', 'water_level', 'door']
    search_fields = ['temp']

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'type', 'severity', 'value', 'is_resolved']
    list_filter = ['type', 'severity', 'is_resolved']
    search_fields = ['value']

@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ['user', 'mode', 'temp_max', 'temp_min']
    search_fields = ['user__username']

@admin.register(CommandHistory)
class CommandHistoryAdmin(admin.ModelAdmin):
    list_display = ['command', 'triggered_by', 'executed_at', 'success']
    list_filter = ['command', 'success']