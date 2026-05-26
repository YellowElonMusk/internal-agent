import os
import logging
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from .handlers import register_handlers

logger = logging.getLogger(__name__)

_app: App | None = None


def get_app() -> App:
    global _app
    if _app is None:
        _app = App(
            token=os.environ["SLACK_BOT_TOKEN"],
            signing_secret=os.environ.get("SLACK_SIGNING_SECRET", ""),
        )
        register_handlers(_app)
    return _app


def create_handler() -> SocketModeHandler:
    app = get_app()
    app_token = os.environ.get("SLACK_APP_TOKEN")
    if not app_token:
        raise RuntimeError("SLACK_APP_TOKEN is required for Socket Mode")
    return SocketModeHandler(app, app_token)


def post_message(channel: str, thread_ts: str | None, text: str) -> None:
    app = get_app()
    # Slack has a 4000-char limit per block; split if needed.
    chunks = [text[i : i + 3900] for i in range(0, len(text), 3900)]
    for chunk in chunks:
        app.client.chat_postMessage(
            channel=channel,
            thread_ts=thread_ts,
            text=chunk,
        )
