import asyncio
import logging
import sys


from bot import TelegramBot
from config import BotConfig


# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)




async def main():
    """Main function to run the bot."""
    try:
        # Load configuration
        logger.info("Loading configuration...")
        config = BotConfig.load_from_env()


        # Validate configuration
        if not config.telegram_bot_token:
            logger.error("TELEGRAM_BOT_TOKEN is not set in environment variables")
            sys.exit(1)


        if not config.api_key:
            logger.error("API_KEY is not set in environment variables")
            sys.exit(1)


        if not config.authorized_phones:
            logger.error("AUTHORIZED_PHONES is not set in environment variables")
            sys.exit(1)


        logger.info("Configuration loaded successfully")
        logger.info(f"Authorized phones: {config.authorized_phones}")


        # Initialize and start bot
        logger.info("Initializing bot...")
        bot = TelegramBot(config)


        logger.info("Bot initialized successfully. Starting polling...")
        await bot.start_polling()


    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)




if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application terminated by user")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        sys.exit(1)
