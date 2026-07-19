# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

"""
Analytics module - reports, dashboards, and business intelligence.

This package will contain:
- Data aggregation and reporting pipelines
- Dashboard API endpoints
- Scheduled analytics report generation
- Exports (CSV, PDF, etc.)

Currently served by:
  - src/tamilocr_backend/workers/tasks/analytics_aggregation.py
  - src/tamilocr_backend/api/analytics_buffer.py
  - src/tamilocr_backend/infrastructure/database/models/analytics.py
"""
