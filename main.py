#!/usr/bin/env python3
"""Main entry point for transcript UI application."""

import sys

# Try new refactored structure first, fall back to old interface if needed
try:
    from ui.app import run
    
    if __name__ == "__main__":
        run()
except ImportError:
    # Fall back to old interface if new structure isn't available
    import ui.interface as ui
    
    if __name__ == "__main__":
        app = ui.MyApplication()
        exit_status = app.run(sys.argv)
        sys.exit(exit_status)
