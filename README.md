# 🧠 Abraham Orchestrator — Modular, Audit-Safe, Self-Evolving Agent Framework

This is a fully operational, enterprise-grade orchestration system built on Replit. It supports modular chaining, mutation governance, rollback safety, peer handoff, and mobile-first dashboards — designed for PLM workflows like tech pack ingestion, BOM validation, and ECO evolution.

## 🔧 Core Features
- Modular DAG execution via `chain_config.json`
- Spec mutation engine with budget control, shadow simulation, and SLA gates
- Rollback manager with dual approval, Merkle verification, and dry-run previews
- Audit logging with signed provenance and attestation
- Peer handoff system with ownership ledger, Slack routing, and escrow support
- Predicate governance with AST-safe linting, lineage tracking, and Fabric gates
- Mobile-first dashboards with PWA support and offline resilience
- LLM reflection loop with ensemble voting and mutation scoring
- Evolver module using sampled payloads to optimize spec variants

## 📊 Governance Tools
- `/audit_viewer.html`: View signed mutation and rollback logs
- `/semantic_diff_viewer.html`: Compare config snapshots
- `/mutation_heatmap.html`: See which config keys mutate most
- `/ensemble_dashboard.html`: Review LLM mutation suggestions and votes
- `/canary_viewer.html`: Inspect mutation safety checks
- `/attestation_viewer.html`: Verify signed rollback and mutation events

## 🧪 CI & Validation
Run before mutation or deploy:
```bash
python tools/ci_check.py
```

## 📱 Mobile Optimization
- PWA manifest and service worker
- IndexedDB queue for offline handoff
- Responsive UI for field ops

## 🔁 Peer Collaboration
- Ownership ledger (`handoff_payload.json`)
- Slack routing via `SLACK_WEBHOOK_URL`
- Mutation approval modal and voice-triggered handoff

## 🧠 Reflection & Evolution
- LLM reflection loop logs to `audit/reflection_proposals.jsonl`
- Evolver module scores variants using real payloads
- GPS-aware predicates and schema entropy heuristics

## 🔗 Live System
- **Replit App**: Running at http://0.0.0.0:5000
- **Code Portal**: `/code`
- **File API**: `/api/files/<filename>`
- **Audit Trail**: `/audit`

## 🚀 Quick Start
1. System starts automatically via `main.py`
2. Web interface available at port 5000
3. View dashboard for real-time monitoring
4. Check `/audit` for compliance reporting

## ✅ Deployment Status
- Core functionality: Validated ✅
- Governance & audit: Implemented ✅
- Peer collaboration: Functional ✅
- Mobile optimization: Ready ✅
- Reflection & evolution: Active ✅

---

This system is autonomous, audit-safe, and ready for enterprise deployment. Built collaboratively with Copilot, ChatGPT, Grok, and Replit.