
import logging
from datetime import date

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from config import BotConfig
from models import CVSchema
from prompts import CV_SYSTEM_PROMPT

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LLMService:
    """Service class for interacting with LLM models."""

    def __init__(self, config: BotConfig):
        """Initialize the LLM service with configuration."""
        self.config = config
        self.llm = self._initialize_llm()

    def _initialize_llm(self) -> ChatOpenAI:
        """Initialize the ChatOpenAI model."""
        return ChatOpenAI(
            api_key=self.config.api_key,
            base_url=self.config.api_url,
            model=self.config.model_name,
            temperature=0,
        )

    async def analyze_cv_text(self, cv_text: str) -> dict | None:
        """Analyze parsed CV text and return structured JSON as dict."""
        try:
            prompt = ChatPromptTemplate.from_messages(
                [("system", CV_SYSTEM_PROMPT), ("human", "{cv}")]
            )

            structured_llm = self.llm.with_structured_output(CVSchema)

            # Build input dict with both cv text and current date
            current_date_str = date.today().isoformat()
            chain = prompt | structured_llm

            result_model: CVSchema = await chain.ainvoke(
                {"cv": cv_text, "current_date": current_date_str}
            )
            return result_model.model_dump()
        except Exception as e:
            logger.error("Error analyzing CV text: %s", e)
            return None