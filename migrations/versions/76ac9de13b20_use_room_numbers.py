"""Assign unique three-digit room numbers to existing rooms."""

import re

from alembic import op
import sqlalchemy as sa

revision = "76ac9de13b20"
down_revision = "4647417618f9"
branch_labels = None
depends_on = None


def upgrade():
    rooms = sa.table("rooms", sa.column("id", sa.Integer), sa.column("name", sa.String))
    connection = op.get_bind()
    if connection.dialect.name == "postgresql":
        connection.execute(sa.text("LOCK TABLE rooms IN ACCESS EXCLUSIVE MODE"))
    existing = connection.execute(sa.select(rooms.c.id, rooms.c.name).order_by(rooms.c.id)).all()
    used = {row.name for row in existing if re.fullmatch(r"[1-9][0-9]{2}", row.name)}
    available = [str(number) for number in range(100, 1000) if str(number) not in used]
    legacy = [row for row in existing if row.name not in used]
    if len(legacy) > len(available):
        raise RuntimeError("Three-digit room numbers support at most 900 rooms.")
    for row, number in zip(legacy, available):
        connection.execute(rooms.update().where(rooms.c.id == row.id).values(name=number))

    with op.batch_alter_table("rooms") as batch:
        batch.create_check_constraint(
            op.f("ck_rooms_number_valid"),
            "length(name) = 3 AND substr(name, 1, 1) BETWEEN '1' AND '9' "
            "AND substr(name, 2, 1) BETWEEN '0' AND '9' "
            "AND substr(name, 3, 1) BETWEEN '0' AND '9'",
        )


def downgrade():
    # Numeric names still satisfy the old schema. Keep the numbers admins assigned.
    with op.batch_alter_table("rooms") as batch:
        batch.drop_constraint(op.f("ck_rooms_number_valid"), type_="check")
