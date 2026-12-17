import logging
import requests
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from .models import Incident


def traiter_mesure(mesure):
    t = mesure.temperature
    if t is None:
        return
    incident = Incident.objects.filter(en_cours=True).first()
    if mesure.conforme:
        if incident:
            incident.cloturer(mesure.date)
    elif incident:
        incident.temperature_min = min(t, incident.temperature_min)
        incident.temperature_max = max(t, incident.temperature_max)
        incident.save()
    else:
        incident = Incident.objects.create(debut=mesure.date, temperature_min=t, temperature_max=t)
        if settings.ALERTES_ACTIVES:
            transaction.on_commit(lambda: notifier(incident))


def notifier(incident):
    texte = f"Incident #{incident.pk} : {incident.temperature_min} °C hors plage (2–8 °C)."
    if settings.ALERT_EMAIL_RECIPIENT:
        try:
            send_mail("Cold Chain", texte, settings.EMAIL_HOST_USER, [settings.ALERT_EMAIL_RECIPIENT])
        except Exception:
            logging.warning("Échec de l'envoi Gmail pour l'incident %s", incident.pk)
    if settings.TELEGRAM_TOKEN and settings.TELEGRAM_CHAT_ID:
        try:
            reponse = requests.post(
                f"https://api.telegram.org/bot{settings.TELEGRAM_TOKEN}/sendMessage",
                json={"chat_id": settings.TELEGRAM_CHAT_ID, "text": texte}, timeout=5)
            reponse.raise_for_status()
        except requests.RequestException:
            logging.warning("Échec de l'envoi Telegram pour l'incident %s", incident.pk)
