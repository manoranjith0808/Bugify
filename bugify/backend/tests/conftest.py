"""Configure pytest to use isolated mongomock storage before app imports."""

import os


os.environ["MONGODB_URI"] = "mongomock://"
os.environ["LLM_PROVIDER"] = "gemini"
os.environ.setdefault("JWT_SECRET", "pytest-only-secret")
