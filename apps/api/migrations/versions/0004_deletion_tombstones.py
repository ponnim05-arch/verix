"""deletion tombstones

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'deletion_tombstones',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.String(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=False),
        sa.Column('fields', sa.Integer(), nullable=False),
        sa.Column('candidates', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('deletion_tombstones', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_deletion_tombstones_document_id'), ['document_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('deletion_tombstones', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_deletion_tombstones_document_id'))
    op.drop_table('deletion_tombstones')
