# Resource Planning Engine: Web Application Architecture Plan

## 1. Executive Summary

This document outlines the architectural decisions, data models, and operational workflows for migrating a complex Google Sheets-based Resource Planning Engine to a structured, secure web application. The application enables time & materials consulting resource planning, scenario branching, temporal rate modeling, and strict role-based access control (RBAC).

## 2. Technology Stack

To balance rapid development, maintainability, and operational simplicity for a ~20-person firm, the following stack has been selected:

- **Backend Framework:** Django (Python). Provides robust ORM, security middleware, and administrative scaffolding.
- **Database:** SQLite. Highly cost-effective and perfectly suited for the concurrent read-heavy, low-contention write profile of a small user base. Upgradable to PostgreSQL via Django ORM if scaling necessitates.
- **Data Processing Engine:** Pandas. Handles complex matrix math, temporal rate overrides, and unified ledger concatenation previously handled by spreadsheet array formulas.

- **Frontend HTML/Reactivity:** HTMX & Alpine.js (The HOWL Stack). Delivers SPA-like reactivity (dynamic DOM updates without page reloads) without the heavy engineering overhead of React/Vue.
- **Frontend Data Grids:** Tabulator (Vanilla JS). A free, open-source engine required for wide-matrix scenario planning grids and dynamic row-grouping introspection ledgers.
- **Frontend Visualization:** ApexCharts (Vanilla JS). Handles multi-series tracking, revenue burndowns, and utilization charting.
- **Authentication:** `django-google-sso`. Restricts application access entirely to the firm's Google Workspace domain.

## 3. Database Schema & Data Models

### 3.1 Foundational Dimensions (Master Data)

Models mirror the spreadsheet's dimension directories but enforce strict database foreign keys.

- **`Dim_People`:** Stores team attributes. Includes API-synced fields (Name, Email) and protected local metadata (`Max_Weekly_Hours`, `Target_Weekly_Hours`, `Type`, `Role`).

- **`Dim_Projects`:** Central index of client engagements. Includes API-synced fields (Client, Project Name) and protected local metadata (`Monthly_Ceiling`).

- **`Dim_Assignments_Rates`:** The temporal billing rules engine. Links a Person or Task to a Project with an `Effective_Date` and `Billable_Rate` to handle mid-project contract changes seamlessly.

### 3.2 Transactional Logs (Actuals)

- **`Fact_Actuals`:** Hourly delivery logs. Populated via the Toggl API. Includes Project, Person, Task, raw Date, computed `Month_Bucket`, and decimal Hours.

- **`Fact_Fixed_Actuals`:** Flat-rate/milestone revenue logs. Populated via manual UI entry. Includes Project, Invoice Date, Description, and Invoice Amount.

### 3.3 Scenario Planning (Forecasts)

- **`Scenario`:** Metadata for planning branches. Fields: `id`, `name`, `is_baseline` (boolean), `author`, `created_at`.
- **`HistoricalForecast`:** Immutable snapshot table. Stores locked allocation records for past months to preserve "Forecast vs. Actual" variance reporting integrity.
- **`ForecastAllocation`:** The core planning metric. Fields: `scenario_id`, `project_id`, `person_id`, `task_name`, `month_bucket`, `planned_hours`.

## 4. Data Ingestion & ETL Workflows

### 4.1 Master Data Synchronization

- **Mechanism:** Python CLI tool/library interacting with the Toggl API.
- **Behavior:** Uses a "Partial Update" (e.g., `update_or_create`) pattern. Toggl acts as the source of truth for names, emails, and base rates. Local operational metadata (e.g., W2 vs 1099, capacity ceilings) is managed via a dedicated "Enrichment Dashboard" UI and is explicitly protected from API overwrites.

### 4.2 Hourly Actuals Ingestion

- **Mechanism:** User-triggered "Import Window" via the UI (Start Date / End Date).
- **Behavior:** Uses a "Sync-and-Purge" upsert pattern matching Toggl entry IDs. Handles downstream reclassifications and deletions perfectly. Automatically maps exact calendar dates to `Month_Bucket` values (end of month) during ingestion.

### 4.3 PTO Handling

- **Mechanism:** Handled as a standard, non-billable project allocation.
- **Behavior:** Does _not_ dynamically reduce a user's `Max_Weekly_Hours`. Instead, it adds to "Total Planned Hours" (triggering burnout/over-allocation ⚠️ warnings if combined with high billable hours) while correctly reducing "Billable Planned Hours" (triggering bench/under-utilization 📉 warnings). Resolves to $0 revenue automatically.

## 5. Core Business Logic (The Pandas Engine)

The Pandas engine replaces the spreadsheet's `View_Unified_Facts` tab. It handles all complex business logic on the server before passing JSON to the frontend.

1. **Ledger Compilation:** Concatenates `Fact_Actuals`, `Fact_Fixed_Actuals`, `HistoricalForecast`, and the active Scenario's `ForecastAllocations` into a unified dataframe.
2. **Hierarchical Rate Resolution:** Executes an effective-dated lookup. Defaults to the Person's base rate on a project, but overrides it if a specific Task rate exists for that time period.
3. **Fixed-Fee Routing:** Injects `Hours = 0` for fixed-fee actuals, mapping the invoice dollar amount straight to the Gross Revenue column to avoid skewing utilization metrics.

## 6. Security & Role-Based Access Control (RBAC)

Authentication is globally enforced via `django-google-sso`. Django `Groups` manage authorization.

- **Tier 1 (Executives / Finance):** Unrestricted access. Can view billing rates, contract ceilings, and gross revenue projections.
- **Tier 2 (Resource Managers):** Operational access only. Pandas explicitly drops `Gross_Revenue` and `Billable_Rate` columns from the API payload before serialization. Can view portfolio-wide hours, capacity constraints, and heat maps.

- **Tier 3 (Individual Contributors):** Self-service access. Grid UI is filtered to show only their assigned projects. They can enter future PTO and adjust personal task estimates directly into the active scenario pipeline.

## 7. Frontend UI / UX Workflows

### 7.1 Scenario Branching

Users can duplicate the baseline scenario into a sandbox. Modifying an allocation cell via the JS Data Grid fires an HTMX/AJAX `PATCH` request. The Pandas engine recalculates the variance and HTMX dynamically swaps the updated top-line dashboard metrics into the DOM. Finalized scenarios are pushed live via a "Promote to Baseline" action.

### 7.2 Executive Analytics Dashboard

A unified interface combining high-level visuals with granular data introspection.

- **Global Controls:** Scenario Dropdown, Project/Person/Role filters managed by Alpine.js.
- **Visual Canvas:** ApexCharts displaying rolling 12-month metrics for Financial Performance (Revenue vs Forecast) and Resource Utilization.
- **Introspection Ledger:** Tabulator configured with dynamic Row Grouping, allowing managers to instantly pivot between `Project -> Person` views and `Person -> Project` views. Client-side filtering ensures instant chart/grid updates without redundant server calls.

## 8. Project Layout

```txt
resource-planning-engine/
├── .devcontainer/                  # Local VS Code development environment
│   ├── Dockerfile
│   ├── devcontainer.json
│   ├── postAttach.sh
├── appcontainer/                   # Production build and routing artifacts
│   ├── Dockerfile                  # Multi-stage wheel build
│   ├── gunicorn.conf.py
│   ├── nginx.conf
│   └── proxy.conf
├── compose.yml                     # Simplified compose file
├── pyproject.toml                  # Project metadata and dependencies
├── manage.py
└── resource_planning/              # Main Django application package
    ├── __init__.py
    ├── settings.py                 # Base Django settings
    ├── urls.py                     # Main URL routing
    ├── wsgi.py                     # WSGI entry point
    │
    ├── core/                       # Foundational Dimensions & Master Data
    │   ├── models.py               # Dim_People, Dim_Projects, Dim_Assignments_Rates
    │   ├── admin.py                # Enrichment Dashboard admin views
    │   └── toggl.py                # Toggl API sync logic
    │
    ├── actuals/                    # Transactional Logs
    │   ├── models.py               # Fact_Actuals, Fact_Fixed_Actuals
    │   └── views.py                # Fixed-fee CRUD, Toggl Actuals import window
    │
    ├── forecasting/                # Scenario Planning & Matrix Grid
    │   ├── models.py               # Scenario, HistoricalForecast, ForecastAllocation
    │   └── views.py                # HTMX endpoints for the Tabulator JS Grid
    │
    ├── analytics/                  # The Pandas Processing Engine
    │   ├── engine.py               # Ledger compilation and hierarchical rate math
    │   └── views.py                # JSON payload generation for ApexCharts/Tabulator
    │
    └── static/                     # Frontend Assets
        ├── css/
        ├── js/                     # Tabulator & ApexCharts initializers
        └── vendor/                 # HTMX, Alpine.js (if downloaded locally)
```
