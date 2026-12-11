from alembic import op
revision = "0003_collection_pipeline"
down_revision = "0002_sessions_roles"
branch_labels = None
depends_on = None

def upgrade():
    # create_all only creates missing tables; it does not alter existing tables.
    from app.database import Base
    from app import models
    Base.metadata.create_all(bind=op.get_bind())

def downgrade():
    # Deliberately retain collected editorial data during downgrade. Drop these
    # tables manually only after exporting records and reviewing dependencies.
    pass
