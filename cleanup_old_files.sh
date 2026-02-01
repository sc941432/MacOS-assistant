#!/bin/bash
# Cleanup script to remove old flat structure files
# These have been moved to macdoctor/core/ and macdoctor/features/diagnosis/

echo "Cleaning up old flat structure files..."

cd "$(dirname "$0")"

# Remove old files that have been moved to new structure
rm -f macdoctor/config.py
rm -f macdoctor/models.py
rm -f macdoctor/collector.py
rm -f macdoctor/compressor.py
rm -f macdoctor/orchestrator.py
rm -f macdoctor/llm_service.py
rm -f macdoctor/incident_store.py
rm -f macdoctor/executor.py
rm -f macdoctor/safety.py

# Remove empty cli/commands directory if it exists
rmdir macdoctor/cli/commands 2>/dev/null || true
rmdir macdoctor/cli 2>/dev/null || true

echo "Cleanup complete!"
echo ""
echo "New structure:"
echo "  - Core utilities: macdoctor/core/"
echo "  - Diagnosis feature: macdoctor/features/diagnosis/"
echo "  - Main CLI: macdoctor/cli.py"

