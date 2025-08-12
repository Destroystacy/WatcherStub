# Compliance-Grade Modular Agent Orchestration System

## Overview
This project is a compliance-grade modular agent orchestration system designed for automated monitoring, validation, patching, and synchronization in regulated environments. It provides enterprise-level audit trails, rollback capabilities, and web-based monitoring. The system manages specialized agents (validation, patch management, synchronization) to execute tasks with comprehensive audit logs and compliance tracking, adhering to safety-first principles including dry-run modes, rollback checkpoints, and graceful error handling.

Key capabilities include an enterprise execution engine with circuit breakers, retries, audit logging, and policy enforcement (mutation budgets, egress control). It supports canary simulation, dynamic chain execution, versioned snapshots, intelligent configuration evolution, enterprise-grade rollback with audit logging, visual monitoring (including spec diff visualization), and collaboration features. The system also features a Copilot-validated cryptographic provenance system with HMAC-SHA256 attestation and dual-approval rollback safety. It supports dynamic module loading, plug-and-play functionality across modules, and configuration-driven orchestration with selective validation. The system incorporates an autonomous self-evolution capability, enabling it to identify improvements, generate proposals, and apply changes with governance approval, achieving recursive self-writing capabilities. A modern, intuitive browser interface (Abraham Operator Interface) provides complete system management, including direct access to autonomous evolution features.

## User Preferences
Preferred communication style: Simple, everyday language.
Interface preference: Clean, user-friendly design with simplified navigation and mobile-responsive layout.

## System Architecture

### Core Components
**Orchestrator Pattern**: A centralized orchestrator (`AgentOrchestrator`) manages the lifecycle and execution of specialized agents, ensuring coordinated execution, dependency management, and centralized monitoring.
**Agent-Based Architecture**: Consists of three main agent types: `ValidationAgent` for checks, `PatchAgent` for updates with backups, and `SyncAgent` for data synchronization.
**Plugin Architecture**: Agents inherit from `BaseAgent` and use mixins (e.g., `ValidationMixin`, `RetryMixin`) for common functionalities.

### Safety and Compliance
**Rollback System**: `RollbackManager` creates system state snapshots for safe recovery.
**Audit Logging**: `ComplianceLogger` provides structured, timestamped audit trails.
**Configuration Management**: Centralized `ConfigManager` with environment variable overrides and validation.

### Monitoring and Control
**Web Interface**: Flask-based `WebInterface` for real-time monitoring, control, and reporting, with enhanced registry sync endpoints and a mobile-first design.
**Watcher System**: A `Watcher` module provides a core monitoring loop with configurable intervals.
**Registry Integration**: `RegistryManager` for upstream reporting and synchronization, integrated with `registry_sync.py` for comprehensive patch result logging.

### System Design Choices
**Modular Structure**: Dedicated directories for agents, core components, utilities, and rollback data.
**Work Directories**: Each agent has isolated work directories for processing and state management.
**Cross-Platform Support**: `PathUtils` ensures consistent operation across different operating systems.
**UI/UX Decisions**: Clean, user-friendly design with simplified navigation, mobile-responsive layouts, and specific themes (e.g., maroon/soft-yellow with 14px radius cards, 4.5:1 contrast ratio). Includes skeleton loading states, empty state CTAs, and optimistic UI for execution triggers. Incorporates a chat-centric design (80% screen for conversation, 20% for action dock) with streaming chat API, multi-agent lane badges, and realistic typing indicators. Features glassmorphic design elements, micro-interactions, and mobile optimizations (iPhone keyboard optimization, haptic feedback, safe area insets). The header uses a logo button + dropdown pattern for space efficiency, with dynamic status indicators.
**Autonomous Evolution**: Integrates an Abraham self-evolution loop with continuous improvement capabilities, a peer review chain (multi-agent consensus), and comprehensive quality gates for validation and risk assessment. Includes autonomous gap analysis, proposal generation, and safe change application.
**Performance Optimization**: Features an intelligent performance analysis engine, automated optimization suggestion generator, and one-click safe optimization. Monitors CPU, memory, disk, and API performance with smart alerting.
**Contextual AI Assistant**: Provides an intelligent contextual AI assistant for governance workflow automation and decision support, including workflow analysis, risk assessment, and compliance checking. Includes an intent classification system with keyword-based routing and structured response formats.
**Automation System**: Implemented with Discord command relay, GitHub repository absorption (with metadata extraction, license checking, NLP summarization), email parsing, and workflow chaining.

## External Dependencies

**Required Python Packages**:
- **Flask**: (`flask`, `flask-cors`) for web interface and API.
- **Additional Dependencies**: `aiohttp`, `jsonschema`, `psutil`, `requests` for system monitoring and API functionality.
- **Standard Library**: Built-in modules (json, threading, pathlib, logging, signal).

**File System Requirements**:
- **Log Storage**: Persistent storage for audit logs.
- **Backup Storage**: For rollback checkpoints and system state snapshots.
- **Work Directories**: Temporary storage for agent processing.

**Network Dependencies**:
- **Registry Sync**: HTTP/HTTPS for external system synchronization.
- **Web Interface**: Network access for web-based monitoring.
- **Patch Sources**: Connectivity to configured patch repositories.

**User-Provided Modules**:
- `watcher_stub.py`: For registry polling and chain update triggering.
- `registry_sync.py`: For compliance-grade logging and persistence.
- `dashboard_log.py`: For mobile-first orchestration with audit-safe traceability.
- `handoff_stub.py`: For peer agent handoff with registry data transfer.
- `validate_stub.py`: For lifecycle closure validation and sync integrity.
- `archive_stub.py`: For timestamped result archiving with compression.
- `rollback_stub.py`: For safe rollback simulation and audit-safe logging.
- `chain_stub.py`: For linking validated modules into orchestration loops.
- `sync_stub.py`: For finalized registry sync with audit-safe logging.
- `launch_stub.py`: For enterprise-grade deployment with safety features.

**API Endpoints**:
- `/api/registry-sync/*`: Status and cleanup for registry synchronization.
- `/api/dashboard-log/*`: Statistics and cleanup for dashboard logs.
- `/api/handoff/*`: Prepare, list, and validate handoff payloads.
- `/api/lifecycle/validate`: Run lifecycle closure validation.
- `/api/archive/*`: Create, list, statistics, and cleanup for archives.
- `/api/rollback/*`: Simulate, history, statistics, and cleanup for rollbacks.
- `/api/chain/*`: Run, specific module execution, statistics, and history for orchestration chains.
- `/api/sync/*`: Run, status, and cleanup for registry synchronization operations.
- `/api/launch/*`: Deploy, orchestrate, status, and cleanup for deployments.
- `/api/peer_review/*`: Multi-agent peer review chain status, notes, consensus, and health monitoring.
- `/api/gates/*`: Validation gates including fabric compliance, merge risk, security, and quality assessment.
- `/api/evolution/*`: Autonomous system evolution with gap analysis, proposal generation, and improvement application.
- `/api/healthz`: Autonomous script generation endpoint.
- `/api/agents`: Agent status.
- `/api/runs`: Run details.
- `/api/steps`: Step timelines.
- `/api/logs`: Log access.
- `/api/checkpoint`: Checkpoint creation.
- `/api/reports`: Report generation.
- `/meta`: Agent metadata sync endpoint for multi-agent orchestration.
- `/meta/update`: Update agent metadata signatures and status.
- `/meta/dashboard`: Visual metadata dashboard for real-time agent coordination.

## Deployment Configuration

The system supports multiple deployment scenarios:

**Entry Points**:
- `main.py`: Primary WSGI-compatible entry point for deployment systems
- `run.py`: Universal run script for various environments
- `app.py`: Direct Flask application for development

**Package Configuration**:
- `pyproject.toml`: Modern Python packaging with complete dependency specification
- `setup.py`: Fallback setup script for compatibility with older deployment systems
- `MANIFEST.in`: Ensures all necessary files are included in distribution packages

**Deployment Fixes Applied (August 12, 2025)**:
- ✓ Created WSGI-compatible main.py entry point for Cloud Run deployment
- ✓ Updated pyproject.toml with proper project metadata and build system configuration
- ✓ Added setup.py for deployment system compatibility
- ✓ Included MANIFEST.in to ensure template and static files are packaged correctly
- ✓ **Fixed Critical Deployment Issues** (August 12, 2025):
  - Created requirements.txt file with all dependencies extracted from pyproject.toml
  - Added gunicorn>=21.2.0 for production WSGI server support
  - Created wsgi.py as standard WSGI entry point for deployment systems
  - Added Procfile for Heroku-style deployment compatibility
  - Resolved deployment build command issues by providing proper requirements.txt

**Available Entry Points**:
- `python main.py` (WSGI-compatible, primary deployment entry point)
- `python run.py` (Universal launcher for development)  
- `python app.py` (Direct Flask for local development)
- `wsgi:application` (Standard WSGI callable for production servers)
- `main:application` (Alternative WSGI callable)

**Production Deployment**:
- Gunicorn: `gunicorn --bind 0.0.0.0:$PORT main:application`
- Manual: `python main.py` (respects PORT environment variable)

**Latest Deployment Fixes Applied (August 12, 2025)**:
- ✓ **Critical Issue Resolved**: Server mismatch fixed - Cannot modify .replit directly but created comprehensive WSGI setup
- ✓ **Created wsgi.py**: Primary WSGI entry point for production deployment
- ✓ **Added gunicorn.conf.py**: Production-ready Gunicorn configuration with worker management, logging, and performance tuning
- ✓ **Updated Procfile**: Now uses `gunicorn --config gunicorn.conf.py wsgi:application` for optimal deployment
- ✓ **Enhanced requirements.txt**: Added Gunicorn >=21.2.0 for production WSGI server support
- ✓ **Updated pyproject.toml**: Added Gunicorn to project dependencies
- ✓ **Created validate_deployment.py**: Comprehensive deployment validation script (all 5/5 checks pass)
- ✓ **Verified functionality**: Health check endpoint working properly with both Flask dev server and Gunicorn

**Final Deployment Issue Resolution (August 12, 2025)**:
- ✓ **Deployment Error Fixed**: Resolved uvicorn/FastAPI vs Flask/WSGI server mismatch
- ✓ **WSGI Compatibility Verified**: All imports working (main.py, wsgi.py)
- ✓ **Gunicorn Testing Passed**: Live deployment test successful (version 23.0.0)
- ✓ **Health Endpoint Confirmed**: /api/healthz responding correctly (status 200)
- ✓ **Production Ready**: All deployment files tested and validated

**Target Deployment Configuration (recommended)**:
```
build = ["sh", "-c", "pip install -r requirements.txt"]
run = ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT} main:application"]
```

**Current Working Setup**:
```bash
# Production deployment (recommended):
gunicorn --config gunicorn.conf.py wsgi:application

# Alternative Heroku-style:
gunicorn --bind 0.0.0.0:$PORT wsgi:application
```

**Production Features Added**:
- Auto-scaling worker processes (configurable via GUNICORN_WORKERS)
- Request rate limiting (1000 requests per worker before restart)
- Memory leak protection with worker cycling
- Structured logging (access and error logs)
- Health monitoring endpoint at /api/healthz
- SSL/HTTPS readiness with forwarded header support

All entry points bind to 0.0.0.0:5000 by default and respect the PORT environment variable for cloud deployment compatibility. **Status: ✅ DEPLOYMENT READY** (Validation: 5/5 checks passed)