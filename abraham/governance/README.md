# Abraham Governance

Enterprise-grade compliance, attestation, and governance framework with multi-signature workflows.

## Architecture

### Governance Components
- **Rulesets**: GitHub repository protection rules and policies
- **Attestation**: Cryptographic signing of all audit records
- **Incident Playbooks**: Structured response procedures
- **Compliance Logging**: Comprehensive audit trails

### Key Features

#### Multi-Signature Workflows
- M-of-N approval requirements for critical operations
- Cryptographic signing with HMAC-SHA256
- Dual-approval rollback safety
- Stakeholder management and approval tracking

#### Compliance Framework
- SOC 2 Type II compliance ready
- GDPR data protection compliance
- Industry-specific regulation support
- Automated compliance reporting

## Quick Start

```bash
# Initialize governance framework
python governance/setup.py

# Run compliance check
python governance/compliance_check.py

# Generate audit report
python governance/audit_report.py --period=monthly
```

## Rulesets Configuration

```yaml
# .github/settings.yml
repository:
  private: true
  default_branch: main
  allow_merge_commit: false
  allow_squash_merge: true
  allow_rebase_merge: false

branches:
  - name: main
    protection:
      required_status_checks:
        strict: true
        contexts:
          - ci/test
          - ci/security-scan
          - ci/compliance-check
      enforce_admins: true
      required_pull_request_reviews:
        required_approving_review_count: 2
        dismiss_stale_reviews: true
        require_code_owner_reviews: true
```

## Attestation System

```python
from governance.attestation import AttestationManager

# Create signed audit record
attestation = AttestationManager()
record = {
    "action": "deployment",
    "user": "john.doe",
    "timestamp": "2025-01-01T00:00:00Z",
    "environment": "production"
}

# Sign with HMAC-SHA256
signed_record = attestation.sign(record)
```

## Incident Playbooks

### Rollback Procedure
1. **Immediate Response**
   - Stop affected services
   - Assess impact scope
   - Notify stakeholders

2. **Rollback Execution**
   - Validate rollback target
   - Execute phased rollback
   - Monitor system health

3. **Post-Incident**
   - Document lessons learned
   - Update procedures
   - Conduct retrospective

### Security Incident
1. **Detection and Assessment**
2. **Containment and Eradication** 
3. **Recovery and Lessons Learned**

## Compliance Reporting

```python
from governance.compliance import ComplianceReporter

# Generate monthly compliance report
reporter = ComplianceReporter()
report = reporter.generate_monthly_report()

# Export for audit
reporter.export_audit_trail(format="csv", period="Q1-2025")
```

## Integration with Abraham

```python
from governance.framework import GovernanceFramework
from core.orchestrator import AgentOrchestrator

class GovernedOrchestrator(AgentOrchestrator):
    def __init__(self, config, logger):
        super().__init__(config, logger)
        self.governance = GovernanceFramework(config)
        
    async def execute_with_governance(self, action):
        # Pre-execution compliance check
        if not await self.governance.validate_action(action):
            raise ComplianceError("Action violates governance policy")
            
        # Execute with audit logging
        result = await self.execute(action)
        
        # Post-execution attestation
        await self.governance.attest_execution(action, result)
        
        return result
```

## API Endpoints

- `GET /api/governance/policies` - List governance policies
- `POST /api/governance/approve` - Submit approval request
- `GET /api/governance/audit/{id}` - Retrieve audit record
- `POST /api/governance/attest` - Create attestation record