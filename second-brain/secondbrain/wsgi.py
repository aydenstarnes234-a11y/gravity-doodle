"""Production entry point: gunicorn secondbrain.wsgi:app"""
import os

from .web import create_app

app = create_app(auto_seed=os.environ.get("SECOND_BRAIN_NO_SEED") != "1")
