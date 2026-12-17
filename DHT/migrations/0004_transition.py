from django.db import migrations


def verifier_tables(apps, schema_editor):
    for nom in ("Incident", "Operateur"):
        if apps.get_model("DHT", nom).objects.exists():
            raise RuntimeError("Anciennes données détectées dans " + nom + ". Migration interrompue pour les préserver.")


class Migration(migrations.Migration):
    dependencies = [("DHT", "0003_operateur_incident")]
    operations = [
        migrations.RunPython(verifier_tables),
        migrations.DeleteModel("Incident"),
        migrations.DeleteModel("Operateur"),
    ]
