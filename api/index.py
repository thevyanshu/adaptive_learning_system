"""Vercel Serverless Function entrypoint for FastAPI backend (V3.10)."""

from app.api.main import app

# Vercel serverless handler
handler = app
