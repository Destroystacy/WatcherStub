# CUA - Computer Use Automation

CUA is a comprehensive computer automation framework that enables you to automate GUI interactions and computer tasks through a robust execution engine with skills-based architecture.

## Features

- **Skills-based architecture**: Modular skills for different automation tasks
- **Sandbox mode**: Safe testing environment that simulates actions without real system interaction
- **Retry logic**: Exponential backoff with configurable retry limits
- **Comprehensive logging**: JSONL logs with step-by-step execution details
- **Screenshot capture**: Automatic screenshot capture before each action
- **Cross-platform support**: Works on Windows, macOS, and Linux
- **API integration**: RESTful API for triggering and monitoring workflows

## Available Skills

### Core Skills
- **open_app**: Opens applications by name using OS-specific methods
- **type_text**: Types text with optional key combinations and delays
- **save_file**: Saves content to files or triggers Save As dialogs
- **browser_open_url**: Opens URLs in web browsers with various options
- **download_file**: Downloads files from URLs with progress tracking

## Quick Start

### 1. Create a Workflow
Create a JSON file with your automation actions:

```json
[
  {
    "skill": "open_app",
    "params": {
      "name": "Notepad",
      "wait_time": 1.0
    }
  },
  {
    "skill": "type_text",
    "params": {
      "text": "Hello from CUA!",
      "enter": true
    }
  },
  {
    "skill": "save_file",
    "params": {
      "path": "output.txt",
      "contents": "Automation completed successfully!"
    }
  }
]
```

### 2. Run via Command Line
```bash
# Sandbox mode (safe simulation)
python cua/execution_engine.py --actions workflow.json --sandbox 1

# Real mode (actual system interaction)
python cua/execution_engine.py --actions workflow.json --sandbox 0
```

### 3. Run via API
```bash
# Run predefined workflow
curl -X POST http://localhost:5000/api/cua/run/sample_workflow \
  -H "Content-Type: application/json" \
  -d '{"sandbox": true}'

# Run custom workflow
curl -X POST http://localhost:5000/api/cua/run \
  -H "Content-Type: application/json" \
  -d '{
    "sandbox": true,
    "actions": [
      {"skill": "open_app", "params": {"name": "Calculator"}},
      {"skill": "type_text", "params": {"text": "2+2", "enter": true}}
    ]
  }'
```

## API Endpoints

### Workflow Management
- `GET /api/cua/workflows` - List available predefined workflows
- `POST /api/cua/run` - Execute custom workflow from JSON
- `POST /api/cua/run/{workflow_name}` - Execute predefined workflow

### Monitoring
- `GET /api/cua/status` - Get CUA system status
- `GET /api/cua/runs` - Get recent execution history
- `GET /api/cua/runs/{run_id}` - Get detailed run information
- `GET /api/cua/skills` - List available skills

## Configuration

### Sandbox Mode
- **Enabled** (default): All actions are simulated safely
- **Disabled**: Actions interact with the real system

### Environment Variables
- `CUA_SANDBOX=1` - Enable sandbox mode globally
- `PYTHONPATH=.` - Ensure module imports work correctly

## File Structure

```
cua/
├── execution_engine.py    # Main execution engine
├── api_integration.py     # API endpoints
├── skill_registry.json    # Skill mappings
├── skills/               # Individual skill modules
│   ├── open_app.py
│   ├── type_text.py
│   ├── save_file.py
│   ├── browser_open_url.py
│   └── download_file.py
├── examples/             # Example workflows
│   ├── sample_workflow.json
│   └── vendor_costing_sheet.json
└── logs/                 # Execution logs
    ├── runs/             # JSONL execution logs
    └── screenshots/      # Screenshot captures
```

## Logs and Monitoring

### Execution Logs
Each workflow execution creates a JSONL log file in `cua/logs/runs/` with:
- Step-by-step execution details
- Timing information
- Success/failure status
- Error messages and stack traces
- Screenshot paths

### Screenshots
Before each action, a screenshot is captured (when available) and saved to `cua/logs/screenshots/`.

## Error Handling

CUA implements robust error handling with:
- **Retry logic**: Exponential backoff with configurable attempts
- **Graceful degradation**: Falls back to alternative methods when primary approaches fail
- **Detailed logging**: Comprehensive error information for debugging
- **Safe defaults**: Sandbox mode prevents unintended system changes

## Examples

### Business Workflow: Vendor Costing Sheet
```json
[
  {"skill": "open_app", "params": {"name": "Excel"}},
  {"skill": "type_text", "params": {"text": "Vendor Costing Sheet"}},
  {"skill": "save_file", "params": {
    "path": "vendor_costs.csv",
    "contents": "Item,Cost,Vendor\nWidget,$10,Acme Corp"
  }},
  {"skill": "browser_open_url", "params": {"url": "https://slack.com"}},
  {"skill": "type_text", "params": {"text": "Costing sheet ready for review ✓"}}
]
```

### Data Collection Workflow
```json
[
  {"skill": "browser_open_url", "params": {"url": "https://api.example.com/data"}},
  {"skill": "download_file", "params": {
    "url": "https://api.example.com/export.csv",
    "dest_dir": "downloads"
  }},
  {"skill": "save_file", "params": {
    "path": "processed_data.txt",
    "contents": "Data collection completed"
  }}
]
```

## Integration with Orchestration System

CUA integrates seamlessly with the main orchestration platform:
- **API endpoints** available at `/api/cua/*`
- **Dashboard monitoring** for workflow execution
- **Audit logging** integration with compliance systems
- **Status monitoring** alongside other orchestration components

## Safety Features

### Sandbox Mode Benefits
- ✅ Safe testing of automation workflows
- ✅ No risk of unintended system changes
- ✅ Realistic timing and behavior simulation
- ✅ Full logging without side effects

### Production Mode Safeguards
- 🔒 Configurable timeout limits
- 🔒 Retry limits to prevent infinite loops
- 🔒 Screenshot evidence of actions
- 🔒 Comprehensive audit trails

CUA provides enterprise-grade computer automation capabilities while maintaining safety, observability, and ease of use.