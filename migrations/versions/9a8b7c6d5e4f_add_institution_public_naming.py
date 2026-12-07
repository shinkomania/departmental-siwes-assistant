"""Add institution public naming and display representation

Revision ID: 9a8b7c6d5e4f
Revises: 8ff375472875
Create Date: 2026-10-08 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9a8b7c6d5e4f'
down_revision = '8ff375472875'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('institutions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('public_name', sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column('public_naming_style', sa.String(length=20), nullable=True))


def downgrade():
    with op.batch_alter_table('institutions', schema=None) as batch_op:
        batch_op.drop_column('public_naming_style')
        batch_op.drop_column('public_name')
