import os
from typing import List


from dotenv import load_dotenv
from pydantic import BaseModel, Field




class BotConfig(BaseModel):
    """Configuration model for the Telegram bot."""


    model_config = {"protected_namespaces": ()}


    telegram_bot_token: str = Field(..., description="Telegram bot token")
    api_key: str = Field(..., description="LLM API key")
    api_url: str = Field(..., description="LLM API URL")
    model_name: str = Field(..., description="LLM model name")
    authorized_phones: List[str] = Field(
        ..., description="List of authorized phone numbers"
    )


    @classmethod
    def load_from_env(cls, env_file: str = ".env") -> "BotConfig":
        """Load configuration from environment file."""
        load_dotenv(env_file)


        # Parse authorized phones from comma-separated string
        authorized_phones_str = os.getenv("AUTHORIZED_PHONES", "")
        authorized_phones = [
            phone.strip() for phone in authorized_phones_str.split(",") if phone.strip()
        ]


        return cls(
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            api_key=os.getenv("API_KEY", ""),
            api_url=os.getenv("API_URL", ""),
            model_name=os.getenv("MODEL_NAME", ""),
            authorized_phones=authorized_phones,
        )


    def is_phone_authorized(self, phone: str) -> bool:
        """Check if a phone number is authorized."""
        return phone in self.authorized_phones
