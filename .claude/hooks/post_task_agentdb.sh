#!/bin/bash
# Post-task AgentDB Hook
# Stores task trajectories and updates confidence scores

set -euo pipefail

# Parse arguments
TASK_ID="${1:-}"
OUTCOME="${2:-success}"

# Validate inputs
if [ -z "$TASK_ID" ]; then
    echo "Error: Task ID required" >&2
    exit 1
fi

# Log execution
echo "[AgentDB Post-Task] Storing trajectory for task: $TASK_ID" >&2

# Call Python bridge
cd /home/cabdru/tvwidget/.claude/hooks

export TASK_ID OUTCOME

python3 << 'PYTHON_SCRIPT'
import sys
import json
import os
from agentdb_bridge import AgentDBBridge

try:
    bridge = AgentDBBridge()

    task_id = os.environ.get('TASK_ID', '')
    outcome = os.environ.get('OUTCOME', 'success')

    # Build trajectory from task
    trajectory = {
        "description": f"Task {task_id}",
        "domain": "general",
        "steps": [],
        "strategy": "default"
    }

    metrics = {
        "duration_ms": 1000,
        "tokens_used": 100,
        "quality_score": 0.8
    }

    result = bridge.post_task_store(
        task_id=task_id,
        trajectory=trajectory,
        outcome=outcome,
        metrics=metrics
    )

    output = {
        "episode_id": result.episode_id,
        "confidence_delta": result.confidence_delta,
        "affected_patterns": result.affected_patterns
    }

    print(json.dumps(output))
    sys.exit(0)

except Exception as e:
    print(json.dumps({"error": str(e)}), file=sys.stderr)
    sys.exit(1)
PYTHON_SCRIPT

exit $?
