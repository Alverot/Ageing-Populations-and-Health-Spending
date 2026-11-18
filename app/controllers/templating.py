"""The Jinja2 templates shared by the controllers.

Jinja2Templates turns on autoescaping for .html files, so a value such as
<script> is printed as text, not run (protection against XSS).
"""

from pathlib import Path

from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory=Path(__file__).resolve().parents[1] / "templates")
