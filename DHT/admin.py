from django.contrib import admin
from .models import Dht11, Incident, Operateur


@admin.register(Dht11)
class MesureAdmin(admin.ModelAdmin):
    list_display = ("id", "temperature", "humidity", "date")
    ordering = ("-date",)


@admin.register(Operateur)
class OperateurAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "telephone")


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("id", "debut", "fin", "temperature_min", "temperature_max", "ack1", "ack2", "ack3")
    list_filter = ("en_cours",)
