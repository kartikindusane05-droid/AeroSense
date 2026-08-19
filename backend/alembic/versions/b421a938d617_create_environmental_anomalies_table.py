"""create_environmental_anomalies_table

Revision ID: b421a938d617
Revises: 50f4ca136ea6
Create Date: 2026-08-15 19:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b421a938d617'
down_revision: Union[str, Sequence[str], None] = '50f4ca136ea6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema to include environmental_anomalies table."""
    op.create_table(
        'environmental_anomalies',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('location_name', sa.String(length=100), nullable=False),
        sa.Column('country', sa.String(length=100), nullable=False),
        sa.Column('metric', sa.String(length=50), nullable=False),
        sa.Column('unit', sa.String(length=20), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('observed_value', sa.Float(), nullable=False),
        sa.Column('baseline', sa.Float(), nullable=False),
        sa.Column('deviation', sa.Float(), nullable=False),
        sa.Column('z_score', sa.Float(), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'location_name',
            'timestamp',
            'metric',
            name='uq_environmental_anomalies_location_timestamp_metric',
        ),
    )
    op.create_index(
        'ix_environmental_anomalies_location_timestamp',
        'environmental_anomalies',
        ['location_name', 'timestamp'],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema to remove environmental_anomalies table."""
    op.drop_index(
        'ix_environmental_anomalies_location_timestamp',
        table_name='environmental_anomalies',
    )
    op.drop_table('environmental_anomalies')
