from pathlib import Path
import os
import pandas as pd


def load_ingredients_tags(cursor):
    """
    Charge les ingrédients + unité + tags depuis le fichier ODS.

    Format attendu :
    Colonne 0 = nom ingrédient
    Colonne 1 = unité (g, ml, pcs, etc.)

    - Idempotent
    - Commit géré par reset_database.py
    """

    file_path = os.environ.get("INGREDIENTS_ODS_PATH")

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

        df = excel.parse(sheet_name, header=None)

        if df.empty:
            continue

        for _, row in df.iterrows():

            ingredient_name = str(row[0]).strip() if pd.notna(row[0]) else None
            unit = str(row[1]).strip() if len(row) > 1 and pd.notna(row[1]) else None

            if not ingredient_name:
                continue

            # -----------------------------
            # Insertion ingrédient + unité
            # -----------------------------
            cursor.execute(
                """
                INSERT INTO ingredient(name, unit)
                VALUES (%s, %s)
                ON CONFLICT (name)
                DO UPDATE SET unit = EXCLUDED.unit;
                """,
                (ingredient_name, unit),
            )

            # -----------------------------
            # Relation ingredient ↔ tag
            # -----------------------------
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

    print("✅ Import ingrédients + unités + tags terminé avec succès.")
    