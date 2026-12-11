import os
import argparse
import getpass
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Role, User, Category, Country, County
from app.auth import create_password_hash

ROLES = ["administrator", "managing_editor", "editor", "journalist", "contributor", "read_only_reviewer"]
CATEGORIES = [
    ("Breaking News", "breaking-news"), ("Kenya News", "kenya-news"),
    ("Politics", "politics"), ("Business", "business"),
    ("Celebrity & Gossip", "celebrity-gossip"), ("Entertainment", "entertainment"),
    ("Africa", "africa"), ("World News", "world-news"),
    ("Diaspora", "diaspora"), ("Sports", "sports"),
    ("Technology", "technology"), ("County News", "county-news"),
    ("Lifestyle", "lifestyle"),
]
COUNTIES = [
    "Baringo", "Bomet", "Bungoma", "Busia", "Elgeyo-Marakwet", "Embu", "Garissa",
    "Homa Bay", "Isiolo", "Kajiado", "Kakamega", "Kericho", "Kiambu", "Kilifi",
    "Kirinyaga", "Kisii", "Kisumu", "Kitui", "Kwale", "Laikipia", "Lamu",
    "Machakos", "Makueni", "Mandera", "Marsabit", "Meru", "Migori", "Mombasa",
    "Murang’a", "Nairobi City", "Nakuru", "Nandi", "Narok", "Nyamira", "Nyandarua",
    "Nyeri", "Samburu", "Siaya", "Taita-Taveta", "Tana River", "Tharaka-Nithi",
    "Trans Nzoia", "Turkana", "Uasin Gishu", "Vihiga", "Wajir", "West Pokot",
]

def bootstrap_admin(email: str, display_name: str, password: str):
    db = SessionLocal()
    try:
        for name in ROLES:
            if not db.scalar(select(Role).where(Role.name == name)):
                db.add(Role(name=name))
        for name, slug in CATEGORIES:
            if not db.scalar(select(Category).where(Category.slug == slug)):
                db.add(Category(name=name, slug=slug))
        kenya = db.scalar(select(Country).where(Country.code == "KE"))
        if not kenya:
            kenya = Country(code="KE", name="Kenya")
            db.add(kenya); db.flush()
        import re, unicodedata
        for county_name in COUNTIES:
            county_slug = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", county_name).encode("ascii", "ignore").decode().lower()).strip("-")
            if not db.scalar(select(County).where(County.country_id == kenya.id, County.name == county_name)):
                db.add(County(country_id=kenya.id, name=county_name, slug=county_slug))
        db.commit()
        if db.scalar(select(User).where(User.email == email.lower())):
            raise SystemExit("An account with that email already exists.")
        role = db.scalar(select(Role).where(Role.name == "administrator"))
        user = User(email=email.lower(), display_name=display_name,
                    password_hash=create_password_hash(password), role_id=role.id, is_active=True)
        db.add(user)
        db.commit()
        print(f"Administrator created: {email.lower()}")
    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create the first Diaspora Talk administrator.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD")

if password:
    if len(password) < 12:
        raise SystemExit("Password must be at least 12 characters.")
else:
    password = getpass.getpass("New administrator password (12+ characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

bootstrap_admin(args.email, args.name, password)
