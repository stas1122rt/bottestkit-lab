"""Synthetic updates inspired by the documented public API shapes."""
from copy import deepcopy

DATE = 1800000000
TG_USER = {"id": 1001, "is_bot": False, "first_name": "Test User"}
TG_BOT = {"id": 2001, "is_bot": True, "first_name": "Test Bot", "username": "sample_test_bot"}
TG_CHAT = {"id": 1001, "type": "private", "first_name": "Test User"}
MAX_USER = {"user_id": 1001, "first_name": "Test User", "is_bot": False}
MAX_BOT = {"user_id": 2001, "first_name": "Test Bot", "is_bot": True}

def tg_message(mid, **extra):
    return {"message_id": mid, "date": DATE + mid, "from": TG_USER, "chat": TG_CHAT, **extra}

def max_message(mid, text, sender=MAX_USER):
    return {"sender": sender, "recipient": {"chat_id": 1001, "chat_type": "dialog", "user_id": 1001},
            "timestamp": DATE * 1000 + mid, "body": {"mid": f"test-mid-{mid}", "seq": mid, "text": text}}

def step(name, payload, expected=None, status=200):
    return {"name": name, "payload": deepcopy(payload), "expect": {"status": status, "json": expected or {}}}

def fixtures(platform):
    if platform == "telegram":
        start = {"update_id": 101, "message": tg_message(1, text="/start",
                 entities=[{"type": "bot_command", "offset": 0, "length": 6}])}
        message = {"update_id": 102, "message": tg_message(2, text="Hello! Привет! 👋")}
        callback = {"update_id": 103, "callback_query": {"id": "test-callback-001",
                    "from": TG_USER, "chat_instance": "test-chat", "data": "menu",
                    "message": {**tg_message(3, text="Choose"), "from": TG_BOT}}}
        repeat = deepcopy(callback)
        repeat["update_id"] = 104
        return [
            step("start", start, {"event": "start"}),
            step("unicode message", message, {"event": "message", "message_count": 1}),
            step("duplicate message", message, {"message_count": 1}),
            step("callback", callback, {"callback_count": 1}),
            step("same callback, different delivery id", repeat, {"callback_count": 1}),
            step("malformed callback", {"update_id": 105, "callback_query": {}}, {}, 400),
            step("unknown update", {"update_id": 106}, {"event": "ignored"}),
        ]
    if platform == "max":
        started = {"update_type": "bot_started", "timestamp": DATE * 1000, "chat_id": 1001,
                   "user": MAX_USER, "payload": "sample", "user_locale": "en"}
        message = {"update_type": "message_created", "timestamp": DATE * 1000 + 1,
                   "message": max_message(1, "Hello"), "user_locale": "en"}
        callback = {"update_type": "message_callback", "timestamp": DATE * 1000 + 2,
                    "callback": {"timestamp": DATE * 1000 + 2, "callback_id": "test-callback-001",
                                 "payload": "menu", "user": MAX_USER},
                    "message": max_message(2, "Choose", sender=MAX_BOT), "user_locale": "en"}
        return [
            step("bot started", started, {"event": "start"}),
            step("message created", message, {"event": "message"}),
            step("duplicate message", message, {"message_count": 1}),
            step("callback", callback, {"callback_count": 1}),
            step("duplicate callback", callback, {"callback_count": 1}),
            step("malformed callback", {"update_type": "message_callback", "callback": {}}, {}, 400),
            step("unknown update", {"update_type": "example_unknown", "timestamp": DATE * 1000 + 3},
                 {"event": "ignored"}),
        ]
    if platform == "custom":
        created = {"id": "demo-001", "type": "task.created", "data": {"title": "Sample task"}}
        return [
            step("new event", created, {"event": "task.created", "custom_count": 1}),
            step("duplicate event", created, {"custom_count": 1}),
            step("edited event", {"id": "demo-002", "type": "task.updated", "data": {}},
                 {"custom_count": 2}),
            step("malformed event", {"type": "task.created"}, {}, 400),
            step("unknown event", {"ping": True}, {"event": "ignored"}),
        ]
    raise ValueError(f"Unknown platform: {platform}")

def scenario(platform):
    return {"version": 1, "platform": platform, "steps": fixtures(platform)}
