import os
import re
from datetime import datetime

from jinja2 import Environment, FileSystemLoader, select_autoescape


class TemplateRenderer:
    """Handles Jinja2 HTML rendering and plain-text conversion for notifications."""

    def __init__(self, templates_dir: str | None = None):
        template_path = templates_dir or os.path.join(
            os.path.dirname(__file__), "templates"
        )
        self._env = Environment(
            loader=FileSystemLoader(template_path),
            autoescape=select_autoescape(["html"]),
        )

    import typing

    def render_template(self, template_name: str, **context: typing.Any) -> str:
        """Render a Jinja2 HTML template with the given context."""
        template = self._env.get_template(template_name)
        if "now" not in context:
            context["now"] = datetime.now()
        return template.render(**context)

    @staticmethod
    def html_to_plain_text(html: str) -> str:
        """Convert HTML string to clean plain text for MIME text/plain alternative fallback."""
        text = html
        # Convert break lines and paragraph tags to newlines
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</p>", "\n\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</div>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</li>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</tr>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<th[^>]*>", "  ", text, flags=re.IGNORECASE)
        text = re.sub(r"<td[^>]*>", "  ", text, flags=re.IGNORECASE)

        # Convert links format: <a href="url">text</a> -> text (url)
        text = re.sub(
            r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
            r"\2 (\1)",
            text,
            flags=re.DOTALL | re.IGNORECASE,
        )

        # Strip remaining HTML tags
        text = re.sub(r"<[^>]+>", "", text)

        # Decode HTML entities
        text = (
            text.replace("&nbsp;", " ")
            .replace("&amp;", "&")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
        )

        # Clean up whitespace
        lines = [line.strip() for line in text.splitlines()]
        text = "\n".join(line for line in lines if line)
        return text
