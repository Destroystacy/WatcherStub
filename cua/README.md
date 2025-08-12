# Abraham CUA Direct Link Module

## Overview

The CUA (Computer User Agent) Direct Link module enables Abraham to directly control your laptop through browser-based remote control via your phone or any device. This creates a seamless bridge between Abraham's autonomous capabilities and your local machine.

## Architecture

```
abraham/
  cua/
    drivers/
      guac_driver.js        # Guacamole browser automation
      vnc_driver.js         # Direct VNC control
    recipes/
      notepad_demo.js       # Basic demo recipe
      base44_export.js      # PLM workflow automation
      file_operations.js    # File management tasks
    config/
      connection.env        # Remote connection settings
    bridges/
      discord_bridge.js     # Discord command integration
      slack_bridge.js       # Slack command integration
    logs/
      runs/                 # Execution logs
      screenshots/          # Visual evidence
```

## Features

- **Browser-Based Control**: Uses Playwright to control Guacamole/VNC sessions
- **Recipe System**: Modular automation scripts for specific tasks
- **Multi-Bridge Support**: Discord, Slack, CLI command interfaces
- **Visual Logging**: Screenshots and execution traces for audit
- **Safety Controls**: Allowlists, timeouts, and session management
- **PLM Integration**: Specialized recipes for Base44, ClickUp, Dropbox workflows

## Quick Start

1. Set up your remote access (Guacamole or VNC)
2. Configure connection settings in `config/connection.env`
3. Run a test recipe: `node recipes/notepad_demo.js`
4. Integrate with Abraham's command system

## Integration with Abraham

The CUA module integrates with Abraham's existing systems:
- **Registry**: Recipes are registered as agent capabilities
- **Evolution**: New recipes can be autonomously generated
- **Governance**: High-risk operations go through approval workflow
- **Performance**: Execution metrics tracked and optimized

## Safety & Security

- Local-only connections by default
- Credential encryption and secure storage
- Operation allowlists and timeouts
- Complete audit trails
- Human approval for destructive operations