"""Delivery channels for the decision dashboard."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

from config import Settings


class ConsoleChannel:
    name = "console"

    def send(self, markdown: str) -> None:
        print(markdown)


class WebhookChannel:
    name = "webhook"

    def __init__(self, url: str) -> None:
        self.url = url

    def send(self, markdown: str) -> None:
        request = urllib.request.Request(
            self.url,
            data=json.dumps({"text": markdown}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(request, timeout=10).read()


class TelegramChannel:
    name = "telegram"

    def __init__(self, token: str, chat_id: str) -> None:
        self.token = token
        self.chat_id = chat_id

    def send(self, markdown: str) -> None:
        for start in range(0, len(markdown), 3800):
            payload = urllib.parse.urlencode(
                {"chat_id": self.chat_id, "text": markdown[start : start + 3800]}
            ).encode()
            request = urllib.request.Request(
                f"https://api.telegram.org/bot{self.token}/sendMessage",
                data=payload,
            )
            urllib.request.urlopen(request, timeout=10).read()


def build_channels(settings: Settings) -> list:
    channels: list = []
    if settings.webhook_url:
        channels.append(WebhookChannel(settings.webhook_url))
    if settings.telegram_bot_token and settings.telegram_chat_id:
        channels.append(TelegramChannel(settings.telegram_bot_token, settings.telegram_chat_id))
    if not channels:
        channels.append(ConsoleChannel())
    return channels
