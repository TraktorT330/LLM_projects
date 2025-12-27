import logging
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from config import BotConfig


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)




class TelegramBot:
    """Main Telegram bot class."""


    def __init__(self, config: BotConfig):
        """Initialize the bot with configuration."""
        self.config = config
        self.bot = Bot(token=config.telegram_bot_token)
        self.dp = Dispatcher()


        self._register_handlers()


    def _register_handlers(self) -> None:
        """Register all bot handlers."""
        self.dp.message.register(self.start_handler, CommandStart())
        self.dp.message.register(self.default_handler)


    async def start_handler(self, message: Message) -> None:
        """Обработка /start: отправляет приветствие на русском."""
        await message.answer("Привет! Я готов принять сообщения.")


    async def default_handler(self, message: Message) -> None:
        """Обрабатывает любые другие сообщения и команды."""
        text = message.text or ""
        await message.answer(f"Сообщение получено ({text})")


    async def start_polling(self) -> None:
        """Start the bot polling."""
        logger.info("Starting bot...")
        try:
            await self.dp.start_polling(self.bot)
        except Exception as e:
            logger.error("Error starting bot: %s", e)
            raise


    async def stop(self) -> None:
        """Stop the bot."""
        await self.bot.session.close()
