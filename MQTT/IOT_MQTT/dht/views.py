from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.timezone import localtime
import paho.mqtt.publish as publish
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Dht11
from .serializers import Dht11Serializer


def _publish_led(state, device_id="esp8266-001"):
    """Publish a validated LED command ('ON' or 'OFF') to the configured MQTT broker."""
    topic = settings.MQTT_TOPIC_LED_FMT.format(device_id=device_id)
    publish.single(
        topic,
        payload=state,
        hostname=settings.MQTT_HOST,
        port=settings.MQTT_PORT,
        qos=1,
        retain=True,
    )


@api_view(['GET'])
def dht_list(request):
    data = Dht11.objects.all().order_by('-dt')
    serializer = Dht11Serializer(data, many=True)
    return Response(serializer.data)


@api_view(['POST'])
def led_device_command(request, device_id):
    state = str(request.data.get("state", "")).strip().upper()
    if state not in ["ON", "OFF"]:
        return Response({"error": "state doit être ON ou OFF"}, status=400)

    try:
        _publish_led(state, device_id=device_id)
    except Exception as exc:
        return Response({"error": f"Erreur MQTT : {exc}"}, status=503)

    return Response({"device": device_id, "etat": state})


def dashboard(request):
    return render(request, "dht/dashboard.html")


@api_view(["GET"])
def dht_json(request):
    qs = Dht11.objects.all().order_by("-dt")
    latest = qs.first()
    last = qs[:50]

    def fmt(obj):
        return {
            "temp": obj.temp,
            "hum": obj.hum,
            "dt": localtime(obj.dt).strftime("%Y-%m-%d %H:%M:%S"),
        }

    return Response({
        "latest": fmt(latest) if latest else None,
        "last": [fmt(x) for x in last],
    })


def led_on(request):
    try:
        _publish_led("ON")
    except Exception as exc:
        return JsonResponse({"status": "error", "message": str(exc)}, status=503)
    return JsonResponse({"status": "LED ON envoyé"})


def led_off(request):
    try:
        _publish_led("OFF")
    except Exception as exc:
        return JsonResponse({"status": "error", "message": str(exc)}, status=503)
    return JsonResponse({"status": "LED OFF envoyé"})


def led_command(request):
    cmd = (request.GET.get("cmd") or "").strip().upper()
    if cmd not in ["ON", "OFF"]:
        return JsonResponse({"status": "error", "message": "cmd doit être ON ou OFF"}, status=400)

    try:
        _publish_led(cmd)
    except Exception as exc:
        return JsonResponse({"status": "error", "message": str(exc)}, status=503)

    return JsonResponse({"status": "ok", "cmd": cmd})
