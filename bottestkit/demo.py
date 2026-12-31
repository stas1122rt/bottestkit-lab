"""Fictional example handler, not a platform service."""
from .runner import Response

class DemoBot:
    def __init__(self):
        self.messages = set()
        self.callbacks = set()
        self.events = set()

    def __call__(self, update):
        event = "ignored"
        msg = update.get("message", {})
        if not isinstance(msg, dict):
            return Response(400, {"error": "invalid message"})
        update_type = update.get("update_type")
        if "callback_query" in update or update_type == "message_callback":
            callback = update.get("callback_query", update.get("callback"))
            key = callback.get("id", callback.get("callback_id")) if isinstance(callback, dict) else None
            if not isinstance(key, str) or not key:
                return Response(400, {"error": "missing callback id"})
            self.callbacks.add(key)
            event = "callback"
        elif msg.get("text") == "/start" or update_type == "bot_started":
            event = "start"
        elif update_type == "message_created" or "message" in update:
            body = msg.get("body", {}) if update_type == "message_created" else msg
            key = body.get("mid", body.get("message_id")) if isinstance(body, dict) else None
            text = body.get("text") if isinstance(body, dict) else None
            if not isinstance(key, (int, str)) or not isinstance(text, str):
                return Response(400, {"error": "invalid message"})
            self.messages.add((update_type, key))
            event = "message"
        elif "type" in update:
            key = update.get("id")
            event = update["type"]
            if not isinstance(key, str) or not key or not isinstance(event, str):
                return Response(400, {"error": "invalid synthetic event"})
            self.events.add(key)
        return Response(200, {"event": event, "message_count": len(self.messages),
                              "callback_count": len(self.callbacks), "custom_count": len(self.events)})
