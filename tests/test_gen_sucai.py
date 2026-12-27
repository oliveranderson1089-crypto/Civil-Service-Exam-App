"""素材生成、校验、缓存和公考助手导入之间的约定。"""
import sqlite3

import pytest

import gen_sucai
from mods import sucai


MATERIAL = """【人物事例】
1. 【实干·创新】人物一
2. 【基层·民生】人物二
【具体事例】
3. 【生态·治理】案例一
4. 【实干·治理】案例二
【理论论据】
5. 【担当·实干】名句一
6. 【文化·传承】名句二
【衔接表达】
· 不仅……更……
· 诚然……然而……
· 究其根源
· 由是观之"""


def test_generate_and_import_once(tmp_path, monkeypatch):
    calls = []

    def fake(messages, **opts):
        calls.append((messages, opts))
        return MATERIAL

    monkeypatch.setattr(gen_sucai.aiclient, "chat", fake)
    monkeypatch.setattr(sucai, "KAOGONG_CACHE", str(tmp_path))
    monkeypatch.setattr(sucai, "_spawn_fill_examples", lambda: None)
    path = tmp_path / "2026-12-27.txt"
    prompt = "去重清单" * 40000
    for _ in range(2):
        assert gen_sucai.generate(prompt, path) == MATERIAL
    assert len(calls) == 1
    assert calls[0][0][0]["content"] == prompt and calls[0][1]["tier"] == "pro"
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE sucai_items(date, kind, topic, content)")
    for _ in range(2):
        sucai._sucai_import(db)
    assert db.execute("SELECT count(*) FROM sucai_items").fetchone()[0] == 10
    db.close()


@pytest.mark.parametrize("bad", ["", "网络异常", MATERIAL[:-10], MATERIAL.replace("名句二", "名句一")])
def test_reject_invalid_output(tmp_path, monkeypatch, bad):
    monkeypatch.setattr(gen_sucai.aiclient, "chat", lambda *a, **kw: bad)
    with pytest.raises(ValueError):
        gen_sucai.generate("测试", tmp_path / "2026-12-27.txt")
    assert not list(tmp_path.iterdir())


def test_material_deadline():
    from datetime import datetime
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE sucai_items(date)")
    db.execute("INSERT INTO sucai_items VALUES('2026-12-26')")
    assert sucai.overdue_material(db, datetime(2026, 12, 27, 8, 39)) is None
    assert sucai.overdue_material(db, datetime(2026, 12, 27, 8, 40)) == "2026-12-27"
    db.execute("INSERT INTO sucai_items VALUES('2026-12-27')")
    assert sucai.overdue_material(db, datetime(2026, 12, 27, 8, 41)) is None
    db.close()
