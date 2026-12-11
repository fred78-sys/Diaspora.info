from alembic import op
import sqlalchemy as sa

revision = "0007_story_revisions_corrections"
down_revision = "0006_source_attempt_timestamp"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("stories")}
    additions = [
        ("correction_note", sa.Text()),
        ("corrected_at", sa.DateTime(timezone=True)),
        ("retraction_note", sa.Text()),
        ("retracted_at", sa.DateTime(timezone=True)),
    ]
    for name, type_ in additions:
        if name not in columns:
            op.add_column("stories", sa.Column(name, type_, nullable=True))
    if "story_revisions" not in sa.inspect(bind).get_table_names():
        op.create_table(
            "story_revisions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("story_id", sa.Integer(), sa.ForeignKey("stories.id", ondelete="CASCADE"), nullable=False),
            sa.Column("editor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("headline", sa.String(300), nullable=False),
            sa.Column("summary", sa.Text(), nullable=False),
            sa.Column("body", sa.Text(), nullable=True),
            sa.Column("status", sa.String(30), nullable=False),
            sa.Column("content_type", sa.String(40), nullable=False),
            sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id"), nullable=True),
            sa.Column("county_id", sa.Integer(), sa.ForeignKey("counties.id"), nullable=True),
            sa.Column("is_high_impact", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("correction_note", sa.Text(), nullable=True),
            sa.Column("change_reason", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("story_revisions")}
    if "ix_story_revisions_story_id" not in indexes:
        op.create_index("ix_story_revisions_story_id", "story_revisions", ["story_id"], unique=False)
    if "ix_story_revisions_editor_id" not in indexes:
        op.create_index("ix_story_revisions_editor_id", "story_revisions", ["editor_id"], unique=False)

def downgrade():
    # Preserve editorial revision history during downgrade for audit safety.
    pass
