# Abraham - Autonomous Orchestration Platform

A comprehensive autonomous orchestration system featuring agent coordination, system monitoring, and repository integration capabilities.

## Quick Start

```bash
# Clone and setup
git clone <repository-url>
cd abraham

# Install dependencies
pip install -r requirements.txt
npm install

# Start development server
python app.py

# Access interfaces
# Chat Interface: http://localhost:5000
# Operator Interface: http://localhost:5000/abraham-operator
# Evolution Dashboard: http://localhost:5000/evolution
```

## Architecture

### Core Components

- **Kernels**: Agentic cores using A2A communication with nested planning
- **Workflows**: LangGraph-based conditional routing and multi-agent workflows  
- **Dashboard**: Mobile-responsive React/Tailwind UI with theme tokenization
- **Governance**: CI-safe merge pipelines with dry-run validation
- **Bots**: ML-powered issue triage and peer review automation

### Integration Capabilities

- A2A (Agent-to-Agent) communication standard
- MCP (Model Context Protocol) compatibility
- Vector search and RAG workflows
- Conditional routing patterns
- Rollback preview and canary deployments

## Repository Structure

```
abraham/
├── kernels/           # Agentic cores and A2A orchestration
├── workflows/         # LangGraph multi-agent workflows
├── dashboard/         # Mobile-responsive UI components
├── .github/           # CI-safe merge pipelines
├── governance/        # Compliance and attestation
├── bots/              # Automated triage and review
└── integrations/      # External repository absorption
```

## Development

Each module can be run independently:

```bash
# Agentic kernel
cd kernels && python agentic-kernel/main.py

# Workflow engine  
cd workflows && python langgraph/runner.py

# Dashboard development
cd dashboard && npm run dev

# Run governance checks
.github/workflows/safe-settings-dryrun.yml
```

## Features

- 🧠 **Autonomous Evolution**: Self-improving system with multi-agent validation
- 🤝 **A2A Communication**: Agent-to-agent orchestration with capability discovery
- 📱 **Mobile-First UI**: Responsive dashboard with gesture support and dark theming
- 🔒 **Enterprise Security**: Cryptographic attestation and compliance logging
- 🚀 **CI-Safe Deployment**: Dry-run validation with rollback capabilities
- 🤖 **Intelligent Triage**: ML-powered issue classification and routing

## License

MIT License - See LICENSE file for details