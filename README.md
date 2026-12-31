# BotTestKit Lab

**Break things before users do.**

A lightweight, local-first webhook testing laboratory for developers. Reproduce duplicate events, malformed payloads and handler regressions with a visual scenario editor or a command-line runner — without connecting a real messaging account.

[English](README.md) · [Русский](README.ru.md) · [MIT License](LICENSE)

## Why BotTestKit?

A webhook can arrive twice, out of order, or with unexpected data. Testing these cases manually can mean repeatedly sending messages or recreating a bug in live systems. BotTestKit provides editable, reproducible scenarios that run against either a fictional demo or your own isolated local handler.

| Capability | What it helps you test |
|---|---|
| Visual scenario editor | Create and edit synthetic event sequences |
| Repeatable replay | Reproduce duplicate messages and callbacks |
| Response assertions | Catch status-code failures and mismatched JSON fields |
| Scenario packs | Telegram, MAX and generic webhooks |
| JSON reports | Save results for regression tests and debugging |
| Local-first design | Use a fake endpoint and no platform credentials |

## Quick start

Python 3.10+; from the extracted project directory (Windows: replace `python3` with `py -3`).

```sh
python3 -m bottestkit ui
```

Open **http://127.0.0.1:8766** in your browser. Select Telegram, MAX, or generic webhook, edit the synthetic JSON, and run tests against the built-in demo. The report lists each step, expected response failures, status code, and elapsed time. Export scenarios and reports as JSON.

### Command line
```sh
python3 -m bottestkit demo
python3 -m unittest discover -s tests -v
```

### Test your own local handler

In one terminal:
```sh
python3 -m examples.local_webhook
```

In another:
```sh
python3 -m bottestkit replay examples/custom-demo.json --url http://127.0.0.1:8765/webhook --report report-custom.json
```

Reset the example server before running another scenario to clear its fictional state. In the UI choose My local HTTP webhook and enter the same URL. For your own server, adapt the assertions: real webhook handlers may return only an HTTP acknowledgment, while the included fictional handler returns JSON.

Generate example documents with `python3 -m bottestkit fixtures telegram`, `fixtures max`, or `fixtures custom`. Each scenario uses version 1, a platform name and ordered steps. Each step contains a name, synthetic payload, and optional expectations: an HTTP status (default 200) and dotted paths in a JSON response. A failing assertion produces exit code 1; incorrect input produces exit code 2.

```json
{
  "version": 1,
  "platform": "custom",
  "steps": [
    {
      "name": "example event",
      "payload": {"event": "sample"},
      "expect": {"status": 200, "json": {"result.count": 1}}
    }
  ]
}
```

## Scenario coverage

- Telegram: commands, Unicode messages, duplicate messages and callbacks, malformed callbacks, unknown updates.
- MAX: start event, message and callback, duplicate deliveries, malformed callback, unknown updates.
- Generic: create/update, repeated event ID, malformed and unknown events.
- Custom JSON assertions, status-code mismatch and transport failures.

**Scope and safety:** dedicated test instances only; disconnect real credentials and mock outbound operations before replay. The runner restricts destination to loopback HTTP; it does not follow redirects or use proxies. The lab listens exclusively on 127.0.0.1 and refuses cross-origin run requests. It does not host a public server or authenticate callers. Do not send sensitive payloads. The fictional demo is not actual Telegram/MAX infrastructure or an end-to-end integration. Passing its examples proves the runner and demo work, not that any production bot works. The browser lab caps runs at 25 steps, with a one-second HTTP timeout per step; CLI permits larger scenarios and explicit timeouts.

## Platform reference

Synthetic inputs follow examples in the public [Telegram Bot API](https://core.telegram.org/bots/api) and [MAX Update](https://dev.max.ru/docs-api/objects/Update/), with optional fields omitted. Generic examples are fictional. No private code or live tokens are included.

## Roadmap

- Better fixture coverage and examples for additional webhook providers.
- Configurable event timing and delivery ordering.
- More framework integrations and sample test adapters.

These are planned improvements, not features of the current release.

## Contributing

Try a scenario with your local test handler, report a reproducible issue with synthetic inputs, or propose a fixture/test. See CONTRIBUTING.md.

Released under the [MIT License](LICENSE).
