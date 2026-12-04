# -*- coding: utf-8 -*-
"""
TC_ORD / TC_STA / TC_QRY / TC_PERM 接口自动化用例（示范文件）

注意每个用例函数都有一个参数（engineer / admin / client），
那是 conftest.py 提供的 fixture：地址、登录、请求头、数据重置都由它管好了。
"""
import pytest

pytestmark = pytest.mark.api

VALID_PAYLOAD = {
    "device_no": "DEV-1009",
    "title": "巡检工单",
    "priority": "high",
    "description": "温度告警",
}


def body(resp):
    """小工具：把响应转成 JSON 字典，少打几个字。"""
    return resp.json()


# ---------------------------------------------------------------- TC_ORD
@pytest.mark.smoke
def test_create_success(engineer):
    """TC_ORD_001：合法数据创建成功，且系统生成字段正确。"""
    resp = engineer.post("/api/orders", json=VALID_PAYLOAD)
    assert resp.status_code == 201, resp.text
    data = body(resp)["data"]
    assert data["id"] == 7                 # 初始 6 条，自增到 7
    assert data["status"] == "open"
    assert data["created_by"] == "engineer"   # 不允许前端冒充他人
    assert data["title"] == VALID_PAYLOAD["title"]


@pytest.mark.parametrize("field,value,tip", [
    ("device_no", "DEV-123", "格式"),
    ("device_no", "dev-1009", "格式"),
    ("title", "", "长度"),
    ("title", "字" * 51, "长度"),
    ("priority", "urgent", "只能是"),
    ("description", "字" * 201, "不能超过"),
])
def test_create_invalid(engineer, field, value, tip):
    """TC_ORD_002~007：字段非法一律 400，并给出可读的原因。"""
    payload = dict(VALID_PAYLOAD)
    payload[field] = value
    resp = engineer.post("/api/orders", json=payload)
    assert resp.status_code == 400, resp.text
    assert tip in body(resp)["msg"]


def test_create_then_query(engineer):
    """TC_ORD_008 / BR-10：跨接口一致性 —— 新建后详情与列表都要能查到。"""
    new_id = body(engineer.post("/api/orders", json=VALID_PAYLOAD))["data"]["id"]
    detail = body(engineer.get("/api/orders/%d" % new_id))["data"]
    assert detail["title"] == VALID_PAYLOAD["title"]
    listing = body(engineer.get("/api/orders?keyword=DEV-1009"))["data"]
    assert listing["total"] == 1
    assert listing["list"][0]["id"] == new_id


# ---------------------------------------------------------------- TC_STA
@pytest.mark.smoke
def test_status_flow(engineer):
    """TC_STA_001/002/003：状态按 open → processing → closed 推进，且详情同步。"""
    resp = engineer.patch("/api/orders/1/status", json={"status": "processing"})
    assert resp.status_code == 200, resp.text
    assert body(engineer.get("/api/orders/1"))["data"]["status"] == "processing"
    resp = engineer.patch("/api/orders/1/status", json={"status": "closed"})
    assert resp.status_code == 200, resp.text
    assert body(engineer.get("/api/orders/1"))["data"]["status"] == "closed"


@pytest.mark.parametrize("order_id,target", [
    (1, "closed"),        # 跨级
    (2, "open"),          # 目标状态非法
    (2, "processing"),    # 回退 / 重复流转
    (1, "done"),          # 目标状态不存在
])
def test_illegal_transition(engineer, order_id, target):
    """TC_STA_004：所有非法流转都应 400。"""
    resp = engineer.patch("/api/orders/%d/status" % order_id,
                          json={"status": target})
    assert resp.status_code == 400, resp.text


# ---------------------------------------------------------------- TC_QRY
@pytest.mark.smoke
def test_page_structure(admin):
    """TC_QRY_001：分页返回体结构与数值正确。"""
    data = body(admin.get("/api/orders?page=1&size=2"))["data"]
    assert data["total"] == 6
    assert data["pages"] == 3
    assert data["page"] == 1
    assert len(data["list"]) == 2


def test_page_no_duplicate(admin):
    """TC_QRY_005：分页不重不漏 —— 各页 id 集合大小 == total。"""
    ids = []
    for page in (1, 2, 3):
        rows = body(admin.get("/api/orders?page=%d&size=2" % page))["data"]["list"]
        ids.extend(o["id"] for o in rows)
    assert len(ids) == 6
    assert len(set(ids)) == 6


@pytest.mark.parametrize("query", ["page=0", "page=abc", "page=-1"])
def test_invalid_page(admin, query):
    """TC_QRY_004：page 非法应 400。"""
    assert admin.get("/api/orders?" + query).status_code == 400


def test_status_filter(admin):
    """BR-17 / BR-20：状态过滤生效，且列表里每条都符合。"""
    data = body(admin.get("/api/orders?status=open&size=50"))["data"]
    assert data["total"] == 3
    assert all(o["status"] == "open" for o in data["list"])


# ---------------------------------------------------------------- TC_PERM
@pytest.mark.smoke
def test_engineer_cannot_view_others(engineer):
    """TC_PERM_001：工程师查看他人详情应 403。"""
    assert engineer.get("/api/orders/3").status_code == 403


def test_engineer_list_only_self(engineer):
    """TC_PERM_004：列表只返回本人创建的工单。"""
    data = body(engineer.get("/api/orders?size=50"))["data"]
    assert data["total"] == 3
    assert all(o["created_by"] == "engineer" for o in data["list"])


def test_admin_can_delete(admin):
    """BR-03 正向：管理员可以删除。"""
    resp = admin.delete("/api/orders/1")
    assert resp.status_code == 200
    assert admin.get("/api/orders/1").status_code == 404
