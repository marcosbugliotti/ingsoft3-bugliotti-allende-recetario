from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    # Nullable: una cuenta creada por "Continuar con Google" no tiene contraseña propia.
    password_hash = Column(String, nullable=True)
    name = Column(String, nullable=False)
    # sub de Google (id estable de la cuenta) — nunca el email, para no confiar en
    # que el email no cambie ni en que dos proveedores lo normalicen igual.
    google_sub = Column(String, unique=True, nullable=True, index=True)
    # Google ya verifica el email antes de darnos el id_token, así que esas
    # cuentas nacen verificadas; las de email+contraseña, no.
    email_verified = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=_utcnow)

    recipes = relationship("Recipe", back_populates="owner")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    # Se guarda el hash (sha256), nunca el valor crudo: si se filtra la base, el
    # token en sí no sirve para nada.
    token_hash = Column(String, unique=True, nullable=False, index=True)
    # timezone=True: Postgres guarda TIMESTAMPTZ y devuelve datetimes "aware".
    # Sin esto, al comparar con datetime.now(timezone.utc) en el router tira
    # "can't compare offset-naive and offset-aware datetimes".
    created_at = Column(DateTime(timezone=True), default=_utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token_hash = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User")


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token_hash = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User")


class Ingredient(Base):
    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False, index=True)
    unit = Column(String, nullable=False)

    recipe_links = relationship("RecipeIngredient", back_populates="ingredient")


class Recipe(Base):
    __tablename__ = "recipes"
    __table_args__ = (UniqueConstraint("owner_id", "title", name="uq_recipe_owner_title"),)

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(String, default="")
    servings_base = Column(Integer, nullable=False, default=1)
    prep_time_minutes = Column(Integer, nullable=False, default=0)
    is_public = Column(Boolean, nullable=False, default=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=_utcnow)

    owner = relationship("User", back_populates="recipes")
    ingredient_links = relationship(
        "RecipeIngredient", back_populates="recipe", cascade="all, delete-orphan"
    )


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    recipe_id = Column(Integer, ForeignKey("recipes.id"), primary_key=True)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id"), primary_key=True)
    quantity_base = Column(Float, nullable=False)

    recipe = relationship("Recipe", back_populates="ingredient_links")
    ingredient = relationship("Ingredient", back_populates="recipe_links")
