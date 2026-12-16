"""vk_links and notifications.vk_next_attempt_at

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-16
"""
from alembic import op
import sqlalchemy as sa


revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'vk_links',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('peer_id', sa.BigInteger(), nullable=True),
        sa.Column('link_code', sa.String(length=8), nullable=True),
        sa.Column('code_expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('linked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('unlinked_reason', sa.String(length=32), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id'),
        sa.UniqueConstraint('link_code', name='uq_vk_links_link_code'),
    )
    op.create_index('ix_vk_links_peer_id', 'vk_links', ['peer_id'], unique=False)

    op.add_column(
        'notifications',
        sa.Column('vk_next_attempt_at', sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('notifications', 'vk_next_attempt_at')
    op.drop_index('ix_vk_links_peer_id', table_name='vk_links')
    op.drop_table('vk_links')
