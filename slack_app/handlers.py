import logging
import re
from slack_bolt import App
from agent.task_queue import enqueue

logger = logging.getLogger(__name__)

_BOT_MENTION = re.compile(r"<@[A-Z0-9]+>\s*")


def _strip_mention(text: str) -> str:
    return _BOT_MENTION.sub("", text).strip()


def register_handlers(app: App) -> None:

    @app.event("app_mention")
    def handle_mention(event, say):
        prompt = _strip_mention(event.get("text", ""))
        if not prompt:
            say("Hey! Ask me anything about the codebase.", thread_ts=event["ts"])
            return

        task_id = enqueue(
            channel=event["channel"],
            thread_ts=event.get("thread_ts", event["ts"]),
            user_id=event.get("user", ""),
            prompt=prompt,
        )
        say(
            f"On it! (task #{task_id}) — I'll reply here when done.",
            thread_ts=event.get("thread_ts", event["ts"]),
        )

    @app.command("/ask")
    def handle_ask(ack, command, say):
        ack()
        prompt = command.get("text", "").strip()
        if not prompt:
            say("Usage: `/ask <your question>`")
            return

        task_id = enqueue(
            channel=command["channel_id"],
            thread_ts=None,
            user_id=command.get("user_id", ""),
            prompt=prompt,
        )
        say(f"On it! (task #{task_id}) — posting your answer shortly.")

    @app.event("message")
    def handle_dm(event, say):
        # Respond to DMs sent directly to the bot.
        if event.get("channel_type") != "im":
            return
        if event.get("bot_id"):
            return

        prompt = event.get("text", "").strip()
        if not prompt:
            return

        task_id = enqueue(
            channel=event["channel"],
            thread_ts=event.get("thread_ts", event["ts"]),
            user_id=event.get("user", ""),
            prompt=prompt,
        )
        say(
            f"Got it! (task #{task_id}) — replying here when done.",
            thread_ts=event.get("thread_ts", event["ts"]),
        )
