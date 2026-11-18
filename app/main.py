"""Application entry point: uvicorn app.main:app --reload

Layers (server-side rendering, dependencies point one way only):
- presentation: app/controllers (FastAPI routes) and app/templates (Jinja2)
- service: app/services (paging rules, ETL jobs)
- data access: app/repositories (SQLAlchemy queries)
"""

import logging

from fastapi import FastAPI

from app.controllers import etl_controller, observation_controller

TITLE = "Ageing Populations and Health Spending"


def create_app() -> FastAPI:
    # No JSON API in this lab, so no OpenAPI schema or /docs pages either.
    app = FastAPI(title=TITLE, openapi_url=None, docs_url=None, redoc_url=None)
    app.include_router(observation_controller.router)
    app.include_router(etl_controller.router)
    return app


# Shows the cleaning log lines of the ETL buttons in the uvicorn terminal.
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

app = create_app()
