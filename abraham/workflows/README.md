# Abraham Workflows

LangGraph-based conditional routing and multi-agent workflows with vector search and RAG capabilities.

## Architecture

### LangGraph Integration
- **Conditional Routing**: Dynamic workflow routing based on context
- **Vector Search**: Semantic search with embeddings
- **RAG Workflows**: Retrieval-augmented generation pipelines
- **Multi-Agent Handoffs**: Coordinated agent collaboration

### Workflow Components

#### langgraph/
- `box-atlas-doc-agent/` - Document QA with Atlas Vector Search
- `multi-agent-mistral/` - Multi-agent workflows on AWS
- `cognito-rag-router/` - Conditional routing patterns
- `adapters/` - Vector DB and re-ranker integrations

## Quick Start

```bash
# Install dependencies
pip install langgraph langchain

# Run document agent
cd workflows/langgraph/box-atlas-doc-agent
python agent.py

# Start multi-agent workflow
cd ../multi-agent-mistral
python workflow.py
```

## Workflow Patterns

### Conditional Router
```python
from langgraph import Graph
from workflows.langgraph.cognito_rag_router import ConditionalRouter

# Create workflow with conditional routing
workflow = Graph()
router = ConditionalRouter()

workflow.add_node("classify", router.classify_intent)
workflow.add_node("search", router.vector_search)
workflow.add_node("generate", router.generate_response)

# Conditional edges based on classification
workflow.add_conditional_edges(
    "classify",
    router.route_decision,
    {
        "search": "search",
        "direct": "generate"
    }
)
```

### Multi-Agent Collaboration
```python
from workflows.langgraph.multi_agent_mistral import AgentWorkflow

# Initialize collaborative workflow
workflow = AgentWorkflow()

# Define agent roles
workflow.add_agent("researcher", ResearchAgent())
workflow.add_agent("analyst", AnalystAgent()) 
workflow.add_agent("writer", WriterAgent())

# Execute collaborative task
result = await workflow.execute({
    "task": "Analyze market trends",
    "agents": ["researcher", "analyst", "writer"]
})
```

## Integration with Abraham

```python
from workflows.langgraph import LangGraphWorkflowEngine
from core.orchestrator import AgentOrchestrator

class WorkflowOrchestrator(AgentOrchestrator):
    def __init__(self, config, logger):
        super().__init__(config, logger)
        self.workflow_engine = LangGraphWorkflowEngine(config)
        
    async def execute_workflow(self, workflow_type, data):
        return await self.workflow_engine.run(workflow_type, data)
```

## Configuration

```json
{
  "langgraph_config": {
    "vector_store": "pinecone",
    "embedding_model": "text-embedding-ada-002",
    "llm_provider": "openai",
    "max_iterations": 10,
    "conditional_routing": true
  }
}
```

## API Endpoints

- `POST /api/workflows/execute` - Execute workflow
- `GET /api/workflows/status/{id}` - Check workflow status
- `POST /api/workflows/route` - Conditional routing decision
- `GET /api/workflows/agents` - List available agents