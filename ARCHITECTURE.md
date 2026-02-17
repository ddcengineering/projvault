# ProjVault — Mechanical Engineering Project Intelligence System

## Overview

ProjVault indexes a directory tree of AutoCAD-based mechanical engineering projects into a searchable database with a web UI. A background worker watches for file changes in real-time, tracks project progress, and maintains relationships between projects, clients, organizations, and drawings.

**On-prem. Self-hosted. Your data stays yours.**

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Project File Share (NAS/SMB)                  │
│                                                                 │
│  /Projects/                                                     │
│    ├── 2024/                                                    │
│    │   ├── 2024-001_SchoolBoard-HVAC-Renovation/                │
│    │   │   ├── drawings/                                        │
│    │   │   │   ├── HVAC-Plan-Floor1.dwg                         │
│    │   │   │   ├── HVAC-Plan-Floor2.dwg                         │
│    │   │   │   └── HVAC-Sections.dwg                            │
│    │   │   ├── images/                                          │
│    │   │   ├── specs/                                           │
│    │   │   ├── submittals/                                      │
│    │   │   └── project.json  ← ProjVault metadata (auto-gen)   │
│    │   └── 2024-002_Hospital-Piping-Upgrade/                    │
│    └── 2025/                                                    │
│                                                                 │
│  /Clients/                                                      │
│    ├── architects/                                              │
│    │   ├── smith-and-partners/                                  │
│    │   │   └── client.json  ← contact, notes, linked projects  │
│    │   └── modern-design-group/                                 │
│    └── organizations/                                           │
│        ├── township-school-board/                                │
│        └── regional-hospital/                                   │
└──────────────────────┬──────────────────────────────────────────┘
                       │  watches (inotify/fsevents/polling)
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ProjVault Worker (Daemon)                     │
│                                                                 │
│  ┌───────────────┐  ┌───────────────┐  ┌────────────────────┐  │
│  │ File Watcher  │  │  DWG Parser   │  │  Thumbnail Gen     │  │
│  │ (chokidar/    │  │  (ODA File    │  │  (ImageMagick /    │  │
│  │  watchman)    │  │   Converter / │  │   LibreCAD /       │  │
│  │              │  │   ezdxf for   │  │   ODA viewer)      │  │
│  │              │  │   DXF)        │  │                    │  │
│  └───────────────┘  └───────────────┘  └────────────────────┘  │
│                                                                 │
│  ┌───────────────┐  ┌───────────────┐  ┌────────────────────┐  │
│  │ Metadata      │  │  Progress     │  │  Relationship      │  │
│  │ Extractor     │  │  Tracker      │  │  Linker            │  │
│  │ (file stats,  │  │  (change freq,│  │  (client ↔ project │  │
│  │  folder scan) │  │   milestone   │  │   drawing refs)    │  │
│  │              │  │   detection)  │  │                    │  │
│  └───────────────┘  └───────────────┘  └────────────────────┘  │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Layer                                  │
│                                                                 │
│  ┌────────────────────────┐  ┌──────────────────────────────┐  │
│  │  PostgreSQL             │  │  File-based Search Index     │  │
│  │  • projects             │  │  (Meilisearch or SQLite FTS) │  │
│  │  • drawings             │  │  • full-text search on       │  │
│  │  • clients              │  │    project names, notes,     │  │
│  │  • organizations        │  │    drawing titles, tags      │  │
│  │  • file_entries          │  │                              │  │
│  │  • project_clients      │  │                              │  │
│  │  • drawing_references   │  │                              │  │
│  │  • activity_log         │  │                              │  │
│  │  • project_milestones   │  │                              │  │
│  └────────────────────────┘  └──────────────────────────────┘  │
│                                                                 │
│  ┌────────────────────────┐                                     │
│  │  Thumbnail Cache        │                                     │
│  │  (local disk / SQLite)  │                                     │
│  └────────────────────────┘                                     │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Web Application                              │
│                                                                 │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  Backend: Node.js (Fastify) or Python (FastAPI)            │ │
│  │  • REST API for queries, project CRUD, client management   │ │
│  │  • WebSocket for live file change notifications            │ │
│  │  • SSE for progress dashboard updates                      │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                 │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  Frontend: React (Vite) or Next.js                         │ │
│  │  • Project browser with grid/list view                     │ │
│  │  • Drawing viewer with thumbnails                          │ │
│  │  • Client/org directory                                    │ │
│  │  • Search with filters                                     │ │
│  │  • Progress dashboards & timeline                          │ │
│  │  • New project scaffolding wizard                          │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📊 Data Model

### Core Entities

```sql
-- Projects
projects
├── id                  UUID
├── project_number      TEXT        "2024-001"
├── name                TEXT        "SchoolBoard HVAC Renovation"
├── description         TEXT
├── project_type        ENUM        (hvac, plumbing, piping, fire_protection, 
│                                    mechanical, multi_discipline, other)
├── status              ENUM        (planning, in_progress, review, 
│                                    submitted, complete, archived)
├── priority            ENUM        (low, normal, high, urgent)
├── directory_path      TEXT        "/Projects/2024/2024-001_..."
├── estimated_size      ENUM        (small, medium, large, xl)
├── actual_hours        DECIMAL
├── start_date          DATE
├── due_date            DATE
├── completed_date      DATE
├── tags                TEXT[]       ["hvac", "renovation", "k12"]
├── notes               TEXT
├── created_at          TIMESTAMP
└── updated_at          TIMESTAMP

-- Drawings (AutoCAD files)
drawings
├── id                  UUID
├── project_id          FK → projects
├── filename            TEXT        "HVAC-Plan-Floor1.dwg"
├── file_path           TEXT        (relative to project dir)
├── file_type           ENUM        (dwg, dxf, pdf, dwf)
├── file_size_bytes     BIGINT
├── title               TEXT        (extracted or manual)
├── sheet_number        TEXT        "M-101"
├── discipline          ENUM        (mechanical, plumbing, fire, electrical, arch)
├── revision            TEXT        "Rev 3"
├── revision_date       DATE
├── dwg_version         TEXT        "AutoCAD 2024"
├── thumbnail_path      TEXT
├── checksum            TEXT        (SHA-256 for change detection)
├── last_modified       TIMESTAMP
├── created_at          TIMESTAMP
└── updated_at          TIMESTAMP

-- Drawing cross-references (old drawings linked to new projects)
drawing_references
├── id                  UUID
├── source_drawing_id   FK → drawings    (the drawing doing the referencing)
├── target_drawing_id   FK → drawings    (the drawing being referenced)
├── reference_type      ENUM        (xref, copy, inspiration, supersedes)
├── notes               TEXT
└── created_at          TIMESTAMP

-- Clients (architects, engineers, consultants)
clients
├── id                  UUID
├── name                TEXT        "Smith & Partners Architects"
├── client_type         ENUM        (architect, engineer, consultant, 
│                                    contractor, owner, other)
├── contact_name        TEXT
├── email               TEXT
├── phone               TEXT
├── address             TEXT
├── website             TEXT
├── notes               TEXT
├── directory_path      TEXT        "/Clients/architects/smith-and-partners/"
├── created_at          TIMESTAMP
└── updated_at          TIMESTAMP

-- Organizations (end clients — school boards, hospitals, etc.)
organizations
├── id                  UUID
├── name                TEXT        "Township School Board"
├── org_type            ENUM        (education, healthcare, government, 
│                                    commercial, industrial, residential, other)
├── contact_name        TEXT
├── email               TEXT
├── phone               TEXT
├── address             TEXT
├── notes               TEXT
├── directory_path      TEXT
├── created_at          TIMESTAMP
└── updated_at          TIMESTAMP

-- Project ↔ Client relationships
project_clients
├── id                  UUID
├── project_id          FK → projects
├── client_id           FK → clients
├── organization_id     FK → organizations  (nullable)
├── role                ENUM        (prime_consultant, sub_consultant, 
│                                    architect, contractor, owner)
└── created_at          TIMESTAMP

-- All files tracked (not just drawings)
file_entries
├── id                  UUID
├── project_id          FK → projects
├── file_path           TEXT
├── file_name           TEXT
├── file_type           TEXT        (extension)
├── file_size_bytes     BIGINT
├── mime_type           TEXT
├── checksum            TEXT
├── last_modified       TIMESTAMP
├── first_seen          TIMESTAMP
├── last_seen           TIMESTAMP
└── is_deleted          BOOLEAN

-- Activity log (change history)
activity_log
├── id                  UUID
├── project_id          FK → projects
├── file_path           TEXT
├── event_type          ENUM        (created, modified, deleted, renamed, moved)
├── file_size_bytes     BIGINT
├── details             JSONB
├── timestamp           TIMESTAMP
└── detected_at         TIMESTAMP

-- Project milestones (auto-detected + manual)
project_milestones
├── id                  UUID
├── project_id          FK → projects
├── name                TEXT        "First drawing uploaded" / "50% complete"
├── milestone_type      ENUM        (auto, manual)
├── trigger_rule        TEXT        (for auto: "drawing_count >= 5")
├── achieved_at         TIMESTAMP
├── notes               TEXT
└── created_at          TIMESTAMP
```

---

## 🔍 Query Examples

These are the kinds of questions ProjVault answers instantly:

### By Client/Organization
- "Show me all projects with Architect X"
- "What work have we done for School Board Y?"
- "List every project where Smith & Partners was the prime consultant"

### By Time
- "Projects started in Q3 2024"
- "What's been modified in the last 7 days?"
- "Which projects are overdue?"

### By Type & Size
- "All HVAC projects, large size"
- "Fire protection jobs from 2023"
- "Multi-discipline projects currently in progress"

### By Contents
- "Find drawings with 'boiler' in the title"
- "Projects that reference drawing M-101 from the hospital job"
- "Which projects have more than 20 drawings?"

### Progress & Insights
- "What's the activity trend on Project 2024-015?"
- "Which projects haven't been touched in 30+ days?"
- "Average time from start to completion for HVAC jobs"
- "How many active projects per architect?"

---

## 🔄 Worker Process

The worker daemon runs continuously on-prem and handles:

### File Watching
- Monitors the project directory tree using OS-level file events (fsevents on macOS, inotify on Linux)
- Falls back to polling every 60 seconds for network shares (SMB/NFS)
- Detects: new files, modifications (checksum comparison), deletions, renames, moves

### On File Change
1. **Hash the file** — compare SHA-256 to detect real changes vs. timestamp-only updates
2. **Extract metadata** — file size, type, modification time
3. **For DWG/DXF files:**
   - Parse drawing metadata (version, title block info if extractable)
   - Generate thumbnail (via ODA File Converter → PDF → PNG, or ezdxf for DXF)
   - Detect xrefs (external references to other drawings)
4. **Log the activity** — timestamp, event type, file details
5. **Update progress indicators** — file count changes, recent activity scoring
6. **Trigger search re-index** — update full-text search with new/changed content

### Scheduled Tasks
- **Hourly:** Full directory reconciliation (catch anything the watcher missed)
- **Daily:** Generate project progress reports, detect stale projects
- **Weekly:** Thumbnail regeneration for modified drawings, orphan detection

---

## 📱 Web UI Features

### 1. Dashboard
- Active projects count with status breakdown (pie chart)
- Recently modified projects (live-updating via WebSocket)
- Projects by status timeline (Gantt-style)
- Stale project alerts (no activity in X days)
- Upcoming deadlines
- Activity heatmap (which days/weeks are busiest)

### 2. Project Browser
- Grid view with thumbnail of primary drawing
- List view with sortable columns
- Filters: status, type, size, client, organization, date range, tags
- Full-text search across project names, descriptions, notes, drawing titles
- Bulk actions (archive, tag, assign client)

### 3. Project Detail
- Overview: name, number, type, status, dates, description
- **Drawing Gallery:** thumbnails of all DWG/DXF files with viewer
- **File Tree:** full directory listing with sizes and last-modified
- **Activity Timeline:** chronological log of all file changes
- **Progress Chart:** file activity over time (line graph)
- **Linked Clients/Orgs:** who's involved and their role
- **Referenced Drawings:** links to drawings from other projects (xrefs)
- **Milestones:** auto-detected and manual markers
- **Notes:** free-form project notes

### 4. Drawing Viewer
- Thumbnail gallery for all drawings in a project
- Click to view larger preview (PNG/PDF render)
- Metadata panel: sheet number, revision, discipline, file size
- "Used in" — shows which other projects reference this drawing
- Side-by-side revision comparison (if multiple revisions exist)

### 5. Client & Organization Directory
- Searchable list of all architects, engineers, consultants
- Organization profiles (school boards, hospitals, etc.)
- **Relationship view:** "Architect X → 12 projects → 3 organizations"
- Contact info, notes, linked project history
- Add/edit from the UI or from `client.json` files in the directory

### 6. New Project Wizard
- Enter project number, name, type, client, organization
- Auto-creates the folder structure on disk:
  ```
  /Projects/2025/2025-017_ClientName-ProjectDesc/
  ├── drawings/
  ├── images/
  ├── specs/
  ├── submittals/
  ├── correspondence/
  └── project.json
  ```
- Optionally link existing drawings from past projects (creates xrefs)
- Pre-populate from templates (e.g., "Standard HVAC Project" template)

### 7. Search
- Global search bar with instant results
- Faceted filtering (type, status, client, date, tags)
- Search drawings by sheet number, title, or discipline
- Search clients and organizations
- Recent searches and saved queries

### 8. Insights & Reports
- **Project velocity:** average files added per week per project
- **Client breakdown:** total projects, total hours, revenue per client
- **Type distribution:** how much HVAC vs. plumbing vs. fire protection
- **Seasonal trends:** busiest months/quarters
- **Completion rates:** on-time vs. late delivery
- **Drawing stats:** average drawings per project, most-referenced drawings
- Export reports as PDF or CSV

---

## 🛠️ Tech Stack (On-Prem)

| Component | Technology | Why |
|---|---|---|
| **Backend API** | Python (FastAPI) | Great ecosystem for file processing, async support |
| **Database** | PostgreSQL 16 | Robust, JSONB support, full-text search built-in |
| **Search** | PostgreSQL FTS (or Meilisearch if needed) | Keep it simple, upgrade path available |
| **File Watcher** | watchdog (Python) | Cross-platform, handles network shares |
| **DWG Processing** | ODA File Converter (free) + ezdxf (DXF) | Industry standard for AutoCAD file access |
| **Thumbnails** | ODA → PDF → ImageMagick PNG | Reliable pipeline for DWG previews |
| **Frontend** | React + Vite + Tailwind | Fast, modern, easy to customize |
| **Deployment** | Docker Compose | Single `docker-compose up` on any server |
| **Reverse Proxy** | Caddy or Nginx | HTTPS, auth, static file serving |
| **Task Queue** | Celery + Redis (or just asyncio) | For heavy processing like thumbnail gen |

### Deployment: One Command
```bash
docker-compose up -d
# Services: api, worker, postgres, redis, web
# Mount your project directory as a volume
```

### Hardware Requirements (On-Prem)
- **Minimum:** Any modern PC/server, 8GB RAM, SSD recommended
- **Recommended:** 16GB RAM, NVMe SSD, mounted network share for project files
- **Storage:** Database is small (metadata only) — project files stay where they are

---

## 🗂️ Directory Convention

ProjVault works with your existing directory structure but recommends:

```
/Projects/
  └── {YEAR}/
      └── {YEAR}-{SEQ}_{Client}-{Description}/
          ├── drawings/        ← AutoCAD files (.dwg, .dxf)
          ├── images/          ← Photos, renders, scans
          ├── specs/           ← Specifications, standards
          ├── submittals/      ← Submittal packages
          ├── correspondence/  ← Emails, letters, RFIs
          └── project.json     ← ProjVault metadata (auto-maintained)

/Clients/
  ├── architects/
  │   └── {slug}/
  │       └── client.json
  ├── engineers/
  ├── contractors/
  └── organizations/
      └── {slug}/
          └── client.json
```

**ProjVault adapts to you** — it can index any existing structure. The conventions above are optional but unlock auto-detection features.

---

## 🚀 Build Phases

### Phase 1 — Core (MVP)
- PostgreSQL schema + migrations
- File watcher daemon with change detection
- Project, drawing, and file indexing
- REST API for CRUD + search
- Web UI: project browser, project detail, file tree
- Basic search with filters
- Docker Compose deployment

### Phase 2 — Relationships & Intelligence
- Client/organization directory + linking
- Drawing cross-references (xref detection)
- New project wizard with folder scaffolding
- Activity timeline and progress tracking
- DWG thumbnail generation pipeline
- Drawing viewer in browser

### Phase 3 — Insights & Polish
- Dashboard with charts and analytics
- Progress reports and insights
- Stale project alerts
- Milestone auto-detection
- Saved searches and bookmarks
- PDF/CSV report export
- Template system for new projects
- Bulk operations
