from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import Dht11, Incident, Operateur


def compteurs():
    return {"ouverts": Incident.objects.filter(en_cours=True).count(),
            "clos": Incident.objects.filter(en_cours=False).count()}


@login_required
def dashboard(request):
    mesures = Dht11.objects.order_by("-date", "-id")
    return render(request, "dashboard.html", {
        **compteurs(), "derniere": mesures.first(), "historique": mesures[:50],
        "courbe": list(mesures.values("id", "temperature", "humidity", "date")[:60])[::-1],
        "humidite": request.path == "/graph_hum/",
    })


@login_required
def latest_json(request):
    m = Dht11.objects.order_by("-date", "-id").first()
    if not m:
        return JsonResponse({"detail": "Aucune mesure"}, status=404)
    return JsonResponse({"id": m.pk, "temperature": m.temperature,
                         "humidity": m.humidity, "timestamp": m.date})


@login_required
def incidents(request):
    if not hasattr(request.user, "operateur"):
        return HttpResponseForbidden("Profil requis")
    return render(request, "incidents.html", {
        **compteurs(), "incidents": Incident.objects.order_by("-debut", "-id")})


@login_required
@require_POST
def acquitter(request, pk):
    if not hasattr(request.user, "operateur"):
        return HttpResponseForbidden("Profil requis")
    incident = get_object_or_404(Incident, pk=pk)
    n = {"TECH": 1, "MANAGER": 2, "CEO": 3}[request.user.operateur.role]
    ack, message = f"ack{n}", f"message{n}"
    if getattr(incident, ack):
        return HttpResponseForbidden("Déjà acquitté")
    setattr(incident, ack, True)
    setattr(incident, message, request.POST.get("message", "").strip())
    incident.save(update_fields=[ack, message])
    return redirect("incidents")
