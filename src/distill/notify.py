"""Desktop popups and Slack webhooks. Failures are logged, never raised."""

import json
import logging
import platform
import subprocess

import httpx

log = logging.getLogger("distill.notify")


def _popup(text: str) -> list[str]:
    if platform.system() == "Darwin":
        script = f'display notification {json.dumps(text, ensure_ascii=False)} with title "distill"'
        return ["osascript", "-e", script]
    return ["notify-send", "--app-name=distill", "--", "distill", text]


def send(target: str, text: str) -> bool:
    try:
        if target in ("desktop", "macos"):  # "macos" is the name from before Linux was supported
            subprocess.run(_popup(text), check=True, capture_output=True, timeout=10)
        elif target.startswith("slack://"):
            url = "https://" + target.removeprefix("slack://")
            httpx.post(url, json={"text": text}, timeout=10).raise_for_status()
        else:
            return False
        return True
    except httpx.HTTPStatusError as e:  # the message holds the webhook URL, which is the credential
        log.warning("notification failed: HTTP %s", e.response.status_code)
        return False
    except httpx.HTTPError as e:
        log.warning("notification failed: %s", type(e).__name__)
        return False
    except (subprocess.SubprocessError, OSError) as e:
        log.warning("notification failed: %s", e)
        return False
