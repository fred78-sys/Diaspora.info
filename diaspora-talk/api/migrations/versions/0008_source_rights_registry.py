from alembic import op
import sqlalchemy as sa

revision = "0008_source_rights_registry"
down_revision = "0007_story_revisions_corrections"
branch_labels = None
depends_on = None

def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("sources")}
    if "terms_url" not in columns:
        op.add_column("sources", sa.Column("terms_url", sa.String(2048), nullable=True))
    if "permission_evidence_url" not in columns:
        op.add_column("sources", sa.Column("permission_evidence_url", sa.String(2048), nullable=True))

def downgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("sources")}
    if "permission_evidence_url" in columns:
        op.drop_column("sources", "permission_evidence_url")
    if "terms_url" in columns:
        op.drop_column("sources", "terms_url")
