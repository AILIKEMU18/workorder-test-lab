# -*- coding: utf-8 -*-
"""
TC_UI 浏览器自动化（Selenium 示范，默认跳过）

为什么默认跳过：UI 自动化依赖浏览器和驱动，最容易因为环境而非代码报错。
接口用例不受影响，先把接口跑绿，再单独开 UI。

开启方式：
    pip install selenium
    RUN_UI=1 python -m pytest testcases/ui/test_login_ui.py -v

如果驱动下载失败（网络/代理），在 conftest 或本文件里手动指定驱动路径即可，
不影响其他部分的学习。
"""
import os

import pytest

RUN_UI = os.environ.get("RUN_UI") == "1"

pytestmark = [
    pytest.mark.ui,
    pytest.mark.skipif(not RUN_UI, reason="默认跳过；需要时加 RUN_UI=1 并确保已 pip install selenium"),
]


@pytest.fixture
def driver():
    """启动无头 Edge。Selenium 4.6+ 会自动匹配驱动，无需手动下载。"""
    from selenium import webdriver
    from selenium.webdriver.edge.options import Options as EdgeOptions

    options = EdgeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    browser = webdriver.Edge(options=options)
    browser.implicitly_wait(3)
    yield browser
    browser.quit()


def _login(browser, base_url, username, password):
    from selenium.webdriver.common.by import By

    browser.get(base_url + "/")
    browser.find_element(By.ID, "username").clear()
    browser.find_element(By.ID, "username").send_keys(username)
    browser.find_element(By.ID, "password").clear()
    browser.find_element(By.ID, "password").send_keys(password)
    browser.find_element(By.ID, "login-btn").click()


@pytest.mark.smoke
def test_ui_001_login_success(driver, base_url):
    """TC_UI_001：正确账号登录后进入主界面，且列表只显示本人 3 条工单。"""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    _login(driver, base_url, "engineer", "eng123")
    panel = WebDriverWait(driver, 5).until(
        EC.visibility_of_element_located((By.ID, "main-panel")))
    assert panel.is_displayed()
    assert not driver.find_element(By.ID, "login-panel").is_displayed()
    assert "李工" in driver.find_element(By.ID, "user-info").text
    rows = driver.find_elements(By.CSS_SELECTOR, "#order-tbody tr")
    assert len(rows) == 3, "工程师只应看到本人创建的 3 条"


def test_ui_002_login_fail(driver, base_url):
    """TC_UI_002：密码错误时给出提示，且不进入主界面。"""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    _login(driver, base_url, "engineer", "wrong123")
    msg = WebDriverWait(driver, 5).until(
        lambda d: d.find_element(By.ID, "msg").text)
    assert "登录失败" in msg
    assert not driver.find_element(By.ID, "main-panel").is_displayed()


def test_ui_003_create_order(driver, base_url):
    """TC_UI_003：新建工单后列表出现新标题（端到端主流程）。"""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    _login(driver, base_url, "engineer", "eng123")
    WebDriverWait(driver, 5).until(
        lambda d: d.find_element(By.ID, "main-panel").is_displayed())
    field = driver.find_element(By.ID, "new-title")
    field.clear()
    field.send_keys("UI自动化创建的工单")
    driver.find_element(By.ID, "create-btn").click()
    WebDriverWait(driver, 5).until(
        lambda d: "创建成功" in d.find_element(By.ID, "msg").text)
    table_text = driver.find_element(By.ID, "order-table").text
    assert "UI自动化创建的工单" in table_text
