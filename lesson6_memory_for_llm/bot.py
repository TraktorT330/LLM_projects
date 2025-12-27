import logging


from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup


from auth_service import AuthorizationService
from config import BotConfig
from llm_service import LLMService
from message_splitter import split_message, TELEGRAM_MESSAGE_LIMIT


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


        self._register_handlers()


    def _register_handlers(self) -> None:
        """Register all bot handlers."""
        self.dp.message.register(self.start_handler, CommandStart())
        self.dp.message.register(self.help_handler, Command("help"))
        self.dp.message.register(
            self.contact_handler, lambda message: message.contact is not None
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


        user_question = message.text
        if not user_question or len(user_question.strip()) == 0:
            await message.answer("❌ Пожалуйста, введите ваш вопрос.")
            return


        await self.bot.send_chat_action(message.chat.id, "typing")


        response = await self.llm_service.get_response(
            user_question, chat_id=message.chat.id
        )


        if response:
            try:
                # Split long messages to avoid Telegram's 4096 char limit
                chunks = split_message(response)
                for chunk in chunks:
                    try:
                        await message.answer(chunk, parse_mode="HTML")
                    except Exception:
                        await message.answer(chunk)
            except Exception as parse_error:
                logger.error("Error parsing response: %s", parse_error)
                await message.answer(response[:TELEGRAM_MESSAGE_LIMIT])
        else:
            logger.error("No response from LLM: %s", response)
            await message.answer(
                "❌ Извините, произошла ошибка при обработке вашего вопроса.\n"
                "Попробуйте еще раз или обратитесь к администратору."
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
            await message.answer("❓ Пожалуйста, задайте ваш вопрос текстом.")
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
