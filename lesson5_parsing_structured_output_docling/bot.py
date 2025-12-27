
import html
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup

from auth_service import AuthorizationService
from config import BotConfig
from document_parser import DocumentParser
from llm_service import LLMService
from response_formatter import ResponseFormatter
from telegram_utils import split_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BotStates(StatesGroup):
    """Bot states for FSM."""

    waiting_for_question = State()

class TelegramBot:
    """Main Telegram bot class."""

    def __init__(self, config: BotConfig):
        """Initialize the bot with configuration."""
        self.config = config
        self.bot = Bot(token=config.telegram_bot_token)
        self.dp = Dispatcher()
        self.auth_service = AuthorizationService(config)
        self.llm_service = LLMService(config)
        self.parser = DocumentParser()
        self.formatter = ResponseFormatter()

        self._register_handlers()

    def _register_handlers(self) -> None:
        """Register all bot handlers."""
        self.dp.message.register(self.start_handler, CommandStart())
        self.dp.message.register(self.help_handler, Command("help"))
        self.dp.message.register(
            self.contact_handler, lambda message: message.contact is not None
        )
        self.dp.message.register(
            self.document_handler, lambda message: message.document is not None
        )
        self.dp.message.register(self.message_handler, BotStates.waiting_for_question)
        self.dp.message.register(self.default_handler)

    async def start_handler(self, message: Message, state: FSMContext) -> None:
        """Handle /start command."""
        user_id = message.from_user.id

        if self.auth_service.is_user_authorized(user_id):
            await message.answer(
                "🤖 Добро пожаловать!\n\n"
                "Вы уже авторизованы. Можете задавать вопросы боту."
            )
            await state.set_state(BotStates.waiting_for_question)
        else:
            await message.answer(
                self.auth_service.get_authorization_message(),
                reply_markup=self._get_phone_keyboard(),
                parse_mode="Markdown",
            )

    async def help_handler(self, message: Message) -> None:
        """Handle /help command."""
        help_text = (
            "🤖 Помощь по боту\n\n"
            "• /start - Начать работу с ботом\n"
            "• /help - Показать это сообщение\n\n"
            "После авторизации вы можете задавать любые вопросы боту."
        )
        await message.answer(help_text)

    async def contact_handler(self, message: Message, state: FSMContext) -> None:
        """Handle contact sharing (phone number)."""
        user_id = message.from_user.id
        contact = message.contact

        if not contact.phone_number:
            await message.answer("❌ Не удалось получить номер телефона.")
            return

        phone = contact.phone_number

        if self.auth_service.is_phone_authorized(phone):
            self.auth_service.authorize_user(user_id)
            await message.answer(
                self.auth_service.get_success_message(),
                parse_mode="Markdown",
            )
            await state.set_state(BotStates.waiting_for_question)
        else:
            await message.answer(
                self.auth_service.get_failure_message(),
                reply_markup=self._get_phone_keyboard(),
                parse_mode="Markdown",
            )

    async def message_handler(self, message: Message, state: FSMContext) -> None:
        """Handle user questions."""
        user_id = message.from_user.id

        if not self.auth_service.is_user_authorized(user_id):
            await message.answer(
                self.auth_service.get_authorization_message(),
                reply_markup=self._get_phone_keyboard(),
                parse_mode="Markdown",
            )
            return

        await message.answer("Отправьте CV в формате PDF или docx для анализа")

    async def document_handler(self, message: Message, state: FSMContext) -> None:
        """Handle incoming documents (PDF/DOCX) as CVs."""
        user_id = message.from_user.id

        if not self.auth_service.is_user_authorized(user_id):
            await message.answer(
                self.auth_service.get_authorization_message(),
                reply_markup=self._get_phone_keyboard(),
                parse_mode="Markdown",
            )
            return

        document = message.document
        if not document:
            await message.answer("❌ Не удалось получить файл. Попробуйте снова.")
            return

        file_name = document.file_name or "document"
        mime_type = document.mime_type or ""

        try:
            await self.bot.send_chat_action(message.chat.id, "typing")
            tg_file = await self.bot.get_file(document.file_id)
            file_stream = await self.bot.download_file(tg_file.file_path)
            file_bytes = file_stream.read()

            try:
                cv_text = self.parser.extract_text(file_name, mime_type, file_bytes)
            except ValueError:
                await message.answer(
                    "⚠️ Поддерживаются только файлы PDF или DOCX. Пожалуйста, отправьте резюме в одном из этих форматов."
                )
                return

            if not cv_text.strip():
                await message.answer(
                    "❌ Не удалось извлечь текст из файла. Убедитесь, что файл не защищён."
                )
                return

            result = await self.llm_service.analyze_cv_text(cv_text)

            if not result:
                await message.answer(
                    "❌ Не удалось проанализировать резюме. Попробуйте позже."
                )
                return

            structured = self.formatter.format_structured(result)
            for chunk in split_text(structured):
                await message.answer(chunk, parse_mode="HTML")

            pretty_json = self.formatter.build_pretty_json(result)
            for chunk in split_text(pretty_json):
                await message.answer(
                    f"<pre>{html.escape(chunk)}</pre>", parse_mode="HTML"
                )
        except Exception as e:
            logger.error("Error handling document: %s", e)
            await message.answer(
                "❌ Произошла ошибка при обработке файла. Попробуйте снова позже."
            )

    async def default_handler(self, message: Message, state: FSMContext) -> None:
        """Handle all other messages."""
        user_id = message.from_user.id


        if not self.auth_service.is_user_authorized(user_id):
            await message.answer(
                self.auth_service.get_authorization_message(),
                reply_markup=self._get_phone_keyboard(),
                parse_mode="Markdown",
            )
        else:
            await message.answer("Отправьте CV в формате PDF или docx для анализа")
            await state.set_state(BotStates.waiting_for_question)

    def _get_phone_keyboard(self) -> ReplyKeyboardMarkup:
        """Get keyboard for phone sharing."""
        keyboard = ReplyKeyboardMarkup(
            keyboard=[
                [
                    KeyboardButton(
                        text="📱 Поделиться номером телефона", request_contact=True
                    )
                ]
            ],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
        return keyboard

    async def start_polling(self) -> None:
        """Start the bot polling."""
        logger.info("Starting bot...")
        try:
            await self.dp.start_polling(self.bot)
        except Exception as e:
            logger.error(f"Error starting bot: {e}")
            raise

    async def stop(self) -> None:
        """Stop the bot."""
        await self.bot.session.close()