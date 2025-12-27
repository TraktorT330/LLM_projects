import asyncio
import logging
from collections import defaultdict, deque
from typing import Deque, Dict, List


import requests
import yaml
from dotenv import dotenv_values


from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.client.default import DefaultBotProperties


from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain.messages import HumanMessage, AIMessage




# -----------------------------
# Настройки логирования
# -----------------------------
logging.basicConfig(
   level=logging.INFO,
   format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)




# -----------------------------
# Загрузка конфигурации из .env
# -----------------------------
config = dotenv_values(".env")


try:
   TELEGRAM_BOT_TOKEN = config["TELEGRAM_BOT_TOKEN"]
   FOUNDATION_MODELS_API_KEY = config["FOUNDATION_MODELS_API_KEY"]
   KNOWLEDGE_BASE_ID = config["KNOWLEDGE_BASE_ID"]
   KNOWLEDGE_BASE_VERSION = config["KNOWLEDGE_BASE_VERSION"]
except KeyError as e:
   missing_key = str(e).strip("'")
   raise RuntimeError(
       f"В .env отсутствует обязательный ключ: {missing_key}. "
       f"Проверь файл .env."
   )




# -----------------------------
# Настройки LLM / Knowledge Base
# -----------------------------
MODEL_NAME = config["MODEL_NAME"]
SYSTEM_PROMPT_FILE_PATH = "./system_prompt.yml"


with open(SYSTEM_PROMPT_FILE_PATH, "r", encoding="utf-8") as file:
   system_prompt_data = yaml.safe_load(file)


ASSISTANT_SYSTEM_PROMPT = system_prompt_data["assistant_evolution_cloud_prompt"]




def formating_knowledge_base_result(kb_result: dict) -> str:
   """Форматирование ответа из базы знаний в удобный для чтения вид."""
   formated_kb_result = ""
   for i, el in enumerate(kb_result.get("results", [])):
       chunk_index = i + 1
       formated_kb_result += (
           f"\n\n---\nЧанк {chunk_index}:\n```\n{el.get('content', '')}\n```"
       )
   return formated_kb_result




def get_information_from_knowledge_base(query: str) -> str:
   """Получение информации из базы знаний Cloud.ru Evolution."""
   logger.info(f"Запрос в базу знаний: {query}")
   payload = {
       "query": query,
       "knowledge_base_version": KNOWLEDGE_BASE_VERSION,
       "retrieval_configuration": {
           "number_of_results": 5,
           "retrieval_type": "SEMANTIC",
       },
   }


   url = (
       f"https://{KNOWLEDGE_BASE_ID}."
       f"managed-rag.inference.cloud.ru/api/v2/retrieve"
   )


   try:
       resp = requests.post(url, json=payload, timeout=30)
   except requests.RequestException as exc:
       logger.exception("Ошибка при запросе к базе знаний: %s", exc)
       return "нет доступа к базе знаний"
   # дополнительное логирование
   if resp.status_code != 200:
       logger.error(
           "Knowledge Base API вернул код %s: %s",
           resp.status_code,
           resp.text,
       )
       return "нет доступа к базе знаний"


   try:
       kb_json = resp.json()
   except ValueError:
       logger.error("Не удалось распарсить JSON от базы знаний")
       return "нет доступа к базе знаний"


   return formating_knowledge_base_result(kb_json)




# -----------------------------
# Инициализация LLM и агента
# -----------------------------
llm = ChatOpenAI(
   api_key=FOUNDATION_MODELS_API_KEY,
   base_url="https://foundation-models.api.cloud.ru/v1",
   model=MODEL_NAME,
   temperature=0.7,
)


agent = create_agent(
   model=llm,
   system_prompt=ASSISTANT_SYSTEM_PROMPT,
   tools=[get_information_from_knowledge_base],
)




# -----------------------------
# Хранилище истории диалога
# -----------------------------
MAX_HISTORY_MESSAGES = 10  # сколько последних сообщений храним (Human/AI вперемешку)


# chat_id -> deque[HumanMessage | AIMessage]
ChatHistory = Deque[object]
chat_histories: Dict[int, ChatHistory] = defaultdict(
   lambda: deque(maxlen=MAX_HISTORY_MESSAGES)
)




def build_conversation_for_agent(chat_id: int, user_text: str) -> List[object]:
   """
   Собираем список сообщений для агента:
   - последние N сообщений истории (Human/AI)
   - текущее сообщение пользователя как HumanMessage
   """
   history = chat_histories[chat_id]
   conversation: List[object] = list(history)
   conversation.append(HumanMessage(content=user_text))
   return conversation




def update_chat_history(chat_id: int, user_text: str, agent_answer: str) -> None:
   """
   Обновляем историю диалога:
   - Добавляем HumanMessage с текстом пользователя
   - Добавляем AIMessage с ответом агента
   deque сам урежет историю до MAX_HISTORY_MESSAGES.
   """
   history = chat_histories[chat_id]
   history.append(HumanMessage(content=user_text))
   history.append(AIMessage(content=agent_answer))




async def call_agent_with_conversation(conversation: List[object]) -> AIMessage:
   """
   Вызываем агента в отдельном потоке, чтобы не блокировать event loop aiogram.
   Забираем последний AIMessage из результата.
   """
   def _sync_invoke():
       return agent.invoke({"messages": conversation})


   result = await asyncio.to_thread(_sync_invoke)


   messages = result.get("messages", [])


   # Ищем последний AIMessage в ответе агента
   last_ai_message = None
   for msg in reversed(messages):
       if isinstance(msg, AIMessage):
           last_ai_message = msg
           break


   if last_ai_message is None:
       # На всякий случай, если агент вернул что-то неожиданное
       logger.error(
           "Агент не вернул AIMessage. Полный ответ: %r",
           result,
       )
       last_ai_message = AIMessage(
           content=(
               "Извините, я не смог корректно сформировать ответ. "
               "Попробуйте, пожалуйста, задать вопрос ещё раз."
           )
       )


   return last_ai_message




# -----------------------------
# Настройка Telegram-бота
# -----------------------------
router = Router()




@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
   """
   Обработчик команды /start.
   Здесь можно не дергать LLM, просто приветствуем пользователя.
   """
   text = (
       "Привет! 👋\n\n"
       "Я виртуальный консультант по облачной платформе Cloud.ru Evolution. "
       "Задайте свой вопрос, а я передам его ИИ-агенту и верну ответ.\n\n"
       "Например:\n"
       "- Что такое Evolution Magic Router?\n"
       "- Как подключить on-premise инфраструктуру?\n"
       "- Чем отличается Object Storage от S3?\n"
   )
   await message.answer(text)




@router.message(F.text)
async def handle_user_message(message: Message) -> None:
   """
   Универсальный обработчик текстовых сообщений.
   На каждом сообщении:
   - формируем историю (последние 10 сообщений + текущее);
   - вызываем LLM-агента;
   - отправляем ответ пользователю;
   - кладём (Human, AI) в историю чата.
   """
   user_text = (message.text or "").strip()
   if not user_text:
       await message.answer("Пожалуйста, отправьте текстовое сообщение.")
       return


   chat_id = message.chat.id
   logger.info("Новое сообщение от %s: %s", chat_id, user_text)


   # Собираем контекст для агента
   conversation = build_conversation_for_agent(chat_id, user_text)


   try:
       # Вызываем агента
       ai_message = await call_agent_with_conversation(conversation)
   except Exception as exc:
       logger.exception("Ошибка при вызове агента: %s", exc)
       await message.answer(
           "При обращении к ИИ-агенту произошла ошибка. "
           "Попробуйте, пожалуйста, ещё раз чуть позже."
       )
       return


   answer_text = ai_message.content or ""


   # Обновляем историю
   update_chat_history(chat_id, user_text, answer_text)


   # Отвечаем пользователю
   await message.answer(answer_text)




async def main() -> None:
   """
   Точка входа: создаём бота, диспетчер, подключаем роутер и запускаем polling.
   """
   bot = Bot(
       token=TELEGRAM_BOT_TOKEN,
       default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
   )


   dp = Dispatcher()
   dp.include_router(router)


   logger.info("Бот запущен. Ожидаем новые сообщения...")
   await dp.start_polling(bot)




if __name__ == "__main__":
   asyncio.run(main())


