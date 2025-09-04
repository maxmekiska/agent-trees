"""
Entry point for running agent_trees as a module with FastAPI server.
Usage:
    python -m agent_trees
or
    uvicorn agent_trees.__main__:app --reload --host 0.0.0.0 --port 8000
"""

from agent_trees.endpoints import app

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
