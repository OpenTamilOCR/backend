# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from tamilocr_backend.config.constants import ProjectStatus, TaskPriority, TaskStatus
from tamilocr_backend.domain.value_objects.base import BaseEntity


class ProjectEntity(BaseEntity):
    name: str
    slug: str
    description: str = ''
    organization_id: str
    owner_id: str
    status: ProjectStatus = ProjectStatus.ACTIVE
    is_public: bool = False
    start_date: datetime | None = None
    end_date: datetime | None = None
    tags: list[str] = []
    created_at: datetime
    updated_at: datetime


class MilestoneEntity(BaseEntity):
    project_id: str
    title: str
    description: str = ''
    due_date: datetime | None = None
    status: str = 'open'
    created_at: datetime
    updated_at: datetime


class TaskEntity(BaseEntity):
    title: str
    description: str = ''
    project_id: str
    milestone_id: str | None = None
    assignee_id: str | None = None
    reporter_id: str | None = None
    status: TaskStatus = TaskStatus.BACKLOG
    priority: TaskPriority = TaskPriority.MEDIUM
    task_type: str = 'task'
    board_column_id: str | None = None
    sort_order: float = 0.0
    estimate_hours: float | None = None
    tags: list[str] = []
    due_date: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class TaskCommentEntity(BaseEntity):
    task_id: str
    author_id: str
    body: str
    created_at: datetime
    updated_at: datetime


class BoardEntity(BaseEntity):
    project_id: str
    name: str
    created_at: datetime
    updated_at: datetime


class BoardColumnEntity(BaseEntity):
    board_id: str
    name: str
    status: str
    sort_order: int = 0
    wip_limit: int = 0
    created_at: datetime
    updated_at: datetime
