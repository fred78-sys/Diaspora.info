from alembic import op
import sqlalchemy as sa

revision = "0006_source_attempt_timestamp"
down_revision = "0005_county_story_links"
branch_labels = None
depends_on = None

def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("sources")}
    if "last_attempt_at" not in columns:
        op.add_column("sources", sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True))

def downgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("sources")}
    if "last_attempt_at" in columns:
        op.drop_column("sources", "last_attempt_at")
