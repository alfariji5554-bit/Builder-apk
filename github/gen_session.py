#!/usr/bin/env python3
"""Bikin TG_SESSION_STRING (jalanin sekali di PC/laptop atau di panel)."""
import asyncio
import os


async def main():
    from telethon import TelegramClient
    from telethon.sessions import StringSession

    api_id = int(os.environ.get("TG_API_ID") or input("TG_API_ID: ").strip())
    api_hash = os.environ.get("TG_API_HASH") or input("TG_API_HASH: ").strip()
    async with TelegramClient(StringSession(), api_id, api_hash) as client:
        await client.start()
        print("\n=== COPY BARIS INI KE .env ===\n")
        print("TG_SESSION_STRING=" + client.session.save())


if __name__ == "__main__":
    asyncio.run(main())
