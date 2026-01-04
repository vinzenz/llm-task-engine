#!/bin/bash
# quickstart.sh - Get started with bootstrapping the LLM Task Engine
set -e

echo "🚀 LLM Task Execution Engine - Bootstrap Quickstart"
echo "=================================================="
echo ""

# Check for Claude CLI
if ! command -v claude &> /dev/null; then
    echo "❌ Claude CLI not found."
    echo "   Install with: npm install -g @anthropic-ai/claude-cli"
    echo "   Then run: claude login"
    exit 1
fi
echo "✅ Claude CLI found"

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found."
    exit 1
fi
echo "✅ Python 3 found"

# Check Python version
PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "   Python version: $PYTHON_VERSION"

# Check for required Python packages
echo ""
echo "📦 Checking Python packages..."
pip install pyyaml --quiet 2>/dev/null || true
echo "✅ PyYAML installed"

# Create results directory
mkdir -p results
echo "✅ Results directory created"

# List available tasks
echo ""
echo "📋 Available Bootstrap Tasks:"
echo "-----------------------------"
python3 scripts/bootstrap.py --list

echo ""
echo "🎯 Ready to bootstrap!"
echo ""
echo "Usage:"
echo "  python3 scripts/bootstrap.py tasks/001-project-structure.yaml  # Run first task"
echo "  python3 scripts/bootstrap.py --all                              # Run all tasks"
echo ""
echo "Tips:"
echo "  - Run tasks in order (001, 002, 003, ...)"
echo "  - You'll be asked to validate each task output"
echo "  - Press 'r' to retry a task if output is wrong"
echo "  - Press 's' to skip a task"
echo "  - Press 'q' to quit"
echo ""
echo "Let's go! 🎉"
