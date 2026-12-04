# -*- coding: utf-8 -*-
"""
TC_LOG / TC_AUTH 接口自动化用例（示范文件）

对应《测试用例表.md》的 TC_LOG_001~006、TC_AUTH_001~003。
一个文件 = 一个模块；一条用例 = 一个 test_ 函数。
"""
import json
from pathlib import Path

import pytest

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "login_cases.json"
with open(DATA_FILE, encoding="utf-8") as _fh:
    LOGIN_CASES = json.load(_fh)

pytestmark = pytest.mark.api


@pytest.mark.smoke
@pytest.mark.parametrize("case", LOGIN_CASES, ids=[c["case"] for c in LOGIN_CASES])
def test_login_param(client, case):
    """参数化：6 组账号密码，用同一段逻辑跑完，对应 6 条手工用例。"""
    resp = client.post("/api/login", json={
        "username": case["username"], "password": case["password"]})
    assert resp.status_code == case["expected"], resp.text
    assert resp.json()["code"] == case["expected"]


def test_login_response_fields(client):
    """TC_LOG_006：登录响应字段完整性。"""
    data = client.post("/api/login", json={
        "username": "engineer", "password": "eng123"}).json()["data"]
    for field in ("token", "username", "role", "name", "expires_in"):
        assert field in data, "缺少字段 " + field
    assert data["role"] == "engineer"


def test_error_msg_not_leak_account(client):
    """TC_LOG_005：账号不存在与密码错误的提示必须一致，防止账号枚举。"""
    wrong_pwd = client.post("/api/login", json={
        "username": "engineer", "password": "wrong123"}).json()
    no_user = client.post("/api/login", json={
        "username": "nobody", "password": "anything"}).json()
    assert wrong_pwd["msg"] == no_user["msg"]


def test_no_token(client):
    """TC_AUTH_001：不带 token 访问业务接口应 401。"""
    resp = client.get("/api/orders")
    assert resp.status_code == 401
    assert resp.json()["data"] is None


@pytest.mark.parametrize("bad_token", ["fake-token-123", "a" * 64, "Bearer"])
def test_fake_token(client, bad_token):
    """TC_AUTH_002：伪造 token 一律 401。"""
    resp = client.get("/api/orders",
                      headers={"Authorization": "Bearer " + bad_token})
    assert resp.status_code == 401


def test_token_invalid_after_reset(client, session, base_url):
    """TC_AUTH_003：数据重置后旧 token 失效（对应 BR-25）。"""
    token = client.post("/api/login", json={
        "username": "engineer", "password": "eng123"}).json()["data"]["token"]
    session.post(base_url + "/api/reset", timeout=5)
    resp = client.get("/api/orders",
                      headers={"Authorization": "Bearer " + token})
    assert resp.status_code == 401
