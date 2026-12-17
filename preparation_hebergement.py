"""Préparer le .env PythonAnywhere et sauvegarder SQLite avant la migration."""
from datetime import datetime
from pathlib import Path
import secrets
import sqlite3
from dotenv import dotenv_values, set_key

base = Path(__file__).resolve().parent
env = base / ".env"
if not env.exists() or not (base / "db.sqlite3").exists():
    raise SystemExit("Vérifier le dossier PythonAnywhere, .env ou db.sqlite3 absent.")
copie = base.parent / datetime.now().strftime("iot-%Y%m%d-%H%M%S.sqlite3")
if copie.exists():
    raise SystemExit("Sauvegarde déjà présente.")
with sqlite3.connect(base / "db.sqlite3") as db, sqlite3.connect(copie) as sauvegarde:
    db.backup(sauvegarde)
    for table in ["DHT_dht11", "DHT_operateur", "DHT_incident"]:
        if db.execute("SELECT name FROM sqlite_master WHERE lower(name)=lower(?)", (table,)).fetchone():
            print(table, db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0])
copie.chmod(0o600)
print("Sauvegarde :", copie)
valeurs = dotenv_values(env)
for cle in ["DJANGO_SECRET_KEY", "SENSOR_KEY"]:
    if not valeurs.get(cle):
        set_key(str(env), cle, secrets.token_urlsafe(48))
set_key(str(env), "COLDCHAIN_HOSTED", "1")
env.chmod(0o600)
print("Mode hébergé configuré, clés privées dans .env.")
