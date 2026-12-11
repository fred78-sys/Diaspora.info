from alembic import op
import sqlalchemy as sa

revision = "0002_sessions_roles"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    # 0001 in early repository snapshots used current metadata, so guard against
    # an already-created table while still supporting databases created earlier.
    inspector = sa.inspect(op.get_bind())
    if "user_sessions" not in inspector.get_table_names():
        op.create_table(
            "user_sessions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("csrf_token", sa.String(64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
        op.create_index("ix_user_sessions_token_hash", "user_sessions", ["token_hash"], unique=True)
        op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])

def downgrade():
    inspector = sa.inspect(op.get_bind())
    if "user_sessions" in inspector.get_table_names():
        op.drop_table("user_sessions")
