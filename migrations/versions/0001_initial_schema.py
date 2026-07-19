# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

"""initial_schema

Revision ID: 0001
Revises: None
Create Date: 2026-07-17

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('username', sa.String(128), unique=True, nullable=False, index=True),
        sa.Column('email', sa.String(256), unique=True, nullable=False, index=True),
        sa.Column('hashed_password', sa.String(256), nullable=False),
        sa.Column('role', sa.String(32), nullable=False, server_default='user'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('is_verified', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('display_name', sa.String(256), nullable=True),
        sa.Column('api_key_hash', sa.String(256), nullable=True),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_login_ip', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'datasets',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('slug', sa.String(256), unique=True, nullable=False, index=True),
        sa.Column('description', sa.Text(), server_default=''),
        sa.Column('version', sa.String(32), nullable=False),
        sa.Column('status', sa.String(32), nullable=False, server_default='draft'),
        sa.Column('category', sa.String(64), nullable=False),
        sa.Column('license', sa.String(64), nullable=False, server_default='CC-BY-4.0'),
        sa.Column('language', sa.String(16), nullable=False, server_default='tam'),
        sa.Column('script', sa.String(32), nullable=False, server_default='Tamil'),
        sa.Column('document_types', postgresql.JSONB(), server_default='[]'),
        sa.Column('annotation_level', sa.String(32), nullable=False, server_default='line'),
        sa.Column('annotation_format', sa.String(32), nullable=False, server_default='canonical_json'),
        sa.Column('total_samples', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_images', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('statistics', postgresql.JSONB(), nullable=True),
        sa.Column('metadata', postgresql.JSONB(), server_default='{}'),
        sa.Column('tags', postgresql.JSONB(), server_default='[]'),
        sa.Column('is_public', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('owner_id', sa.String(64), nullable=True),
        sa.Column('parent_version', sa.String(32), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'dataset_versions',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('dataset_id', sa.String(64), nullable=False, index=True),
        sa.Column('version', sa.String(32), nullable=False),
        sa.Column('previous_version', sa.String(32), nullable=True),
        sa.Column('change_log', sa.Text(), server_default=''),
        sa.Column('total_samples', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('checksums', postgresql.JSONB(), server_default='{}'),
        sa.Column('manifest', postgresql.JSONB(), server_default='{}'),
        sa.Column('is_published', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'annotations',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('sample_id', sa.String(128), nullable=False, index=True),
        sa.Column('dataset_id', sa.String(64), nullable=False, index=True),
        sa.Column('dataset_version', sa.String(32), nullable=False),
        sa.Column('image_path', sa.String(512), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('language', sa.String(16), nullable=False, server_default='tam'),
        sa.Column('script', sa.String(32), nullable=False, server_default='Tamil'),
        sa.Column('level', sa.String(32), nullable=False, server_default='line'),
        sa.Column('bounding_box', postgresql.JSONB(), nullable=False),
        sa.Column('ground_truth_tier', sa.String(16), nullable=False, server_default='silver'),
        sa.Column('verified', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('metadata', postgresql.JSONB(), server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'models',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('slug', sa.String(256), unique=True, nullable=False, index=True),
        sa.Column('description', sa.Text(), server_default=''),
        sa.Column('engine', sa.String(64), nullable=False),
        sa.Column('engine_version', sa.String(32), nullable=False),
        sa.Column('status', sa.String(32), nullable=False, server_default='experimental'),
        sa.Column('current_version', sa.String(32), nullable=False),
        sa.Column('license', sa.String(64), nullable=False, server_default='Apache-2.0'),
        sa.Column('language', sa.String(16), nullable=False, server_default='tam'),
        sa.Column('metrics', postgresql.JSONB(), nullable=True),
        sa.Column('metadata', postgresql.JSONB(), server_default='{}'),
        sa.Column('tags', postgresql.JSONB(), server_default='[]'),
        sa.Column('is_public', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('owner_id', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'model_versions',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('model_id', sa.String(64), nullable=False, index=True),
        sa.Column('version', sa.String(32), nullable=False),
        sa.Column('previous_version', sa.String(32), nullable=True),
        sa.Column('change_log', sa.Text(), server_default=''),
        sa.Column('training_dataset_id', sa.String(64), nullable=True),
        sa.Column('training_dataset_version', sa.String(32), nullable=True),
        sa.Column('training_experiment_id', sa.String(64), nullable=True),
        sa.Column('training_config', postgresql.JSONB(), server_default='{}'),
        sa.Column('metrics', postgresql.JSONB(), nullable=True),
        sa.Column('file_checksums', postgresql.JSONB(), server_default='{}'),
        sa.Column('file_sizes', postgresql.JSONB(), server_default='{}'),
        sa.Column('is_published', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'benchmark_runs',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('model_id', sa.String(64), nullable=False, index=True),
        sa.Column('model_version', sa.String(32), nullable=False),
        sa.Column('dataset_id', sa.String(64), nullable=False, index=True),
        sa.Column('dataset_version', sa.String(32), nullable=False),
        sa.Column('engine', sa.String(64), nullable=False),
        sa.Column('engine_version', sa.String(32), nullable=False),
        sa.Column('configuration', postgresql.JSONB(), server_default='{}'),
        sa.Column('environment', postgresql.JSONB(), server_default='{}'),
        sa.Column('reproducibility_seed', sa.Integer(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.Column('status', sa.String(32), nullable=False, server_default='running'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'benchmark_results',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('run_id', sa.String(64), nullable=False, index=True),
        sa.Column('model_id', sa.String(64), nullable=False, index=True),
        sa.Column('model_version', sa.String(32), nullable=False),
        sa.Column('dataset_id', sa.String(64), nullable=False, index=True),
        sa.Column('dataset_version', sa.String(32), nullable=False),
        sa.Column('engine', sa.String(64), nullable=False),
        sa.Column('engine_version', sa.String(32), nullable=False),
        sa.Column('overall', postgresql.JSONB(), nullable=False),
        sa.Column('by_document_type', postgresql.JSONB(), server_default='{}'),
        sa.Column('by_quality', postgresql.JSONB(), server_default='{}'),
        sa.Column('by_font', postgresql.JSONB(), server_default='{}'),
        sa.Column('detailed_results', postgresql.JSONB(), server_default='{}'),
        sa.Column('environment', postgresql.JSONB(), server_default='{}'),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'experiments',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('description', sa.Text(), server_default=''),
        sa.Column('hypothesis', sa.Text(), server_default=''),
        sa.Column('status', sa.String(32), nullable=False, server_default='proposed'),
        sa.Column('experiment_type', sa.String(64), nullable=False),
        sa.Column('dataset_id', sa.String(64), nullable=True),
        sa.Column('dataset_version', sa.String(32), nullable=True),
        sa.Column('model_id', sa.String(64), nullable=True),
        sa.Column('configuration', postgresql.JSONB(), server_default='{}'),
        sa.Column('hyperparameters', postgresql.JSONB(), server_default='{}'),
        sa.Column('environment', postgresql.JSONB(), server_default='{}'),
        sa.Column('results', postgresql.JSONB(), server_default='{}'),
        sa.Column('metrics', postgresql.JSONB(), server_default='{}'),
        sa.Column('analysis', sa.Text(), nullable=True),
        sa.Column('conclusion', sa.Text(), nullable=True),
        sa.Column('tags', postgresql.JSONB(), server_default='[]'),
        sa.Column('owner_id', sa.String(64), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'jobs',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('job_type', sa.String(64), nullable=False, index=True),
        sa.Column('status', sa.String(32), nullable=False, index=True, server_default='pending'),
        sa.Column('payload', postgresql.JSONB(), server_default='{}'),
        sa.Column('result', postgresql.JSONB(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('progress', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('progress_message', sa.String(512), nullable=False, server_default=''),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('owner_id', sa.String(64), nullable=True),
        sa.Column('celery_task_id', sa.String(128), nullable=True),
        sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('jobs')
    op.drop_table('experiments')
    op.drop_table('benchmark_results')
    op.drop_table('benchmark_runs')
    op.drop_table('model_versions')
    op.drop_table('models')
    op.drop_table('annotations')
    op.drop_table('dataset_versions')
    op.drop_table('datasets')
    op.drop_table('users')
