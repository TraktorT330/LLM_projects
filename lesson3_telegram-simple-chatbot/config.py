import os


from dotenv import load_dotenv
from pydantic import BaseModel, Field




class BotConfig(BaseModel):
    """Configuration model for the simplified Telegram bot."""


    model_config = {"protected_namespaces": ()}


    telegram_bot_token: str = Field(..., description="Telegram bot token")


    @classmethod
    def load_from_env(cls, env_file: str = ".env") -> "BotConfig":
        """Load configuration from environment file."""
        load_dotenv(env_file)


        return cls(
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        )
