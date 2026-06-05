#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
泛微 E-cology 9.0 全量安全补丁监控脚本
========================================
监控 https://www.weaver.com.cn/cs/securityDownload.html
只关注 E9 全量安全补丁版本变更，通过企业微信机器人通知。

使用方法：
    1. 获取企业微信群机器人 Webhook URL（群设置 > 群机器人 > 添加）
    2. 将下方 WECOM_WEBHOOK_URL 替换为你的机器人地址
    3. 手动运行：python monitor_weaver_e9.py
    4. 设置定时任务（建议每天一次）
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# ════════════════════════════════════════
#  配置区（请修改 WECOM_WEBHOOK_URL）
# ════════════════════════════════════════
WECOM_WEBHOOK_URL = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=6dbf7d3b-1a8b-4d50-afd8-8b85729748ac"

# 状态文件（存储上一轮已知版本）
STATE_FILE = Path(__file__).parent / ".weaver_e9_state.json"

REQUEST_TIMEOUT = 20
MONITOR_URL = "https://www.weaver.com.cn/cs/securityDownload.html"

# ════════════════════════════════════════


def log(msg: str):
    """带时间戳的日志输出"""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        print(f"[{ts}] {msg}")
    except UnicodeEncodeError:
        safe = msg.encode("utf-8", errors="replace").decode("utf-8")
        print(f"[{ts}] {safe}")


def fetch_page(url: str) -> str | None:
    """获取页面 HTML"""
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/130.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        r = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
        r.encoding = "utf-8"
        r.raise_for_status()
        return r.text
    except requests.RequestException as e:
        log(f"[失败] 请求页面失败: {e}")
        return None


def parse_e9_full_patch(html: str) -> dict | None:
    """
    解析页面，提取 E9 全量安全补丁版本和日期。
    返回: { "version": "v10.79", "date": "2025-09-25" }
    """
    soup = BeautifulSoup(html, "html.parser")
    grid = soup.find("div", class_="patch-grid-main")
    if not grid:
        log("[失败] 页面中未找到 patch-grid-main 区域")
        return None

    for card in grid.find_all("div", class_="dl-card"):
        text = card.get_text(separator="|", strip=True)
        # 匹配 E9 全量补丁卡片
        if "E9" in text and ("E-cology 9" in text or "Ecology 9" in text):
            # 提取版本号
            badge = card.find("div", class_="ver-badge")
            ver_text = badge.get_text(strip=True) if badge else ""
            ver_match = re.search(r"v[\d.]+", ver_text)
            version = ver_match.group(0) if ver_match else ver_text.strip()

            # 提取日期
            date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
            date = date_match.group(1) if date_match else ""

            return {"version": version, "date": date}

    log("[失败] 未找到 E9 全量补丁信息")
    return None


def load_state() -> dict:
    """加载已保存的状态"""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            log(f"[警告] 状态文件读取失败，将重新初始化: {e}")
    return {}


def save_state(state: dict):
    """保存状态到文件"""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    log(f"[成功] 状态已保存")


def send_wecom_notification(version: str, date: str, old_version: str):
    """通过企业微信机器人发送 Markdown 通知"""
    if "YOUR_KEY_HERE" in WECOM_WEBHOOK_URL or not WECOM_WEBHOOK_URL:
        log("[警告] 企业微信 Webhook 未配置，跳过通知")
        return False

    content = (
        f"**产品：** E-cology 9.0\n"
        f"**更新类型：** 全量安全补丁\n\n"
        f"**旧版本：** {old_version}\n"
        f"**新版本：** {version}\n"
        f"**发布日期：** {date}\n\n"
        f"> [前往下载页]({MONITOR_URL})\n"
        f"> 监控时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )

    payload = {
        "msgtype": "markdown",
        "markdown": {"content": f"## [安全更新] E-cology 9.0 全量补丁更新\n\n{content}"},
    }

    try:
        r = requests.post(WECOM_WEBHOOK_URL, json=payload, timeout=10)
        result = r.json()
        if result.get("errcode") == 0:
            log("[成功] 企业微信通知已发送")
            return True
        else:
            log(f"[失败] 企业微信通知发送失败: {result}")
            return False
    except requests.RequestException as e:
        log(f"[失败] 企业微信通知请求异常: {e}")
        return False


def check_and_notify():
    """主流程：获取页面 -> 解析版本 -> 对比 -> 通知"""
    log(f"[监控] 开始检查 E9 全量安全补丁")
    html = fetch_page(MONITOR_URL)
    if not html:
        return 1

    patch = parse_e9_full_patch(html)
    if not patch:
        return 1

    current_version = patch["version"]
    current_date = patch["date"]
    log(f"[状态] 当前全量补丁版本: {current_version} ({current_date})")

    state = load_state()
    known_version = state.get("version", "")

    if known_version and current_version != known_version:
        # 有更新 - 发送通知
        log(f"[警报] 版本变更: {known_version} -> {current_version}")
        send_wecom_notification(current_version, current_date, known_version)
    elif known_version:
        log("[成功] 版本无变化，无需通知")
    else:
        log(f"[记录] 首次运行，记录初始版本: {current_version}")

    # 更新状态
    state["version"] = current_version
    state["date"] = current_date
    state["last_check"] = datetime.now().isoformat()
    save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(check_and_notify())
