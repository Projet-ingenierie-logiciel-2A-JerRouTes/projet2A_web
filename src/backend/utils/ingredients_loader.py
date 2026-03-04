"""
Loader des ingrédients depuis un fichier CSV SANS header.

Chaque ligne du CSV contient :
Tomate
Oignon
Carotte
...

Compatible Docker.
Le chemin du fichier est fourni via la variable d'environnement :
INGREDIENTS_CSV_PATH
"""

from pathlib import Path
import os
import csv


def find_ingredients_csv_path() -> Path:
    """
    Récupère le chemin du CSV via la variable d'environnement.
    Vérifie que le fichier existe.
    """

    csv_env_path = os.environ.get("INGREDIENTS_CSV_PATH")

    if not csv_env_path:
        raise RuntimeError(
            "La variable d'environnement INGREDIENTS_CSV_PATH n'est pas définie."
        )

    csv_path = Path(csv_env_path)

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Fichier CSV introuvable : {csv_path}"
        )

    return csv_path


def load_ingredients_from_csv(cursor):
    """
    Insère les ingrédients en base.
    - CSV sans header
    - Idempotent (grâce à ON CONFLICT)
    - Commit géré par reset_database.py
    """

    csv_path = find_ingredients_csv_path()

    print(f"📂 Import CSV depuis : {csv_path}")

    with csv_path.open(mode="r", encoding="utf-8") as file:
        reader = csv.reader(file)

        for row in reader:

            # Ignore les lignes vides
            if not row:
                continue

            ingredient_name = row[0].strip()

            # Ignore valeurs vides
            if not ingredient_name:
                continue

            cursor.execute(
                """
                INSERT INTO ingredient(name)
                VALUES (%s)
                ON CONFLICT (name) DO NOTHING;
                """,
                (ingredient_name,),
            )

    print("✅ Import CSV terminé avec succès.")


def load_ingredients(cursor):
    """
    Point d'entrée utilisé par reset_database.py
    """
    return load_ingredients_from_csv(cursor)
