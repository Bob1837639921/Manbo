"""Google translation, without an embedded account or API key."""
import re

import requests

LANGUAGES = {
    "zh-CN": "简体中文", "zh-TW": "繁体中文", "en": "英语", "ja": "日语",
    "ko": "韩语", "fr": "法语", "de": "德语", "es": "西班牙语",
    "pt": "葡萄牙语", "it": "意大利语", "ru": "俄语", "vi": "越南语",
    "th": "泰语", "id": "印度尼西亚语", "ar": "阿拉伯语",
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


def translate(text, target, cancelled=lambda: False):
    if target not in LANGUAGES:
        raise ValueError("Unsupported target")
    result = []
    for part in chunks(text.strip()):
        if cancelled():
            return ""
        if not part.strip():
            result.append(part)
            continue
        response = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "at", "dt": "t", "sl": "auto", "tl": target, "q": part.strip()},
            timeout=(5, 15),
        )
        response.raise_for_status()
        data = response.json()
        value = "".join(row[0] for row in data[0] if row and row[0])
        if not value.strip():
            raise ValueError("Empty translation")
        result.append(part[:len(part) - len(part.lstrip())] + value.strip() + part[len(part.rstrip()):])
    return "".join(result)
