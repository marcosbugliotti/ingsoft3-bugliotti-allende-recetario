"""Carga datos de prueba en la base local para poder probar la app a mano.

Uso: docker compose exec backend python -m app.seed

Idempotente: correrlo varias veces no duplica nada, solo rellena lo que falte.
"""

from app.database import SessionLocal
from app.models import Ingredient, Recipe, RecipeIngredient, User
from app.security import hash_password

DEMO_EMAIL = "demo@sazia.local"
DEMO_PASSWORD = "demo1234"

INGREDIENTES = [
    ("Harina", "g"),
    ("Huevo", "u"),
    ("Azúcar", "g"),
    ("Leche", "ml"),
    ("Sal", "g"),
    ("Aceite", "ml"),
    ("Tomate", "u"),
    ("Cebolla", "u"),
    ("Arroz", "g"),
    ("Pollo", "g"),
    ("Manteca", "g"),
    ("Papa", "u"),
]

RECETAS = [
    {
        "title": "Tortilla de papas",
        "description": "La de siempre, con cebolla.",
        "servings_base": 4,
        "prep_time_minutes": 35,
        "is_public": True,
        "ingredientes": [("Papa", 4), ("Huevo", 6), ("Cebolla", 1), ("Aceite", 50), ("Sal", 5)],
    },
    {
        "title": "Arroz con pollo",
        "description": "Rinde para toda la semana.",
        "servings_base": 6,
        "prep_time_minutes": 45,
        "is_public": True,
        "ingredientes": [("Arroz", 400), ("Pollo", 500), ("Cebolla", 1), ("Tomate", 2), ("Aceite", 30)],
    },
    {
        "title": "Bizcochuelo",
        "description": "Básico, para arrancar a hornear.",
        "servings_base": 8,
        "prep_time_minutes": 50,
        "is_public": False,
        "ingredientes": [("Harina", 300), ("Huevo", 4), ("Azúcar", 250), ("Manteca", 100), ("Leche", 100)],
    },
]


def run() -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == DEMO_EMAIL).first()
        if user is None:
            user = User(
                email=DEMO_EMAIL,
                password_hash=hash_password(DEMO_PASSWORD),
                name="Demo",
                email_verified=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"usuario demo creado: {DEMO_EMAIL} (contraseña: ver DEMO_PASSWORD en este archivo)")
        else:
            print(f"usuario demo ya existía: {DEMO_EMAIL} (contraseña: ver DEMO_PASSWORD en este archivo)")

        ingredientes_por_nombre = {}
        for nombre, unidad in INGREDIENTES:
            ing = db.query(Ingredient).filter(Ingredient.name == nombre).first()
            if ing is None:
                ing = Ingredient(name=nombre, unit=unidad)
                db.add(ing)
                db.commit()
                db.refresh(ing)
            ingredientes_por_nombre[nombre] = ing

        creadas = 0
        for receta in RECETAS:
            existente = (
                db.query(Recipe)
                .filter(Recipe.owner_id == user.id, Recipe.title == receta["title"])
                .first()
            )
            if existente is not None:
                continue
            nueva = Recipe(
                title=receta["title"],
                description=receta["description"],
                servings_base=receta["servings_base"],
                prep_time_minutes=receta["prep_time_minutes"],
                is_public=receta["is_public"],
                owner_id=user.id,
            )
            db.add(nueva)
            db.commit()
            db.refresh(nueva)
            for nombre_ing, cantidad in receta["ingredientes"]:
                db.add(
                    RecipeIngredient(
                        recipe_id=nueva.id,
                        ingredient_id=ingredientes_por_nombre[nombre_ing].id,
                        quantity_base=cantidad,
                    )
                )
            db.commit()
            creadas += 1

        print(f"recetas nuevas creadas: {creadas} (de {len(RECETAS)} definidas)")
    finally:
        db.close()


if __name__ == "__main__":
    run()
