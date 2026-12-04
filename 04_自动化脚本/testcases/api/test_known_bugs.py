# -*- coding: utf-8 -*-
"""

2026-11-30 回归通过，3 条已摘除 xfail 标记，转为正式回归用例

"""
import pytest

pytestmark = [pytest.mark.api, pytest.mark.defect]



def test_bug001_size_zero(engineer):
    """关联 TC_QRY_002 / BR-15"""
    assert engineer.get("/api/orders?size=0").status_code == 400



def test_bug002_keyword_case(engineer):
    """关联 TC_QRY_006 / BR-18"""
    data = engineer.get("/api/orders?keyword=dev-1001").json()["data"]
    assert data["total"] == 1, "小写关键字也应匹配到 DEV-1001"



def test_bug003_engineer_delete(engineer):
    """关联 TC_PERM_003 / BR-03 —— 水平越权，严重程度应定为『严重』"""
    assert engineer.delete("/api/orders/1").status_code == 403
