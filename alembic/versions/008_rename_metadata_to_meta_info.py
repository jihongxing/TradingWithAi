"""
重命名 data_versions.metadata 为 meta_info
Rename data_versions.metadata to meta_info

SQLAlchemy ORM 中 'metadata' 是保留字，需要重命名
'metadata' is a reserved attribute in SQLAlchemy ORM, needs renaming

Revision ID: 008_rename_metadata
Revises: 007
Create Date: 2024-12-14
"""
from alembic import op

# revision identifiers
revision = '008_rename_metadata'
down_revision = '007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    升级: 重命名 metadata 列为 meta_info
    Upgrade: Rename metadata column to meta_info
    """
    op.alter_column(
        'data_versions',
        'metadata',
        new_column_name='meta_info'
    )


def downgrade() -> None:
    """
    降级: 重命名 meta_info 列为 metadata
    Downgrade: Rename meta_info column back to metadata
    """
    op.alter_column(
        'data_versions',
        'meta_info',
        new_column_name='metadata'
    )
