# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

"""platform_tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-18

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0002'
down_revision: str | None = '0001'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'organizations',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('slug', sa.String(256), unique=True, nullable=False, index=True),
        sa.Column('description', sa.String(512), server_default=''),
        sa.Column('avatar_url', sa.String(512), server_default=''),
        sa.Column('is_verified', sa.Boolean(), server_default=sa.text('false')),
        sa.Column('owner_id', sa.String(64), nullable=False),
        sa.Column('settings', postgresql.JSONB(), server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'teams',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('description', sa.String(512), server_default=''),
        sa.Column('organization_id', sa.String(64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'memberships',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('user_id', sa.String(64), nullable=False),
        sa.Column('organization_id', sa.String(64), nullable=False),
        sa.Column('team_id', sa.String(64), nullable=True),
        sa.Column('role', sa.String(32), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'knowledge_sources',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('source_type', sa.String(64), nullable=False),
        sa.Column('url', sa.String(512), server_default=''),
        sa.Column('provider', sa.String(128), server_default=''),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('sync_interval', sa.String(32), server_default=''),
        sa.Column('last_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_sync_status', sa.String(32), server_default=''),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('owner_id', sa.String(64), nullable=True),
        sa.Column('config', postgresql.JSONB(), server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'knowledge_articles',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('source_id', sa.String(64), nullable=False),
        sa.Column('external_id', sa.String(256), nullable=False),
        sa.Column('title', sa.String(512), nullable=False),
        sa.Column('content', sa.Text(), server_default=''),
        sa.Column('content_type', sa.String(64), server_default=''),
        sa.Column('url', sa.String(512), server_default=''),
        sa.Column('author', sa.String(256), nullable=True),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('language', sa.String(16), server_default=''),
        sa.Column('tags', postgresql.JSONB(), server_default='[]'),
        sa.Column('extra_metadata', postgresql.JSONB(), server_default='{}'),
        sa.Column('checksum', sa.String(128), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_knowledge_articles_source_external', 'knowledge_articles', 'source_id', 'external_id')

    op.create_table(
        'knowledge_versions',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('article_id', sa.String(64), nullable=False, index=True),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), server_default=''),
        sa.Column('checksum', sa.String(128), server_default=''),
        sa.Column('change_summary', sa.String(512), server_default=''),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'content_documents',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('title', sa.String(512), nullable=False),
        sa.Column('slug', sa.String(512), unique=True, nullable=False, index=True),
        sa.Column('content_type', sa.String(64), nullable=False),
        sa.Column('status', sa.String(32), server_default='draft'),
        sa.Column('body', sa.Text(), server_default=''),
        sa.Column('body_format', sa.String(32), server_default=''),
        sa.Column('excerpt', sa.Text(), nullable=True),
        sa.Column('author_id', sa.String(64), nullable=True),
        sa.Column('category', sa.String(128), nullable=True),
        sa.Column('tags', postgresql.JSONB(), server_default='[]'),
        sa.Column('is_featured', sa.Boolean(), server_default=sa.text('false')),
        sa.Column('allow_comments', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('meta_title', sa.String(256), nullable=True),
        sa.Column('meta_description', sa.String(512), nullable=True),
        sa.Column('cover_image_url', sa.String(512), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'content_versions',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('document_id', sa.String(64), nullable=False, index=True),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(512), nullable=False),
        sa.Column('body', sa.Text(), server_default=''),
        sa.Column('change_summary', sa.String(512), server_default=''),
        sa.Column('author_id', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'content_categories',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('slug', sa.String(256), unique=True, nullable=False, index=True),
        sa.Column('description', sa.String(512), server_default=''),
        sa.Column('parent_id', sa.String(64), nullable=True),
        sa.Column('sort_order', sa.Integer(), server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'analytics_events',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('event_type', sa.String(128), nullable=False, index=True),
        sa.Column('user_id', sa.String(64), nullable=True),
        sa.Column('session_id', sa.String(128), nullable=True),
        sa.Column('ip_address', sa.String(64), nullable=True),
        sa.Column('user_agent', sa.String(512), nullable=True),
        sa.Column('path', sa.String(512), nullable=True),
        sa.Column('method', sa.String(16), nullable=True),
        sa.Column('status_code', sa.Integer(), nullable=True),
        sa.Column('duration_ms', sa.Float(), nullable=True),
        sa.Column('properties', postgresql.JSONB(), server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'search_entries',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('content_type', sa.String(64), nullable=False, index=True),
        sa.Column('title', sa.String(512), nullable=False),
        sa.Column('content', sa.Text(), server_default=''),
        sa.Column('url', sa.String(512), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('tags', postgresql.JSONB(), nullable=True),
        sa.Column('author', sa.String(256), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('score', sa.Float(), server_default='0'),
        sa.Column('extra_metadata', postgresql.JSONB(), nullable=True),
        sa.Column('search_vector', postgresql.TSVECTOR(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_search_entries_vector', 'search_entries', 'search_vector', postgresql_using='gin')

    op.create_table(
        'audit_entries',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('event_type', sa.String(128), nullable=False, index=True),
        sa.Column('aggregate_type', sa.String(64), nullable=False, index=True),
        sa.Column('aggregate_id', sa.String(64), nullable=False, index=True),
        sa.Column('actor_id', sa.String(64), nullable=True, index=True),
        sa.Column('action', sa.String(64), nullable=False),
        sa.Column('changes', postgresql.JSONB(), server_default='{}'),
        sa.Column('ip_address', sa.String(64), nullable=True),
        sa.Column('user_agent', sa.String(512), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('audit_entries')
    op.drop_table('search_entries')
    op.drop_table('analytics_events')
    op.drop_table('content_categories')
    op.drop_table('content_versions')
    op.drop_table('content_documents')
    op.drop_table('knowledge_versions')
    op.drop_table('knowledge_articles')
    op.drop_table('knowledge_sources')
    op.drop_table('memberships')
    op.drop_table('teams')
    op.drop_table('organizations')
