from alembic import op
import sqlalchemy as sa

revision = "0004_newsletter_optin"
down_revision = "0003_collection_pipeline"
branch_labels = None
depends_on = None

def upgrade():
    inspector = sa.inspect(op.get_bind())
    if "newsletter_subscribers" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("newsletter_subscribers")}
    additions = [
        ("confirmation_token_hash", sa.String(64)),
        ("confirmation_expires_at", sa.DateTime(timezone=True)),
        ("unsubscribe_token_hash", sa.String(64)),
        ("verified_at", sa.DateTime(timezone=True)),
        ("consented_at", sa.DateTime(timezone=True)),
        ("unsubscribed_at", sa.DateTime(timezone=True)),
        ("created_at", sa.DateTime(timezone=True)),
    ]
    for name, type_ in additions:
        if name not in existing:
            op.add_column("newsletter_subscribers", sa.Column(name, type_, nullable=True))
    inspector = sa.inspect(op.get_bind())
    indexes = {index["name"] for index in inspector.get_indexes("newsletter_subscribers")}
    if "ix_newsletter_subscribers_confirmation_token_hash" not in indexes:
        op.create_index("ix_newsletter_subscribers_confirmation_token_hash", "newsletter_subscribers", ["confirmation_token_hash"], unique=False)
    if "ix_newsletter_subscribers_unsubscribe_token_hash" not in indexes:
        op.create_index("ix_newsletter_subscribers_unsubscribe_token_hash", "newsletter_subscribers", ["unsubscribe_token_hash"], unique=False)

def downgrade():
    # Preserve opt-in evidence and tokens during downgrade; remove manually only after review.
    pass
