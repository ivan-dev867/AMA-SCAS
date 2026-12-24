"""Backward-compatible launcher. Admin and student routes are in app.py."""
from app import app

if __name__ == "__main__":
    app.run(debug=True)
