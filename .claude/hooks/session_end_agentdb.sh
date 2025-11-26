#!/bin/bash
# Session-end AgentDB Hook
# Consolidates memories and triggers RL training

set -euo pipefail

# Parse arguments
SESSION_ID="${1:-default}"

# Log execution
echo "[AgentDB Session-End] Consolidating session: $SESSION_ID" >&2

# Call Python bridge
cd /home/cabdru/tvwidget/.claude/hooks

export SESSION_ID

python3 <<'PYTHON_SCRIPT'
import sys
import json
import os
from agentdb_bridge import AgentDBBridge

try:
    bridge = AgentDBBridge()

    session_id = os.environ.get('SESSION_ID', 'default')

    report = bridge.session_end_consolidate(session_id=session_id)

    print(json.dumps(report, indent=2))

    # Save metrics
    bridge.metrics.save_metrics()

    sys.exit(0)

except Exception as e:
    print(json.dumps({"error": str(e)}), file=sys.stderr)
    sys.exit(0)
PYTHON_SCRIPT

exit 0
