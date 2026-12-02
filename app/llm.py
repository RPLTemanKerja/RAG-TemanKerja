"""Adapter LLM (stdlib only): HTTP OpenAI-kompatibel (opsional) + fallback CLI nine-api.

Pemisahan `system` dan `user` pada jalur HTTP memungkinkan provider-level
prompt caching atas instruksi sistem statis dan menegaskan batas peran OWASP LLM01.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request

MODEL = os.environ.get("TEMAN_KERJA_MODEL", "ag/gemini-3.8-flash-high")
LLM_TIMEOUT_SECONDS = int(os.environ.get("TEMAN_KERJA_LLM_TIMEOUT", "60"))


def _unavailable(exc: BaseException | None) -> str:
    return json.dumps({
        "status": "provider_unavailable",
        "error": type(exc).__name__ if exc else "unknown",
    })


def call_http_llm(system_prompt: str, user_prompt: str, model: str = MODEL,
                  base_url: str = "", api_key: str = "",
                  timeout: int = LLM_TIMEOUT_SECONDS) -> str:
    """Panggil endpoint `/chat/completions` kompatibel OpenAI dengan 1x retry."""
    url = base_url.rstrip("/") + "/chat/completions"
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_prompt})
    body = json.dumps({"model": model, "messages": messages}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    last_exc: BaseException | None = None
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code in (429, 500, 502, 503, 504) and attempt == 0:
                time.sleep(0.2)
                continue
            break
        except (urllib.error.URLError, TimeoutError, OSError,
                ValueError, KeyError, IndexError, TypeError) as exc:
            last_exc = exc
            if attempt == 0:
                time.sleep(0.2)
                continue
            break
    return _unavailable(last_exc)


def call_9router(prompt: str, model: str = MODEL,
                 timeout: int = LLM_TIMEOUT_SECONDS, run_fn=None) -> str:
    """Panggil gateway lokal `nine-api` via subprocess dengan 1x retry."""
    runner = run_fn or subprocess.run
    last_exc: BaseException | None = None
    for attempt in range(2):
        try:
            out = runner(["nine-api", "chat", model, prompt], capture_output=True,
                         text=True, check=True, timeout=timeout).stdout.strip()
            try:
                return json.loads(out)["choices"][0]["message"]["content"].strip()
            except (ValueError, KeyError, IndexError, TypeError, AttributeError):
                return out
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError,
                FileNotFoundError) as exc:
            last_exc = exc
            if attempt == 0:
                continue
    return _unavailable(last_exc)


def ask_llm(prompt: str, model: str = MODEL, system_prompt: str | None = None,
            run_fn=None) -> str:
    """Pilih jalur HTTP bila TEMAN_KERJA_LLM_BASE_URL diset, selain itu `nine-api`."""
    base_url = os.environ.get("TEMAN_KERJA_LLM_BASE_URL", "").strip()
    if base_url:
        return call_http_llm(
            system_prompt or "", prompt, model=model, base_url=base_url,
            api_key=os.environ.get("TEMAN_KERJA_LLM_API_KEY", ""),
            timeout=LLM_TIMEOUT_SECONDS)
    return call_9router(prompt, model=model, timeout=LLM_TIMEOUT_SECONDS, run_fn=run_fn)
