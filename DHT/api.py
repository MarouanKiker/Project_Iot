from django.db import transaction
from django.conf import settings
from django.utils.crypto import constant_time_compare
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.response import Response
from .models import Dht11
from .serializers import DHT11serialize
from .services import traiter_mesure


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def Dlist(request):
    mesures = Dht11.objects.order_by("date", "id")
    return Response({"data": DHT11serialize(mesures, many=True).data})


class CapteurAutorise(BasePermission):
    def has_permission(self, request, view):
        if not settings.HEBERGE:
            return True
        cle = request.headers.get("X-Sensor-Key", "")
        return bool(settings.SENSOR_KEY) and constant_time_compare(cle, settings.SENSOR_KEY)


class Dhtviews(generics.CreateAPIView):
    serializer_class = DHT11serialize
    authentication_classes = []
    permission_classes = [CapteurAutorise]

    @transaction.atomic
    def perform_create(self, serializer):
        mesure = serializer.save()
        traiter_mesure(mesure)
