from alembic import op
import re
import unicodedata
import sqlalchemy as sa

revision = "0005_county_story_links"
down_revision = "0004_newsletter_optin"
branch_labels = None
depends_on = None

def _slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")

def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    if "counties" in tables:
        columns = {column["name"] for column in inspector.get_columns("counties")}
        if "slug" not in columns:
            op.add_column("counties", sa.Column("slug", sa.String(120), nullable=True))
            rows = bind.execute(sa.text("SELECT id, name FROM counties")).all()
            for row in rows:
                bind.execute(sa.text("UPDATE counties SET slug = :slug WHERE id = :id"),
                             {"id": row.id, "slug": _slug(row.name)})
            if bind.dialect.name == "sqlite":
                with op.batch_alter_table("counties") as batch_op:
                    batch_op.alter_column("slug", existing_type=sa.String(120), nullable=False)
            else:
                op.alter_column("counties", "slug", existing_type=sa.String(120), nullable=False)
        inspector = sa.inspect(bind)
        indexes = {index["name"] for index in inspector.get_indexes("counties")}
        if "ix_counties_slug" not in indexes:
            op.create_index("ix_counties_slug", "counties", ["slug"], unique=False)
        if "uq_counties_country_slug" not in indexes:
            op.create_index("uq_counties_country_slug", "counties", ["country_id", "slug"], unique=True)
    inspector = sa.inspect(bind)
    if "stories" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("stories")}
        if "county_id" not in columns:
            if bind.dialect.name == "sqlite":
                with op.batch_alter_table("stories") as batch_op:
                    batch_op.add_column(sa.Column("county_id", sa.Integer(), nullable=True))
                    batch_op.create_foreign_key("fk_stories_county_id_counties", "counties", ["county_id"], ["id"])
            else:
                op.add_column("stories", sa.Column("county_id", sa.Integer(), nullable=True))
                op.create_foreign_key("fk_stories_county_id_counties", "stories", "counties", ["county_id"], ["id"])
        indexes = {index["name"] for index in sa.inspect(bind).get_indexes("stories")}
        if "ix_stories_county_id" not in indexes:
            op.create_index("ix_stories_county_id", "stories", ["county_id"], unique=False)

def downgrade():
    # County tags are content metadata; preserve them during downgrade for safety.
    pass
