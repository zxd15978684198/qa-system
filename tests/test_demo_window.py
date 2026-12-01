"""演示数据窗口检测（技术文档 U2 的落地）。

不连真库的部分用 monkeypatch 打桩；连真库的用例标 integration。
"""

from __future__ import annotations

import pytest

from app.core import schema_provider as sp


def test_window_ok_when_seven_points(monkeypatch):
    """7 个日期点 → ok=True。"""
    monkeypatch.setattr(sp, "_WINDOW_SQL", "SELECT 7, '2026-11-25', '2026-12-01', '2026-12-01'")
    r = sp.check_demo_window()
    assert r["ok"] is True
    assert r["points"] == 7


def test_window_warns_when_decayed(monkeypatch):
    """点数不足 → ok=False，且不抛异常（数据过期不该让服务起不来）。"""
    monkeypatch.setattr(sp, "_WINDOW_SQL", "SELECT 4, '2026-11-25', '2026-12-01', '2026-12-01'")
    r = sp.check_demo_window()
    assert r["ok"] is False
    assert r["points"] == 4


def test_window_never_raises_on_db_error(monkeypatch):
    """连不上库时返回 ok=False，不抛。"""
    def boom():
        raise RuntimeError("连不上")

    monkeypatch.setattr(sp, "connect", boom)
    r = sp.check_demo_window()
    assert r["ok"] is False
    assert "检测失败" in r["reason"]


@pytest.mark.integration
def test_window_real_db_is_seven():
    """真库：导入当天或次日应为 7 个日期点。"""
    r = sp.check_demo_window()
    assert r["points"] == 7, f"数据窗口已衰减：{r}；重导 docker compose down -v && docker compose up -d"
