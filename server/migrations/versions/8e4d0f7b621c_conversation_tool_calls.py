"""Persist only the safe metadata of observed conversation tool calls."""
from alembic import op
import sqlalchemy as sa

revision = "8e4d0f7b621c"
down_revision = "572ad201c684"


def upgrade():
    inspector = None if op.get_context().as_sql else sa.inspect(op.get_bind())
    if inspector is None or "tool_calls" not in {column["name"] for column in inspector.get_columns("model_request_usage")}:
        op.add_column("model_request_usage", sa.Column("tool_calls", sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table("model_request_usage") as batch:
        batch.drop_column("tool_calls")
