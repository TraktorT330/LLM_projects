from typing import Set


from config import BotConfig




class AuthorizationService:
    """Service class for handling user authorization."""


    def __init__(self, config: BotConfig):
        """Initialize authorization service with configuration."""
        self.config = config
        self.authorized_users: Set[int] = set()


    def is_user_authorized(self, user_id: int) -> bool:
        """Check if user is already authorized."""
        return user_id in self.authorized_users


    def authorize_user(self, user_id: int) -> None:
        """Authorize a user."""
        self.authorized_users.add(user_id)


    def deauthorize_user(self, user_id: int) -> None:
        """Remove user authorization."""
        self.authorized_users.discard(user_id)


    def is_phone_authorized(self, phone: str) -> bool:
        """Check if phone number is in the authorized list."""
        return self.config.is_phone_authorized(phone)


    def get_authorization_message(self) -> str:
        """Get message for unauthorized users."""
        return (
            "*🔐 Авторизация требуется*\n\n"
            "Для использования бота необходимо авторизоваться.\n"
            "Пожалуйста, поделитесь своим номером телефона, нажав кнопку ниже."
        )


    def get_success_message(self) -> str:
        """Get success message after authorization."""
        return "*✅ Авторизация успешна!*\n\nТеперь вы можете задавать вопросы боту."


    def get_failure_message(self) -> str:
        """Get failure message for unauthorized phone."""
        return (
            "*❌ Доступ запрещен*\n\n"
            "Ваш номер телефона не авторизован для использования бота.\n"
            "Обратитесь к администратору для получения доступа."
        )
