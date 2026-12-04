# -*- coding: utf-8 -*-
"""边界值与响应结构示范用例。"""
import pytest

pytestmark = pytest.mark.api

VALID = {"device_no": "DEV-1009", "title": "练习工单",
         "priority": "mid", "description": "练习用"}


# 示范用例
def test_demo_01_title_50_chars(engineer):
    """边界值：title 恰好 50 字应创建成功。"""
    payload = dict(VALID)
    payload["title"] = "字" * 50
    assert engineer.post("/api/orders", json=payload).status_code == 201


def test_demo_02_description_201(engineer):
    """边界值：description 201 字应被拒绝。"""
    payload = dict(VALID)
    payload["description"] = "字" * 201
    resp = engineer.post("/api/orders", json=payload)
    assert resp.status_code == 400
    assert "不能超过" in resp.json()["msg"]


def test_demo_03_status_and_keyword_combined(admin):
    """BR-20：两个过滤条件同时生效。"""
    data = admin.get("/api/orders?status=open&keyword=风机&size=50").json()["data"]
    assert data["total"] == 1
    assert data["list"][0]["status"] == "open"


def test_demo_04_not_found_json(admin):
    """BR-24：不存在的接口返回 JSON，不是 HTML 错误页。"""
    resp = admin.get("/api/no_such_api")
    assert resp.status_code == 404
    assert "code" in resp.json()
