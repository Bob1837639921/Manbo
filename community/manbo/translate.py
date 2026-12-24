"""Clean, relay-free translation for Manbo Community.

Supports free direct endpoints (Google, MyMemory) and optional user-supplied
official API credentials (Baidu, Tencent Cloud TMT, OpenAI-compatible AI).
No embedded accounts, API keys or third-party relay servers.
"""
from datetime import datetime, timezone
from urllib.parse import urlsplit
import hashlib
import hmac
import json
import re
import secrets
import time

import requests

LANGUAGES = {
    "zh-CN": "简体中文", "zh-TW": "繁体中文", "en": "英语", "ja": "日语",
    "ko": "韩语", "fr": "法语", "de": "德语", "es": "西班牙语",
    "pt": "葡萄牙语", "it": "意大利语", "ru": "俄语", "vi": "越南语",
    "th": "泰语", "id": "印度尼西亚语", "ar": "阿拉伯语",
}

PROVIDERS = {
    "google": "Google",
    "memory": "MyMemory",
    "baidu": "百度翻译（官方）",
    "tencent": "腾讯云翻译（官方）",
    "openai": "OpenAI 兼容 AI",
}

CREDENTIAL_KEYS = (
    "baidu_app_id",
    "baidu_secret",
    "tencent_id",
    "tencent_key",
    "ai_base_url",
    "ai_model",
    "ai_api_key",
)

_BAIDU_LANG = {
    "zh-CN": "zh", "zh-TW": "cht", "en": "en", "ja": "jp", "ko": "kor",
    "fr": "fra", "de": "de", "es": "spa", "pt": "pt", "it": "it",
    "ru": "ru", "vi": "vie", "th": "th", "id": "id", "ar": "ara",
}


def chunks(text, limit=900):
    """Prefer sentence boundaries and bound the length of each query."""
    while len(text) > limit:
        ends = list(re.finditer(r"[。！？.!?\n]|\s+", text[:limit]))
        cut = ends[-1].end() if ends and ends[-1].end() > limit // 2 else limit
        yield text[:cut]
        text = text[cut:]
    if text:
        yield text


def _detect_source(text):
    for lang, pattern in (
        ("ja", r"[\u3040-\u30ff]"),
        ("ko", r"[\uac00-\ud7a3]"),
        ("zh-CN", r"[\u4e00-\u9fff]"),
        ("ru", r"[\u0400-\u04ff]"),
        ("ar", r"[\u0600-\u06ff]"),
        ("th", r"[\u0e00-\u0e7f]"),
    ):
        if re.search(pattern, text):
            return lang
    return "en"


def provider_ready(provider, credentials=None):
    creds = credentials or {}
    if provider in ("google", "memory"):
        return True
    if provider == "baidu":
        return bool((creds.get("baidu_app_id") or "").strip() and (creds.get("baidu_secret") or "").strip())
    if provider == "tencent":
        return bool((creds.get("tencent_id") or "").strip() and (creds.get("tencent_key") or "").strip())
    if provider == "openai":
        model = (creds.get("ai_model") or "").strip()
        base = (creds.get("ai_base_url") or "").strip().lower()
        key = (creds.get("ai_api_key") or "").strip()
        try:
            url = urlsplit(base or "https://api.openai.com/v1")
            local = url.hostname in ("localhost", "127.0.0.1", "::1")
            return bool(model and url.scheme in ("http", "https") and url.hostname and (key or local))
        except ValueError:
            return False
    return False


def _translate_google_part(part, target):
    response = requests.get(
        "https://translate.googleapis.com/translate_a/single",
        params={"client": "at", "dt": "t", "sl": "auto", "tl": target, "q": part},
        timeout=(5, 15),
    )
    response.raise_for_status()
    data = response.json()
    value = "".join(row[0] for row in data[0] if row and row[0])
    if not value.strip():
        raise ValueError("Empty translation")
    return value.strip()


def _translate_memory_part(part, target):
    src = _detect_source(part)
    if src == target:
        return part
    response = requests.get(
        "https://api.mymemory.translated.net/get",
        params={"q": part, "langpair": f"{src}|{target}"},
        timeout=(5, 15),
        allow_redirects=False,
    )
    response.raise_for_status()
    data = response.json()
    if str(data.get("responseStatus")) != "200":
        raise ValueError("MyMemory error")
    value = ((data.get("responseData") or {}).get("translatedText") or "").strip()
    if not value or value.startswith("MYMEMORY WARNING"):
        raise ValueError("Empty translation")
    return value


def _translate_baidu_part(part, target, creds):
    app_id = creds["baidu_app_id"].strip()
    secret = creds["baidu_secret"].strip()
    salt = secrets.token_hex(8)
    sign = hashlib.md5((app_id + part + salt + secret).encode("utf-8")).hexdigest()
    response = requests.post(
        "https://fanyi-api.baidu.com/api/trans/vip/translate",
        data={"q": part, "from": "auto", "to": _BAIDU_LANG[target], "appid": app_id, "salt": salt, "sign": sign},
        timeout=(5, 15),
        allow_redirects=False,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("error_code") and str(data["error_code"]) != "52000":
        raise ValueError(f"Baidu API error {data['error_code']}")
    rows = data.get("trans_result") or []
    value = "\n".join(str(r.get("dst", "")) for r in rows if isinstance(r, dict)).strip()
    if not value:
        raise ValueError("Empty translation")
    return value


def _tc3_hmac(key_bytes, msg):
    return hmac.new(key_bytes, msg.encode("utf-8"), hashlib.sha256).digest()


def _translate_tencent_part(part, target, creds):
    secret_id = creds["tencent_id"].strip()
    secret_key = creds["tencent_key"].strip()
    to_lang = "zh" if target == "zh-CN" else target
    host = "tmt.tencentcloudapi.com"
    service = "tmt"
    action = "TextTranslate"
    timestamp = int(time.time())
    date_str = datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%d")
    payload = json.dumps(
        {"SourceText": part, "Source": "auto", "Target": to_lang, "ProjectId": 0},
        separators=(",", ":"),
        ensure_ascii=False,
    )
    content_type = "application/json; charset=utf-8"
    canonical_headers = f"content-type:{content_type}\nhost:{host}\nx-tc-action:{action.lower()}\n"
    signed_headers = "content-type;host;x-tc-action"
    hashed_payload = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    canonical_request = f"POST\n/\n\n{canonical_headers}\n{signed_headers}\n{hashed_payload}"
    scope = f"{date_str}/{service}/tc3_request"
    string_to_sign = (
        f"TC3-HMAC-SHA256\n{timestamp}\n{scope}\n"
        f"{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
    )
    k_date = _tc3_hmac(("TC3" + secret_key).encode("utf-8"), date_str)
    k_service = _tc3_hmac(k_date, service)
    k_signing = _tc3_hmac(k_service, "tc3_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    headers = {
        "Authorization": f"TC3-HMAC-SHA256 Credential={secret_id}/{scope}, SignedHeaders={signed_headers}, Signature={signature}",
        "Content-Type": content_type,
        "Host": host,
        "X-TC-Action": action,
        "X-TC-Timestamp": str(timestamp),
        "X-TC-Version": "2018-03-21",
        "X-TC-Region": "ap-guangzhou",
    }
    response = requests.post(
        f"https://{host}/",
        data=payload.encode("utf-8"),
        headers=headers,
        timeout=(5, 15),
        allow_redirects=False,
    )
    response.raise_for_status()
    body = (response.json() or {}).get("Response") or {}
    if body.get("Error"):
        raise ValueError(str(body["Error"].get("Code", "Tencent API error")))
    value = (body.get("TargetText") or "").strip()
    if not value:
        raise ValueError("Empty translation")
    return value


def _translate_openai_part(part, target, creds):
    base = (creds.get("ai_base_url") or "https://api.openai.com/v1").strip().rstrip("/")
    endpoint = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
    key = (creds.get("ai_api_key") or "").strip()
    model = creds["ai_model"].strip()
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    response = requests.post(
        endpoint,
        headers=headers,
        json={
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": f"请将用户输入的文本准确翻译为{LANGUAGES[target]}，只输出译文，不解释。"},
                {"role": "user", "content": part},
            ],
        },
        timeout=(5, 25),
        allow_redirects=False,
    )
    response.raise_for_status()
    choices = (response.json() or {}).get("choices") or []
    value = ((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
    if not value:
        raise ValueError("Empty translation")
    return value


def translate(text, target, cancelled=lambda: False, *, provider="google", credentials=None):
    if target not in LANGUAGES:
        raise ValueError("Unsupported target")
    if provider not in PROVIDERS:
        raise ValueError("Unsupported provider")
    creds = credentials or {}
    if not provider_ready(provider, creds):
        raise ValueError("Missing provider credentials")
    limit = 380 if provider == "memory" else (1800 if provider == "openai" else 900)
    result = []
    for part in chunks(text.strip(), limit=limit):
        if cancelled():
            return ""
        stripped = part.strip()
        if not stripped:
            result.append(part)
            continue
        if provider == "google":
            value = _translate_google_part(stripped, target)
        elif provider == "memory":
            value = _translate_memory_part(stripped, target)
        elif provider == "baidu":
            value = _translate_baidu_part(stripped, target, creds)
        elif provider == "tencent":
            value = _translate_tencent_part(stripped, target, creds)
        else:
            value = _translate_openai_part(stripped, target, creds)
        lead = part[:len(part) - len(part.lstrip())]
        tail = part[len(part.rstrip()):]
        result.append(lead + value + tail)
    return "".join(result)
