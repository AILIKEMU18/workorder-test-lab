# -*- coding: utf-8 -*-
"""列表响应结构示范用例。"""
import pytest

pytestmark = pytest.mark.api


# 示范用例
def test_demo_stat_structure(engineer):
    """列表响应结构：发请求 → 取结果 → 下断言"""
    resp = engineer.get("/api/orders")          # ①
    body = resp.json()                           # ②
    assert body["code"] == 200                   # ③
    assert "total" in body["data"]
