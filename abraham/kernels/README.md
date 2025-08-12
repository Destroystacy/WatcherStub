# Abraham Agentic Kernels

Modular agentic cores implementing A2A (Agent-to-Agent) communication with nested planning, capability discovery, and collaborative memory.

## Architecture

### A2A Communication Standard
- **Message Protocol**: Standardized agent-to-agent communication
- **Capability Discovery**: Dynamic agent capability registration and discovery
- **Nested Planning**: Hierarchical task decomposition and planning
- **Collaborative Memory**: Shared context and state management

### Integrated Components

#### agentic-kernel/
Forked from: `Qredence/Agentic-Kernel`
- Core A2A orchestration framework
- Multi-agent planning and coordination
- Plugin architecture for extensibility
- Chainlit-based real-time visualization

#### rs-graph-llm/
Reference from: `a-agmon/rs-graph-llm`
- Type-safe multi-agent workflows (Rust patterns)
- Graph-based agent orchestration
- Performance optimization patterns

## Quick Start

```bash
# Initialize kernel
cd kernels/agentic-kernel
python main.py

# Start A2A orchestrator
python orchestrator.py --mode=collaborative

# Launch visualization interface
chainlit run ui.py
```

## Integration with Abraham

```python
from kernels.agentic_kernel import A2AOrchestrator
from core.orchestrator import AgentOrchestrator

# Enhanced orchestrator with A2A capabilities
class EnhancedOrchestrator(AgentOrchestrator):
    def __init__(self, config, logger):
        super().__init__(config, logger)
        self.a2a = A2AOrchestrator(config)
        
    async def coordinate_agents(self, task):
        # Use A2A for agent coordination
        return await self.a2a.orchestrate(task)
```

## Configuration

```json
{
  "a2a_config": {
    "communication_protocol": "websocket",
    "discovery_port": 8001,
    "memory_backend": "redis",
    "planning_depth": 3
  }
}
```

## API Endpoints

- `POST /api/a2a/send` - Send message between agents
- `GET /api/a2a/discover` - Discover available agents
- `POST /api/a2a/plan` - Create nested task plan
- `GET /api/a2a/memory` - Access collaborative memory