from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from markdown import markdown

app = FastAPI(title="Business Metrics Analyzer")

ANSWERS_FILE = Path(__file__).resolve().parents[2] / "docs" / "control_questions.md"

MENU = """
<nav>
    <a href="/">Главная</a> ·
    <a href="/docs">API</a> ·
    <a href="/answers">Ответы на вопросы</a>
</nav>
"""


def render_page(title: str, content: str) -> str:
    return f"""<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{title}</title>
</head>
<body style="max-width: 860px; margin: 32px auto; padding: 0 16px;
             font-family: system-ui, sans-serif; line-height: 1.6;">
    {MENU}
    <main>{content}</main>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return render_page("Главная", "<h1>Business Metrics Analyzer</h1>")


@app.get("/answers", response_class=HTMLResponse)
def answers():
    source = ANSWERS_FILE.read_text(encoding="utf-8")
    content = markdown(source, extensions=["tables"])
    return render_page("Ответы на вопросы", content)
