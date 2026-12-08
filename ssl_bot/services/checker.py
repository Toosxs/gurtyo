import asyncio
import html
import socket
import ssl
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse

import aiohttp

from config import SAFE_BROWSING_API_KEY

SAFE_BROWSING_URL = "https://safebrowsing.googleapis.com/v4/threatMatches:find"

THREAT_LABELS = {
    "MALWARE": "Шкідливе ПЗ (Malware)",
    "SOCIAL_ENGINEERING": "Фішинг / шахрайство",
    "UNWANTED_SOFTWARE": "Небажане ПЗ",
    "POTENTIALLY_HARMFUL_APPLICATION": "Потенційно небезпечний додаток",
}


@dataclass
class CheckResult:
    domain: str
    status: str  # "ok", "warning", "error"
    ssl_valid: bool
    days_left: int | None
    expires_at: str | None
    issuer: str | None
    https_status_code: int | None
    https_redirect: bool
    response_time_ms: int | None
    connection_error: str | None
    threats: list[str]
    safe_browsing_error: str | None
    checked_at: str
    summary: str


def normalize_domain(raw_input: str) -> str | None:
    text = raw_input.strip()
    if not text:
        return None

    # Якщо вставили посилання у форматі [текст](https://site.com)
    if text.startswith("[") and "](" in text and text.endswith(")"):
        text = text.split("](", 1)[1][:-1].strip()

    if not text or " " in text:
        return None
    if not text.lower().startswith(("http://", "https://")):
        text = "https://" + text

    try:
        parsed = urlparse(text)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return None

    if not host or "." not in host:
        return None
    path = parsed.path.rstrip("/")
    query = f"?{parsed.query}" if parsed.query else ""
    return f"{host}{path}{query}"


def _extract_host(target: str) -> str:
    parsed = urlparse(target if target.lower().startswith(("http://", "https://")) else f"https://{target}")
    return (parsed.hostname or target).lower()


def _inspect_ssl_sync(host: str, timeout: float = 8.0) -> dict:
    context = ssl.create_default_context()
    try:
        with socket.create_connection((host, 443), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
                not_after_ts = ssl.cert_time_to_seconds(cert["notAfter"])
                expires_dt = datetime.fromtimestamp(not_after_ts, tz=timezone.utc)
                days_left = (expires_dt - datetime.now(timezone.utc)).days

                issuer_dict = dict(x[0] for x in cert.get("issuer", ()))
                issuer = (
                    issuer_dict.get("organizationName")
                    or issuer_dict.get("commonName")
                    or "Невідомо"
                )
                return {
                    "ssl_valid": True,
                    "days_left": days_left,
                    "expires_at": expires_dt.strftime("%d.%m.%Y"),
                    "issuer": issuer,
                    "error": None,
                }
    except ssl.SSLCertVerificationError as e:
        return {"ssl_valid": False, "error": f"Помилка сертифіката: {e.verify_message}"}
    except ssl.SSLError as e:
        return {"ssl_valid": False, "error": f"SSL помилка: {e}"}
    except socket.gaierror:
        return {"ssl_valid": False, "error": "Домен не знайдено (помилка DNS)"}
    except (socket.timeout, TimeoutError):
        return {"ssl_valid": False, "error": "Сервер не відповідає (таймаут порту 443)"}
    except ConnectionRefusedError:
        return {"ssl_valid": False, "error": "Сервер відхилив підключення (порт 443 закритий)"}
    except OSError as e:
        return {"ssl_valid": False, "error": f"Помилка підключення: {e}"}


async def _check_http_behavior(target: str) -> tuple[int | None, bool, int | None, str | None]:
    timeout = aiohttp.ClientTimeout(total=8)
    headers = {"User-Agent": "SSLMonitorBot/1.0"}
    https_code = None
    https_redirect = False
    response_time_ms = None
    connection_error = None

    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        # 1. Перевірка редиректу HTTP -> HTTPS
        try:
            async with session.get(f"http://{target}", allow_redirects=False) as resp:
                location = resp.headers.get("Location", "")
                if resp.status in (301, 302, 307, 308) and location.lower().startswith("https://"):
                    https_redirect = True
        except (aiohttp.ClientError, TimeoutError):
            pass

        # 2. Перевірка доступності по HTTPS та часу відповіді
        started = time.perf_counter()
        try:
            async with session.get(f"https://{target}", allow_redirects=True) as resp:
                https_code = resp.status
                response_time_ms = int((time.perf_counter() - started) * 1000)
        except TimeoutError:
            connection_error = "Таймаут HTTPS-запиту (сервер не відповів за 8 с)"
        except aiohttp.ClientConnectorError:
            connection_error = "Не вдалося підключитися до вебсервера"
        except aiohttp.ClientError as e:
            connection_error = f"Помилка з'єднання: {type(e).__name__}"

    return https_code, https_redirect, response_time_ms, connection_error


async def _check_safe_browsing(target: str) -> tuple[list[str], str | None]:
    if not SAFE_BROWSING_API_KEY:
        return [], "API-ключ не задано у .env"

    candidate_urls = [f"https://{target}", f"http://{target}"]
    if "?" not in target and not target.endswith("/"):
        candidate_urls.extend([f"https://{target}/", f"http://{target}/"])

    payload = {
        "client": {
            "clientId": "ssl-monitor-bot",
            "clientVersion": "1.0.0",
        },
        "threatInfo": {
            "threatTypes": list(THREAT_LABELS.keys()),
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": u} for u in candidate_urls],
        },
    }

    timeout = aiohttp.ClientTimeout(total=8)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                SAFE_BROWSING_URL,
                params={"key": SAFE_BROWSING_API_KEY},
                json=payload,
            ) as resp:
                if resp.status != 200:
                    return [], f"Помилка API (HTTP {resp.status})"
                data = await resp.json()
    except (aiohttp.ClientError, TimeoutError):
        return [], "Не вдалося перевірити (помилка мережі)"

    found: list[str] = []
    for match in data.get("matches", []):
        threat_type = match.get("threatType")
        if threat_type and threat_type not in found:
            found.append(threat_type)
    return found, None


async def check_site(target: str, warn_days: int = 14) -> CheckResult:
    host = _extract_host(target)
    ssl_info, http_info, sb_info = await asyncio.gather(
        asyncio.to_thread(_inspect_ssl_sync, host),
        _check_http_behavior(target),
        _check_safe_browsing(target),
    )

    https_code, https_redirect, response_time_ms, conn_error = http_info
    threats, sb_error = sb_info
    checked_at = datetime.now().strftime("%H:%M:%S")

    threat_names = [THREAT_LABELS.get(t, t) for t in threats]

    if threats:
        status = "error"
        summary = f"НЕБЕЗПЕЧНИЙ САЙТ: {', '.join(threat_names)}"
        if not ssl_info["ssl_valid"]:
            summary += f" | {ssl_info['error']}"
    elif not ssl_info["ssl_valid"]:
        status = "error"
        summary = ssl_info["error"]
    else:
        days_left = ssl_info["days_left"]
        if days_left <= 0:
            status = "error"
            summary = "Сертифікат прострочений"
        elif conn_error or https_code is None:
            status = "error"
            summary = conn_error or "Сайт не відповідає по HTTPS"
        elif https_code >= 500:
            status = "error"
            summary = f"Проблема на сервері сайту (HTTP {https_code})"
        else:
            warnings = []
            if https_code >= 400:
                warnings.append(f"помилка сторінки/доступу (HTTP {https_code})")
            if days_left <= warn_days:
                warnings.append(f"SSL скоро спливає ({days_left} дн.)")
            if response_time_ms and response_time_ms > 3000:
                warnings.append(f"повільна відповідь ({response_time_ms} мс)")
            if not https_redirect:
                warnings.append("немає редиректу HTTP → HTTPS")

            if warnings:
                status = "warning"
                summary = "Увага: " + "; ".join(warnings)
            else:
                status = "ok"
                summary = f"Сайт безпечний, SSL та HTTPS у порядку ({days_left} дн.)"

    return CheckResult(
        domain=target,
        status=status,
        ssl_valid=ssl_info["ssl_valid"],
        days_left=ssl_info.get("days_left"),
        expires_at=ssl_info.get("expires_at"),
        issuer=ssl_info.get("issuer"),
        https_status_code=https_code,
        https_redirect=https_redirect,
        response_time_ms=response_time_ms,
        connection_error=conn_error,
        threats=threats,
        safe_browsing_error=sb_error,
        checked_at=checked_at,
        summary=summary,
    )


def format_check_report(res: CheckResult) -> str:
    icons = {"ok": "✅", "warning": "⚠️", "error": "❌"}
    icon = icons.get(res.status, "ℹ️")
    redirect_text = "Увімкнено ✅" if res.https_redirect else "Відсутній ⚠️"

    if res.https_status_code is not None:
        http_code_text = str(res.https_status_code)
    else:
        http_code_text = res.connection_error or "Немає відповіді"

    ping_text = f"{res.response_time_ms} мс" if res.response_time_ms is not None else "—"

    if res.threats:
        labels = ", ".join(THREAT_LABELS.get(t, t) for t in res.threats)
        safety_text = f"🚨 Загроза: {labels}"
    elif res.safe_browsing_error:
        safety_text = f"⚠️ {res.safe_browsing_error}"
    else:
        safety_text = "Безпечно ✅"

    lines = [
        f"{icon} <b>{html.escape(res.domain)}</b>",
        f"• <b>Статус:</b> {html.escape(res.summary)}",
        f"• <b>Safe Browsing:</b> {html.escape(safety_text)}",
    ]
    if res.ssl_valid:
        lines.extend([
            f"• <b>Дійсний до:</b> {res.expires_at} ({res.days_left} дн.)",
            f"• <b>Видавець:</b> {html.escape(res.issuer or 'Невідомо')}",
        ])
    lines.extend([
        f"• <b>HTTPS-код:</b> {html.escape(http_code_text)}",
        f"• <b>Час відповіді:</b> {ping_text}",
        f"• <b>Редирект HTTP → HTTPS:</b> {redirect_text}",
        f"• <b>Перевірено:</b> {res.checked_at}",
    ])
    return "\n".join(lines)