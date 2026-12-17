from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from .models import Dht11, Incident, Operateur


@override_settings(ALERTES_ACTIVES=False, HEBERGE=False)
class ColdChainTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for role in Operateur.Role.values:
            user = User.objects.create_user(role.lower(), password="test-local")
            Operateur.objects.create(user=user, role=role, telephone="000")

    def envoyer(self, t):
        r = self.client.post("/api/post", {"temp": t, "hum": 50}, content_type="application/json")
        self.assertEqual(r.status_code, 201)

    def test_sequence(self):
        self.envoyer(5)
        self.assertFalse(Incident.objects.exists())
        self.envoyer(9)
        i = Incident.objects.get()
        self.assertEqual((i.temperature_min, i.temperature_max), (9, 9))
        for t in [11, 1, 6]:
            self.envoyer(t)
        i.refresh_from_db()
        self.assertEqual((i.temperature_min, i.temperature_max), (1, 11))
        self.assertFalse(i.en_cours)
        self.assertEqual(i.duree, i.fin - i.debut)
        for t in [2, 8]:
            self.envoyer(t)
        self.assertEqual(Incident.objects.count(), 1)
        self.envoyer(9)
        self.envoyer(None)
        self.assertEqual(Incident.objects.count(), 2)
        self.assertEqual(Incident.objects.get(en_cours=True).temperature_min, 9)

    def test_duree(self):
        from django.utils import timezone
        debut = timezone.now()
        for n,t in enumerate([5,9,11,1,6]):
            with patch("django.utils.timezone.now", return_value=debut+timedelta(minutes=n*20)):
                self.envoyer(t)
        self.assertEqual(Incident.objects.get().duree, timedelta(hours=1))

    def test_acces(self):
        for url in ["/", "/latest/", "/incidents/", "/graph_temp/", "/graph_hum/"]:
            self.assertEqual(self.client.get(url).status_code, 302)
        for url in ["/api", "/list/"]:
            self.assertEqual(self.client.get(url).status_code, 403)
        self.assertContains(self.client.post("/login/", {"username":"tech","password":"faux"}), "errorlist")
        self.assertEqual(self.client.post("/login/", {"username":"tech","password":"test-local"}).status_code, 302)
        self.assertEqual(self.client.get("/latest/").status_code, 404)
        for url in ["/", "/api", "/list/", "/incidents/", "/graph_temp/", "/graph_hum/"]:
            self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post("/logout/")
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_ack(self):
        self.envoyer(9)
        i = Incident.objects.get()
        url = f"/incidents/{i.pk}/ack/"
        for n,nom in enumerate(["tech","manager","ceo"], 1):
            self.client.force_login(User.objects.get(username=nom))
            self.assertContains(self.client.get("/incidents/"), "Acquitter")
            self.assertEqual(self.client.get(url).status_code, 405)
            self.assertEqual(self.client.post(url, {"message":nom, "role":"CEO"}).status_code, 302)
            self.assertNotContains(self.client.get("/incidents/"), "Acquitter")
            self.assertEqual(self.client.post(url, {"message":"modifié"}).status_code, 403)
            i.refresh_from_db()
            self.assertEqual(sum([i.ack1,i.ack2,i.ack3]), n)
            self.assertIsNone(i.fin)
        self.assertEqual([i.message1,i.message2,i.message3], ["tech","manager","ceo"])

    def test_sans_profil_et_doublon(self):
        user = User.objects.create_user("invite")
        self.client.force_login(user)
        self.assertEqual(self.client.get("/incidents/").status_code, 403)
        self.assertEqual(self.client.post("/incidents/1/ack/").status_code, 403)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Operateur.objects.create(user=user, role="TECH", telephone="123")

    def test_esp_et_compteurs(self):
        r = self.client.post("/post/", {"temperature":1,"humidity":45}, content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.client.force_login(User.objects.get(username="tech"))
        self.assertEqual(self.client.get("/").context["ouverts"], 1)
        self.envoyer(6)
        self.envoyer(None)
        page = self.client.get("/")
        self.assertEqual((page.context["ouverts"],page.context["clos"]), (0,1))
        self.assertIsNone(self.client.get("/latest/").json()["temperature"])

    def test_mesure_invalide(self):
        self.assertEqual(self.client.post("/post/", {"temperature":"abc","humidity":50}).status_code, 400)
        self.assertFalse(Dht11.objects.exists())

    @override_settings(HEBERGE=True, SENSOR_KEY="cle-de-test")
    def test_capteur_heberge(self):
        for url in ["/api/post", "/post/"]:
            data = {"temperature": 5, "humidity": 50}
            self.assertEqual(self.client.post(url, data).status_code, 403)
            self.assertEqual(self.client.post(url, data, HTTP_X_SENSOR_KEY="invalide").status_code, 403)
            self.assertEqual(self.client.post(url, data, HTTP_X_SENSOR_KEY="cle-de-test").status_code, 201)
        self.assertEqual(Dht11.objects.count(), 2)
