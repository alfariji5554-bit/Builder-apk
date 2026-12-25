#!/usr/bin/env python3
"""Dijalankan di GitHub Actions: unduh file besar dari Telegram via Telethon lalu upload ke Release asset."""
import asyncio
import hashlib
import os
import sys
from pathlib import Path

import requests
from telethon import TelegramClient
from telethon.sessions import StringSession

API_ID = int(os.environ.get("TG_API_ID", "0") or 0)
API_HASH = os.environ.get("TG_API_HASH", "")
SESSION = os.environ.get("TG_SESSION_STRING", "")
TOKEN = os.environ.get("GH_TOKEN", "")
REPO = os.environ.get("REPO", "")
FILE_ID = os.environ.get("FILE_ID", "")
FILE_NAME = os.environ.get("FILE_NAME", "file.bin")
TAG = "tgbig"


def asset_name(file_id: str) -> str:
    return "tg_" + hashlib.sha1(file_id.encode()).hexdigest()[:16]


def gh_headers():
    return {
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def get_or_create_release():
    r = requests.get(f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}", headers=gh_headers(), timeout=30)
    if r.status_code == 200:
        return r.json()
    r = requests.post(
        f"https://api.github.com/repos/{REPO}/releases",
        headers=gh_headers(),
        json={"tag_name": TAG, "name": "Telegram Big Files", "body": "Auto uploaded by Zaka bigfile bridge"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def upload_asset(release_id: int, name: str, path: Path):
    # hapus asset lama kalau nama sama
    rel = requests.get(f"https://api.github.com/repos/{REPO}/releases/{release_id}/assets?per_page=100",
                       headers=gh_headers(), timeout=30).json()
    if isinstance(rel, list):
        for a in rel:
            if a.get("name") == name:
                requests.delete(f"https://api.github.com/repos/{REPO}/releases/assets/{a['id']}",
                                headers=gh_headers(), timeout=30)
    with open(path, "rb") as f:
        r = requests.post(
            f"https://uploads.github.com/repos/{REPO}/releases/{release_id}/assets?name={name}",
            headers={**gh_headers(), "Content-Type": "application/octet-stream"},
            data=f,
            timeout=1800,
        )
    r.raise_for_status()
    return r.json()


async def download_telegram(file_id: str, out_dir: str) -> str:
    client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)
    await client.connect()
    if not await client.is_user_authorized():
        raise RuntimeError("TG_SESSION_STRING tidak valid / belum login")
    path = await client.download_media(file_id, file=out_dir)
    await client.disconnect()
    if not path:
        raise RuntimeError("download_media gagal")
    return str(path)


def main():
    if not all([API_ID, API_HASH, SESSION, TOKEN, REPO, FILE_ID]):
        print("ENV belum lengkap", file=sys.stderr)
        sys.exit(1)

    out_dir = "/tmp/dl"
    os.makedirs(out_dir, exist_ok=True)
    print("downloading from telegram...")
    path = asyncio.run(download_telegram(FILE_ID, out_dir))
    p = Path(path)
    if FILE_NAME and "." in FILE_NAME:
        p2 = Path(out_dir) / FILE_NAME
        if p != p2:
            p.rename(p2)
            p = p2
    print("downloaded:", p, p.stat().st_size, "bytes")

    rel = get_or_create_release()
    name = asset_name(FILE_ID)
    asset = upload_asset(rel["id"], name, p)
    print("ASSET_NAME=" + name)
    print("DOWNLOAD_URL=" + asset.get("browser_download_url", ""))


if __name__ == "__main__":
    main()
