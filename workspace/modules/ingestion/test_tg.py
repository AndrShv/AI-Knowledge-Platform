import pytest
from telethon import TelegramClient
from modules.config.settings import settings
# pytest -s workspace/modules/ingestion/test_tg.py

@pytest.mark.asyncio
async def test_check_telegram_channels():
    client = TelegramClient(settings.TG_SESSION_NAME, settings.TG_API_ID, settings.TG_API_HASH)
    await client.start()

    test_list = ["java_jobs", "hired_ua", "junior_it", "remote_it", "java_tg", "java_ready", "Java_Iibrary"]

    valid_channels = []
    for username in test_list:
        try:
            entity = await client.get_entity(username)
            assert entity is not None
            print(f"[+] Канал найден: @{username} (ID: {entity.id})")
            valid_channels.append(username)
        except Exception as e:
            print(f"[-] Пропуск несуществующего/недоступного канала @{username}: {e}")

    await client.disconnect()

    assert len(valid_channels) > 0, "Не найдено ни одного рабочего канала!"