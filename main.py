"""Backward-compatible launcher. The complete application is in app.py."""
from app import app

if __name__ == "__main__":
    app.run(debug=True)
