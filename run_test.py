#!/usr/bin/env python3
"""
Wrapper script to run the LinkedIn HTML scraper test with proper Python path.
This allows using `uv run run_test.py` instead of setting PYTHONPATH manually.
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Now import and run the test
if __name__ == "__main__":
    import asyncio
    from examples.test_linkedin_html_scraper import main
    
    asyncio.run(main())
