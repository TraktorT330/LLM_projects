from pydantic import BaseModel
class CVSchema(BaseModel):
    full_name: str | None
    positions: list[str]
    projects: list[str]
    total_experience_years: float | None
    industries_with_experience: list[str]
    previous_employers: list[str]
    technologies: list[str]
    seniority_level: str | None
    soft_skills: list[str]