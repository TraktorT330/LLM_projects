
import html
import json
from typing import Any, Dict, List, Optional

class ResponseFormatter:
    """Formats structured CV data into Telegram-compatible HTML."""

    @staticmethod
    def _join_items(items: Optional[List[str]]) -> str:
        if not items:
            return "—"
        safe_items = [html.escape(s) for s in items if s]
        if not safe_items:
            return "—"
        return "\n".join([f"• {item}" for item in safe_items])

    @staticmethod
    def _escape_or_dash(value: Optional[str]) -> str:
        return html.escape(value) if value else "—"

    def format_structured(self, data: Dict[str, Any]) -> str:
        full_name = self._escape_or_dash(data.get("full_name"))
        seniority = self._escape_or_dash(data.get("seniority_level"))

        positions = self._join_items(data.get("positions"))
        projects = self._join_items(data.get("projects"))
        industries = self._join_items(data.get("industries_with_experience"))
        employers = self._join_items(data.get("previous_employers"))
        technologies = self._join_items(data.get("technologies"))
        soft_skills = self._join_items(data.get("soft_skills"))

        exp_years = data.get("total_experience_years")
        if isinstance(exp_years, (int, float)):
            exp_str = f"{exp_years:.1f} года"
        else:
            exp_str = "—"

        parts: List[str] = []
        parts.append(f"<b>Имя:</b> {full_name}")
        parts.append(f"\n<b>Уровень:</b> {seniority}")
        parts.append(f"\n<b>Общий опыт (лет):</b> {html.escape(str(exp_str))}")

        parts.append("\n<b>Желаемые позиции:</b>")
        parts.append(html.escape(positions) if positions == "—" else positions)

        parts.append("\n<b>Опыт работы в отраслях:</b>")
        parts.append(html.escape(industries) if industries == "—" else industries)

        parts.append("\n<b>Работодатели:</b>")
        parts.append(html.escape(employers) if employers == "—" else employers)

        parts.append("\n<b>Технологии:</b>")
        parts.append(html.escape(technologies) if technologies == "—" else technologies)

        parts.append("\n<b>Soft skills:</b>")
        parts.append(html.escape(soft_skills) if soft_skills == "—" else soft_skills)

        parts.append("\n<b>Проекты:</b>")
        parts.append(html.escape(projects) if projects == "—" else projects)

        structured_html = "\n".join(parts)
        return structured_html

    def build_pretty_json(self, data: Dict[str, Any]) -> str:
        return json.dumps(data, ensure_ascii=False, indent=2)