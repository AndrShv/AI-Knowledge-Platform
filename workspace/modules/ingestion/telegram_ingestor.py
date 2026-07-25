import sys
from pathlib import Path

from sqlalchemy import select

from modules.entity.models import DBSource

BASE_DIR = Path(__file__).resolve().parents[2]
WORKSPACE_DIR = BASE_DIR / "workspace"

for p in (str(BASE_DIR), str(WORKSPACE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import asyncio
import json
import logging
import aio_pika
from telethon import TelegramClient, events
from telethon.errors import SessionPasswordNeededError

from modules.config.settings import settings
from modules.config.database import AsyncSessionLocal
from modules.services.source_service import get_active_tg_channels

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("telegram_ingestor")

RAW_POSTS_QUEUE = "raw_posts_queue"
MY_CHANNELS = [
    "java_tg",
    "java_ready",
    "Java_Iibrary",
    "nofluffjobsukraine",
    "jobforukrainians",
    "itcandidatesUA",
    "java_jobs",
    "remote_it"
]


async def async_input(prompt: str) -> str:
    """Неблокирующий асинхронный ввод из консоли."""
    return await asyncio.to_thread(input, prompt)


class TelegramIngestor:
    def __init__(self):
        self.client = None
        self.rabbitmq_conn = None
        self.rabbitmq_channel = None

    async def init_telegram(self):
        """Создаем клиент Telethon внутри АКТИВНОГО event loop"""
        self.client = TelegramClient(
            settings.TG_SESSION_NAME,
            settings.TG_API_ID,
            settings.TG_API_HASH
        )

    async def init_rabbitmq(self):
        """Подключение к RabbitMQ"""
        self.rabbitmq_conn = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        self.rabbitmq_channel = await self.rabbitmq_conn.channel()
        await self.rabbitmq_channel.declare_queue(RAW_POSTS_QUEUE, durable=True)
        logger.info("RabbitMQ connection established.")

    async def send_to_queue(self, payload: dict):
        """Публикация сырого поста в очередь"""
        body = json.dumps(payload, default=str).encode("utf-8")
        await self.rabbitmq_channel.default_exchange.publish(
            aio_pika.Message(
                body=body,
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT
            ),
            routing_key=RAW_POSTS_QUEUE
        )
        logger.info(f"Published post {payload['external_id']} from @{payload['channel']} to RabbitMQ")

    async def ensure_authorized(self):
        """Гарантированная авторизация в Telegram"""
        await self.client.connect()
        if not await self.client.is_user_authorized():
            logger.info("Сессия не авторизована. Начинаем процесс входа...")

            phone = (await async_input("Введите Ваш номер телефона (например, +380...): ")).strip()
            await self.client.send_code_request(phone)

            code = (await async_input("Введите код подтверждения из Telegram: ")).strip()
            try:
                await self.client.sign_in(phone, code)
            except SessionPasswordNeededError:
                pwd = (await async_input("Введите пароль двухфакторной аутентификации (2FA): ")).strip()
                await self.client.sign_in(password=pwd)

        logger.info("Успешная авторизация в Telegram!")

    async def update_sources(self, session):
        """Автоматическое обновление/синхронизация каналов в БД из списка MY_CHANNELS"""
        result = await session.execute(select(DBSource))
        sources = result.scalars().all()

        # Если источников в базе меньше, чем в MY_CHANNELS, можно досоздать недостающие
        for i, ch_name in enumerate(MY_CHANNELS):
            if i < len(sources):
                sources[i].tg_channel_id = ch_name
                sources[i].tg_channel_url = f"https://t.me/{ch_name}"
                sources[i].title = f"Channel @{ch_name}"
                sources[i].is_active = True
            else:
                # Создаем новый источник, если в БД их меньше
                new_source = DBSource(
                    title=f"Channel @{ch_name}",
                    tg_channel_id=ch_name,
                    tg_channel_url=f"https://t.me/{ch_name}",
                    source_type="TG",
                    is_active=True
                )
                session.add(new_source)

        await session.commit()
        logger.info("База данных источников успешно синхронизирована с MY_CHANNELS!")

    async def run(self):
        async with AsyncSessionLocal() as session:
            # 1. Синхронизируем базу с вашим списком каналов при каждом старте
            await self.update_sources(session)

            # 2. Получаем актуальный список активных каналов
            raw_channels = await get_active_tg_channels(session)

        if not raw_channels:
            logger.warning("No active Telegram channels found in database. Add some sources first!")
            return

        await self.init_telegram()
        await self.init_rabbitmq()
        await self.ensure_authorized()

        # --- Валидация каналов ---
        valid_chats = []
        for ch in raw_channels:
            try:
                entity = await self.client.get_entity(ch)
                valid_chats.append(entity)
                logger.info(f"Успешно подключен канал: {ch}")
            except Exception as e:
                logger.error(f"Канал '{ch}' не найден или недоступен: {e}. Пропускаем...")

        if not valid_chats:
            logger.error("Нет ни одного валидного канала для мониторинга!")
            return

        logger.info(
            f"Telethon запущен! Мониторинг ({len(valid_chats)}): {[getattr(c, 'username', c.id) for c in valid_chats]}"
        )

        @self.client.on(events.NewMessage(chats=valid_chats))
        async def handle_new_post(event: events.NewMessage.Event):
            msg = event.message
            if not msg.text and not msg.media:
                return

            chat = await event.get_chat()
            channel_name = getattr(chat, "username", None) or str(chat.id)

            payload = {
                "external_id": str(msg.id),
                "channel": channel_name,
                "content": msg.text or "",
                "posted_at": msg.date.isoformat(),
                "url": f"https://t.me/{channel_name}/{msg.id}" if channel_name else None
            }

            await self.send_to_queue(payload)

        try:
            await self.client.run_until_disconnected()
        finally:
            await self.close()

    async def close(self):
        """Корректное закрытие ресурсов"""
        logger.info("Closing connections...")
        if self.client and self.client.is_connected():
            await self.client.disconnect()
        if self.rabbitmq_conn and not self.rabbitmq_conn.is_closed:
            await self.rabbitmq_conn.close()


if __name__ == "__main__":
    ingestor = TelegramIngestor()
    try:
        asyncio.run(ingestor.run())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Ingestor stopped by user.")