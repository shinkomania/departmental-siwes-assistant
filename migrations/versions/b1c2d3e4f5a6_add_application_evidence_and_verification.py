"""Add application evidence and verification tracking

Revision ID: b1c2d3e4f5a6
Revises: 9a8b7c6d5e4f
Create Date: 2026-12-07 07:53:30.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b1c2d3e4f5a6'
down_revision = '9a8b7c6d5e4f'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'application_evidence',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('document_type', sa.String(length=50), nullable=False),
        sa.Column('original_filename', sa.String(length=255), nullable=False),
        sa.Column('stored_filename', sa.String(length=255), nullable=False),
        sa.Column('mime_type', sa.String(length=100), nullable=False),
        sa.Column('file_size_bytes', sa.Integer(), nullable=False),
        sa.Column('sha256_checksum', sa.String(length=64), nullable=False),
        sa.Column('uploaded_by_user_id', sa.Integer(), nullable=False),
        sa.Column('uploaded_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['application_id'],
            ['placement_applications.id'],
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(['uploaded_by_user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('stored_filename'),
    )
    with op.batch_alter_table('application_evidence', schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f('ix_application_evidence_application_id'),
            ['application_id'],
            unique=False,
        )

    op.create_table(
        'application_verification_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('evidence_id', sa.Integer(), nullable=True),
        sa.Column('actor_user_id', sa.Integer(), nullable=False),
        sa.Column('action', sa.String(length=50), nullable=False),
        sa.Column('from_status', sa.String(length=50), nullable=True),
        sa.Column('to_status', sa.String(length=50), nullable=False),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['application_id'],
            ['placement_applications.id'],
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(['evidence_id'], ['application_evidence.id']),
        sa.ForeignKeyConstraint(['actor_user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('application_verification_events', schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f('ix_application_verification_events_application_id'),
            ['application_id'],
            unique=False,
        )

    with op.batch_alter_table('placement_applications', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('declared_outcome', sa.String(length=50), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                'verification_status',
                sa.String(length=50),
                nullable=False,
                server_default='Not Required',
            )
        )
        batch_op.add_column(
            sa.Column('verified_by_user_id', sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column('verified_at', sa.DateTime(), nullable=True)
        )
        batch_op.add_column(
            sa.Column('current_evidence_id', sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            'fk_placement_applications_verified_by_user',
            'users',
            ['verified_by_user_id'],
            ['id'],
        )
        batch_op.create_foreign_key(
            'fk_placement_applications_current_evidence',
            'application_evidence',
            ['current_evidence_id'],
            ['id'],
            ondelete='SET NULL',
        )


def downgrade():
    # WARNING: Executing this downgrade after evidence or verification data
    # exists will permanently destroy all application_evidence and
    # application_verification_events records.
    with op.batch_alter_table('placement_applications', schema=None) as batch_op:
        batch_op.drop_constraint(
            'fk_placement_applications_current_evidence',
            type_='foreignkey',
        )
        batch_op.drop_constraint(
            'fk_placement_applications_verified_by_user',
            type_='foreignkey',
        )
        batch_op.drop_column('current_evidence_id')
        batch_op.drop_column('verified_at')
        batch_op.drop_column('verified_by_user_id')
        batch_op.drop_column('verification_status')
        batch_op.drop_column('declared_outcome')

    with op.batch_alter_table('application_verification_events', schema=None) as batch_op:
        batch_op.drop_index(
            batch_op.f('ix_application_verification_events_application_id')
        )
    op.drop_table('application_verification_events')

    with op.batch_alter_table('application_evidence', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_application_evidence_application_id'))
    op.drop_table('application_evidence')
