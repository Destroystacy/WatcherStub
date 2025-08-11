# Enterprise Orchestration System - Operations Runbook

## Overview

This runbook covers operational procedures for the enterprise orchestration system, including monitoring, troubleshooting, and emergency procedures.

## System Architecture Quick Reference

- **23 Specialized Modules**: Complete enterprise ecosystem with professional monitoring
- **Execution Engine**: Circuit breakers, retries, idempotency, and audit logging
- **Policy Engine**: Mutation budgets, egress control, escalation policies
- **Visual Monitoring**: Dashboard, handoff, rollback, and diff viewers
- **Live System**: https://ed82aa8a-5c81-4b26-8f73-0a6e7fbf1cc8-00-8suk94dllx9o.spock.replit.dev/

## Daily Operations

### System Health Checks

1. **Dashboard Monitoring** (`/dashboard.html`)
   - Check live system status (should show "healthy")
   - Verify execution cycles are completing successfully
   - Monitor error rates (should be <5%)
   - Check circuit breaker states (should be "CLOSED")

2. **Key Metrics to Monitor**
   ```
   - Execution success rate: >95%
   - Average response time: <2000ms
   - Circuit breaker failures: <10/day
   - Mutation budget remaining: Check daily limits
   - Rollback events: <1/week (unless planned)
   ```

### Routine Tasks

#### Morning Checklist
- [ ] Review overnight execution logs at `/api/logs?limit=50`
- [ ] Check for any escalations in `/handoff.html`
- [ ] Verify mutation budget status
- [ ] Review any pending approvals for HIGH/CRITICAL mutations
- [ ] Check rollback viewer for any overnight rollback events

#### Weekly Tasks
- [ ] Review mutation history and approve pending changes
- [ ] Audit secret rotation status (30-day cycle)
- [ ] Clean up old logs and archives
- [ ] Review system performance trends

## Monitoring and Alerting

### Dashboard Interfaces

1. **Main Dashboard** (`/dashboard.html`)
   - Live system status and metrics
   - Recent execution history
   - Agent status and health checks
   - Auto-refreshes every 10 seconds

2. **Handoff Viewer** (`/handoff.html`)
   - System state for peer handoff
   - Pending actions and incidents
   - Escalation status

3. **Rollback Viewer** (`/rollback_viewer.html`)
   - Rollback event history
   - Success rates and statistics
   - Compensating actions tracking

4. **Chain Diff Viewer** (`/chain_diff_viewer.html`)
   - Specification mutation comparison
   - Change tracking and impact analysis

### Key API Endpoints for Monitoring

```bash
# System health
curl http://localhost:5000/health

# Current status
curl http://localhost:5000/api/status

# Recent execution history
curl http://localhost:5000/api/execution-history?limit=10

# Agent status
curl http://localhost:5000/api/agents

# Recent logs
curl http://localhost:5000/api/logs?limit=20
```

### Log Files and Locations

- **Audit Logs**: `logs/audit.jsonl` (append-only with integrity hashes)
- **Compliance Logs**: `logs/compliance_audit_*.jsonl`
- **Execution Logs**: `chain_logs/chain_*.txt`
- **Rollback Events**: `rollback_events.json` and `rollback_log.md`
- **Mutation Logs**: `logs/mutations_YYYY-MM-DD.json`

## Troubleshooting

### Common Issues

#### 1. High Error Rate
**Symptoms**: Success rate <90%, multiple agent failures
**Investigation**:
```bash
# Check recent errors
curl http://localhost:5000/api/logs?limit=50 | grep -i error

# Check circuit breaker status
curl http://localhost:5000/api/status | grep -i circuit

# Review execution history
curl http://localhost:5000/api/execution-history?limit=10
```
**Resolution**:
- Check external dependencies (network, APIs)
- Verify configuration changes
- Consider rollback if recent spec changes

#### 2. Circuit Breaker Open
**Symptoms**: Modules failing with "circuit_open" status
**Investigation**:
- Check which side effect is affected (network, fs, db, etc.)
- Review failure patterns in audit logs
- Verify external service health

**Resolution**:
- Fix underlying issue
- Wait for automatic recovery (60s default)
- Manual reset via API if needed

#### 3. Mutation Budget Exceeded
**Symptoms**: Mutations rejected with budget error
**Investigation**:
```bash
# Check today's mutations
cat logs/mutations_$(date +%Y-%m-%d).json | jq length

# Review mutation policy
cat engine/policies.json | jq .mutation_limits
```
**Resolution**:
- Review and approve pending HIGH/CRITICAL mutations
- Adjust daily budget if appropriate
- Queue non-urgent mutations for tomorrow

#### 4. Rollback Required
**Symptoms**: System instability, spec regression
**Investigation**:
- Identify problematic changes via chain diff viewer
- Check rollback viewer for available checkpoints
- Review compensating actions

## Emergency Procedures

### System Pause
```bash
# Pause all execution cycles
curl -X POST http://localhost:5000/api/system/pause

# Verify pause status
curl http://localhost:5000/api/status | grep paused
```

### Emergency Rollback
1. **Identify Target State**
   - Use rollback viewer to find stable checkpoint
   - Review compensating actions required
   - Verify rollback safety (check for non-reversible operations)

2. **Execute Rollback**
   ```bash
   # Simulate first (dry run)
   curl -X POST http://localhost:5000/api/rollback/simulate \
     -H "Content-Type: application/json" \
     -d '{"checkpoint_id": "checkpoint_YYYYMMDD_HHMMSS", "dry_run": true}'
   
   # Execute if simulation passes
   curl -X POST http://localhost:5000/api/rollback/execute \
     -H "Content-Type: application/json" \
     -d '{"checkpoint_id": "checkpoint_YYYYMMDD_HHMMSS", "reason": "Emergency rollback - incident #123"}'
   ```

3. **Post-Rollback Verification**
   - Verify system health restored
   - Check all modules are functioning
   - Review and approve any compensating actions
   - Document incident in handoff notes

### Escalation Procedures

#### Level 1: Operational Issues
- Retry failed operations
- Check external dependencies
- Review recent changes
- Clear non-critical alerts

#### Level 2: System Instability
- Pause non-critical operations
- Assess rollback options
- Notify team lead
- Begin incident documentation

#### Level 3: Critical System Failure
- Execute emergency procedures
- Notify all stakeholders
- Activate war room if needed
- Consider external communication

## Configuration Management

### Chain Configuration (`chain_config.json`)
- **Schema Validation**: Automatic on system startup
- **Change Process**: All changes require validation against schema
- **Rollback**: Previous versions archived in `archives/chain_config/`

### Module Contracts (`contracts/`)
- **Validation**: Required for all modules
- **Version Management**: Semantic versioning enforced
- **Breaking Changes**: Require approval and migration plan

### Policies (`engine/policies.json`)
- **Mutation Limits**: Daily budgets and approval workflows
- **Egress Control**: Domain allowlists per module
- **Escalation Matrix**: Incident thresholds and contacts

## Security Procedures

### Secret Rotation (Monthly)
1. Generate new secrets using secure random generator
2. Update capability manager with new secrets
3. Verify all modules can access new secrets
4. Archive old secrets with retention period
5. Update audit logs with rotation events

### Access Control
- **Module Capabilities**: Scoped per module, not global
- **Egress Control**: Deny-by-default with explicit allowlists
- **Audit Trail**: All access attempts logged with integrity hashes

### Compliance Reporting
- **Daily**: System health and violation reports
- **Weekly**: Security posture and access reviews
- **Monthly**: Full compliance audit and secret rotation
- **Quarterly**: Penetration testing and vulnerability assessment

## Performance Optimization

### Monitoring Key Metrics
- **Execution Time**: Target <2000ms per module
- **Memory Usage**: Monitor for leaks in long-running processes
- **Network Latency**: Track external API response times
- **Database Connections**: Monitor connection pool health

### Optimization Strategies
1. **Caching**: Enable idempotency caching for stateless modules
2. **Parallelization**: Use parallel execution where appropriate
3. **Circuit Breakers**: Tune thresholds based on service SLAs
4. **Retry Policies**: Adjust backoff strategies per failure type

## Backup and Recovery

### Automated Backups
- **Checkpoints**: Created before each execution cycle
- **Retention**: 50 most recent checkpoints maintained
- **Verification**: Integrity checks on all backup files

### Recovery Procedures
1. **Checkpoint Recovery**: Use rollback manager for automated recovery
2. **File Recovery**: Manual restoration from backup directories
3. **Configuration Recovery**: Restore from version control or archives
4. **Database Recovery**: If using external databases, follow DB-specific procedures

## Contact Information

### Escalation Contacts
- **On-Call Engineer**: [Primary contact for immediate issues]
- **Team Lead**: [Secondary contact for major incidents]
- **Security Team**: [For security-related incidents]
- **Platform Team**: [For infrastructure issues]

### External Dependencies
- **Replit Platform**: Check status.replit.com for platform issues
- **External APIs**: Maintain contact list for third-party services
- **DNS/CDN**: Contact information for external services

## Appendix

### Useful Commands
```bash
# Get system metrics
curl -s http://localhost:5000/api/status | jq .

# Check mutation budget
cat logs/mutations_$(date +%Y-%m-%d).json 2>/dev/null | jq length || echo "0"

# List recent checkpoints
ls -la rollback/checkpoints/ | tail -10

# Check circuit breaker status
curl -s http://localhost:5000/health | jq .circuit_breakers

# View recent audit events
tail -20 logs/audit.jsonl | jq .
```

### Log Analysis Examples
```bash
# Find all errors in last hour
jq 'select(.timestamp > (now - 3600) and (.event_type | contains("error") or contains("failed")))' logs/audit.jsonl

# Count executions by status
jq -r '.event_type' logs/audit.jsonl | grep -E "(SUCCESS|FAILED|TIMEOUT)" | sort | uniq -c

# Track mutation approvals
jq 'select(.event_type == "mutation_approved")' logs/audit.jsonl
```

---

**Document Version**: 1.0  
**Last Updated**: 2025-08-11  
**Next Review**: 2025-09-11  
**Owner**: Platform Engineering Team