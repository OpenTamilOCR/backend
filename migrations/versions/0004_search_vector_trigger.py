# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

"""Add search_vector auto-populate trigger

Revision ID: 0004
Revises: 0003
Create Date: 2026-07-19 01:00:00.000000+00:00

"""

from collections.abc import Sequence

from alembic import op

revision: str = '0004'
down_revision: str | None = '0003'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


TSVECTOR_FUNCTION = 'search_vector_trigger'
TSVECTOR_TRIGGER = 'search_vector_update'
TABLE = 'search_entries'
COLUMNS = ('title', 'content')


def upgrade() -> None:
    op.execute(
        f"""
        CREATE OR REPLACE FUNCTION {TSVECTOR_FUNCTION}()
        RETURNS trigger AS $$
        BEGIN
            NEW.search_vector := to_tsvector(
                coalesce(NEW.title, '') || ' ' || coalesce(NEW.content, '')
            );
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    op.execute(
        f"""
        CREATE TRIGGER {TSVECTOR_TRIGGER}
        BEFORE INSERT OR UPDATE OF {','.join(COLUMNS)}
        ON {TABLE}
        FOR EACH ROW
        EXECUTE FUNCTION {TSVECTOR_FUNCTION}();
        """
    )

    op.execute(
        f"""
        UPDATE {TABLE}
        SET search_vector = to_tsvector(
            coalesce(title, '') || ' ' || coalesce(content, '')
        )
        WHERE search_vector IS NULL;
        """
    )


def downgrade() -> None:
    op.execute(f'DROP TRIGGER IF EXISTS {TSVECTOR_TRIGGER} ON {TABLE}')
    op.execute(f'DROP FUNCTION IF EXISTS {TSVECTOR_FUNCTION}()')
