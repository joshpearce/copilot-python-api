#!/usr/bin/env python3
"""
Wrapper script to run the Copilot API with proper Python path.
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Now import and run the CLI
from cli import app

if __name__ == "__main__":
    app()