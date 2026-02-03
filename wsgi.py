"""
WSGI entry point for PythonAnywhere (and other WSGI servers).
The server looks for a callable named "application".
"""
from app import app

application = app
