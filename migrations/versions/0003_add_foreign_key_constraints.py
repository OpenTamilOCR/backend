# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

"""Add foreign key constraints

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-19 00:07:00.000000+00:00
"""

from alembic import op

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Organizations
    op.create_foreign_key('fk_organizations_owner_id', 'organizations', 'users', ['owner_id'], ['id'])
    op.create_foreign_key('fk_teams_organization_id', 'teams', 'organizations', ['organization_id'], ['id'])
    op.create_foreign_key('fk_memberships_user_id', 'memberships', 'users', ['user_id'], ['id'])
    op.create_foreign_key('fk_memberships_organization_id', 'memberships', 'organizations', ['organization_id'], ['id'])
    op.create_foreign_key('fk_memberships_team_id', 'memberships', 'teams', ['team_id'], ['id'])

    # Datasets
    op.create_foreign_key('fk_datasets_owner_id', 'datasets', 'users', ['owner_id'], ['id'])
    op.create_foreign_key('fk_dataset_versions_dataset_id', 'dataset_versions', 'datasets', ['dataset_id'], ['id'])
    op.create_foreign_key('fk_annotations_dataset_id', 'annotations', 'datasets', ['dataset_id'], ['id'])

    # Models
    op.create_foreign_key('fk_models_owner_id', 'models', 'users', ['owner_id'], ['id'])
    op.create_foreign_key('fk_model_versions_model_id', 'model_versions', 'models', ['model_id'], ['id'])

    # Jobs
    op.create_foreign_key('fk_jobs_owner_id', 'jobs', 'users', ['owner_id'], ['id'])

    # Knowledge
    op.create_foreign_key('fk_knowledge_sources_owner_id', 'knowledge_sources', 'users', ['owner_id'], ['id'])
    op.create_foreign_key(
        'fk_knowledge_articles_source_id', 'knowledge_articles', 'knowledge_sources', ['source_id'], ['id']
    )
    op.create_foreign_key(
        'fk_knowledge_versions_article_id', 'knowledge_versions', 'knowledge_articles', ['article_id'], ['id']
    )

    # Content
    op.create_foreign_key('fk_content_documents_author_id', 'content_documents', 'users', ['author_id'], ['id'])
    op.create_foreign_key(
        'fk_content_versions_document_id', 'content_versions', 'content_documents', ['document_id'], ['id']
    )
    op.create_foreign_key(
        'fk_content_categories_parent_id', 'content_categories', 'content_categories', ['parent_id'], ['id']
    )

    # Benchmarks
    op.create_foreign_key('fk_benchmark_runs_model_id', 'benchmark_runs', 'models', ['model_id'], ['id'])
    op.create_foreign_key('fk_benchmark_runs_dataset_id', 'benchmark_runs', 'datasets', ['dataset_id'], ['id'])
    op.create_foreign_key('fk_benchmark_results_run_id', 'benchmark_results', 'benchmark_runs', ['run_id'], ['id'])
    op.create_foreign_key('fk_benchmark_results_model_id', 'benchmark_results', 'models', ['model_id'], ['id'])
    op.create_foreign_key('fk_benchmark_results_dataset_id', 'benchmark_results', 'datasets', ['dataset_id'], ['id'])


def downgrade() -> None:
    # Benchmarks
    op.drop_constraint('fk_benchmark_results_dataset_id', 'benchmark_results', type_='foreignkey')
    op.drop_constraint('fk_benchmark_results_model_id', 'benchmark_results', type_='foreignkey')
    op.drop_constraint('fk_benchmark_results_run_id', 'benchmark_results', type_='foreignkey')
    op.drop_constraint('fk_benchmark_runs_dataset_id', 'benchmark_runs', type_='foreignkey')
    op.drop_constraint('fk_benchmark_runs_model_id', 'benchmark_runs', type_='foreignkey')

    # Content
    op.drop_constraint('fk_content_categories_parent_id', 'content_categories', type_='foreignkey')
    op.drop_constraint('fk_content_versions_document_id', 'content_versions', type_='foreignkey')
    op.drop_constraint('fk_content_documents_author_id', 'content_documents', type_='foreignkey')

    # Knowledge
    op.drop_constraint('fk_knowledge_versions_article_id', 'knowledge_versions', type_='foreignkey')
    op.drop_constraint('fk_knowledge_articles_source_id', 'knowledge_articles', type_='foreignkey')
    op.drop_constraint('fk_knowledge_sources_owner_id', 'knowledge_sources', type_='foreignkey')

    # Jobs
    op.drop_constraint('fk_jobs_owner_id', 'jobs', type_='foreignkey')

    # Models
    op.drop_constraint('fk_model_versions_model_id', 'model_versions', type_='foreignkey')
    op.drop_constraint('fk_models_owner_id', 'models', type_='foreignkey')

    # Datasets
    op.drop_constraint('fk_annotations_dataset_id', 'annotations', type_='foreignkey')
    op.drop_constraint('fk_dataset_versions_dataset_id', 'dataset_versions', type_='foreignkey')
    op.drop_constraint('fk_datasets_owner_id', 'datasets', type_='foreignkey')

    # Organizations
    op.drop_constraint('fk_memberships_team_id', 'memberships', type_='foreignkey')
    op.drop_constraint('fk_memberships_organization_id', 'memberships', type_='foreignkey')
    op.drop_constraint('fk_memberships_user_id', 'memberships', type_='foreignkey')
    op.drop_constraint('fk_teams_organization_id', 'teams', type_='foreignkey')
    op.drop_constraint('fk_organizations_owner_id', 'organizations', type_='foreignkey')
