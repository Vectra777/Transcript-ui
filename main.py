import ui.interface as ui
import sys

if __name__ == "__main__":
    app = ui.MyApplication()
    exit_status = app.run(sys.argv)
    sys.exit(exit_status)
