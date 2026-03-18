#!/bin/bash
SCRIPT_DIR="$HOME/stock-analyst-agent"
mkdir -p "$SCRIPT_DIR/logs"
crontab -l 2>/dev/null | grep -v "stock-analyst-agent" | crontab -
(crontab -l 2>/dev/null; echo "30 8 * * 1-5 cd $SCRIPT_DIR && /usr/bin/python3 $SCRIPT_DIR/agent.py >> $SCRIPT_DIR/logs/agent.log 2>&1") | crontab -
echo "Scheduled 8:30 AM Monday-Friday"
crontab -l | grep stock-analyst
