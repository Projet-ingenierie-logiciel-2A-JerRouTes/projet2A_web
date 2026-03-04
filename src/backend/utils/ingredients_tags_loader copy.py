"""
Loader des ingrédients + tags depuis un fichier ODS.

Chaque feuille du fichier ODS représente un tag.
Chaque ligne d'une feuille représente un ingrédient.

Fonction :
- Idempotente (ON CONFLICT)
- Compatible Docker
- Chemin fourni via variable d'environnement :
    INGREDIENTS_ODS_PATH
- Commit géré par le code appelant (reset_database)
"""

from pathlib import Path
import os
import pandas as pd


def find_ingredients_ods_path() -> Path:
    """
    Récupère et valide le chemin du fichier ODS
    depuis la variable d'environnement.
    """

    ods_env_path = os.environ.get("INGREDIENTS_ODS_PATH")

    if not ods_env_path:
        raise RuntimeError(
            "La variable d'environnement INGREDIENTS_ODS_PATH n'est pas définie."
        )

    ods_path = Path(ods_env_path)

    if not ods_path.exists():
        raise FileNotFoundError(
            f"Fichier ODS introuvable : {ods_path}"
        )

    return ods_path


def load_ingredients_tags(cursor):
    """
    Charge les ingrédients et leurs tags depuis le fichier ODS.

    - Chaque feuille = 1 tag
    - Chaque ligne = 1 ingrédient
    - Idempotent
    - Commit géré par reset_database.py
    """

    file_path = find_ingredients_ods_path()

    print(f"📂 Import ODS depuis : {file_path}")

    try:
        excel = pd.ExcelFile(file_path, engine="odf")
    except Exception as e:
        raise RuntimeError(
            f"Erreur lors de l'ouverture du fichier ODS : {e}"
        )

    for sheet_name in excel.sheet_names:

        tag_name = sheet_name.strip()

        if not tag_name:
            continue

        # -----------------------------
        # Insertion du tag
        # -----------------------------
        cursor.execute(
            """
            INSERT INTO tag(name)
            VALUES (%s)
            ON CONFLICT (name) DO NOTHING;
            """,
            (tag_name,),
        )

        # Lecture de la feuille (sans header)
        df = excel.parse(sheet_name, header=None)

        if df.empty:
            continue

        # -----------------------------
        # Parcours des ingrédients
        # -----------------------------
        for ingredient_name in df.iloc[:, 0].dropna():

            ingredient_name = str(ingredient_name).strip()

            if not ingredient_name:
                continue

            # Insertion ingrédient
            cursor.execute(
                """
                INSERT INTO ingredient(name)
                VALUES (%s)
                ON CONFLICT (name) DO NOTHING;
                """,
                (ingredient_name,),
            )

            # Relation ingredient ↔ tag
            cursor.execute(
                """
                INSERT INTO ingredient_tag(fk_ingredient_id, fk_tag_id)
                SELECT i.ingredient_id, t.tag_id
                FROM ingredient i
                JOIN tag t ON t.name = %s
                WHERE LOWER(i.name) = LOWER(%s)
                ON CONFLICT DO NOTHING;
                """,
                (tag_name, ingredient_name),
            )

    print("✅ Import ingrédients + tags terminé avec succès.")
    