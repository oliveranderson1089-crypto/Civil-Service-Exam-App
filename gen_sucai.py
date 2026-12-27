"""供 kaogong-push 调用。沿用公考助手的模型配置，只将完整素材写入缓存。"""
import os
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

import aiclient
from mods.sucai import KAOGONG_CACHE, _sucai_parse


def validate(text):
    items = _sucai_parse(text)
    counts = Counter(kind for kind, _, _ in items)
    if (any(counts[k] != 2 for k in ("人物事例", "具体事例", "理论论据"))
            or counts["衔接表达"] not in (4, 5)
            or len({body for _, _, body in items}) != len(items)
            or any(not topic for kind, topic, _ in items if kind != "衔接表达")):
        raise ValueError(f"素材不完整或重复，未写入缓存，各类条数 {dict(counts)}")


def generate(prompt, path):
    # 同一天已生成过就复用，避免补跑时缓存与已入库内容不一致。
    if path.exists():
        text = path.read_text(encoding="utf-8")
        validate(text)
        return text
    text = aiclient.chat([{"role": "user", "content": prompt}], tier="pro",
                         temperature=0.7, max_tokens=2400, timeout=150, retries=0).strip()
    validate(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    f = tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False)
    tmp = Path(f.name)
    try:
        with f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return text


if __name__ == "__main__":
    day = date.fromisoformat(sys.argv[1]).isoformat()
    try:
        print(generate(sys.stdin.read(), Path(KAOGONG_CACHE) / (day + ".txt")))
    except Exception as exc:
        detail = str(exc) if isinstance(exc, ValueError) else aiclient.error_message(exc)
        sys.exit(f"考公素材 {day} 生成失败（{type(exc).__name__}）{detail}")
