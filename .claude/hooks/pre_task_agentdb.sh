#!/bin/bash
# Pre-task AgentDB Hook
# Retrieves learned strategies before task execution

set -euo pipefail

# Parse arguments
TASK_DESC="${1:-}"
DOMAIN="${2:-general}"

# Validate inputs
if [ -z "$TASK_DESC" ]; then
    echo "Error: Task description required" >&2
    exit 1
fi

# Log execution
echo "[AgentDB Pre-Task] Retrieving strategy for: $TASK_DESC" >&2

# Call Python bridge
cd /home/cabdru/tvwidget/.claude/hooks

python3 <<'PYTHON_SCRIPT'
import sys
import json
from agentdb_bridge import AgentDBBridge

try:
    bridge = AgentDBBridge()

    import os
    task_desc = os.environ.get('TASK_DESC', '')
    domain = os.environ.get('DOMAIN', 'general')

    strategy = bridge.pre_task_retrieve(
        task_desc=task_desc,
        domain=domain,
        k=5
    )

    if strategy:
        result = {
            "strategy": strategy.strategy,
            "confidence": strategy.confidence,
            "examples": strategy.examples,
            "patterns": strategy.patterns,
            "causal_insights": strategy.causal_insights
        }
        print(json.dumps(result))
    else:
        print(json.dumps({"strategy": None}))

    sys.exit(0)

except Exception as e:
    print(json.dumps({"error": str(e)}), file=sys.stderr)
    sys.exit(0)
PYTHON_SCRIPT

exit 0
