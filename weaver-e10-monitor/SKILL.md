---
name: weaver-e10-monitor
description: "泛微 E-cology 10.0 全量安全补丁监控。定时检查泛微官方安全下载页，检测到 E10 全量补丁版本更新时通过企业微信机器人发送通知。包含可复用的 Python 监控脚本。"
agent_created: true
---

# 泛微 E-cology 10.0 全量安全补丁监控 Skill

监控泛微 E-cology 10.0 安全下载页面，当全量安全补丁版本更新时，自动通过企业微信机器人发送通知。

## 适用场景

- 用户需要监控泛微 OA（E-cology 10.0）的安全补丁更新
- 用户希望在版本更新时通过企业微信收到通知
- 用户需要定时（如每天）自动检查更新

## 使用方法

### 内置脚本

Skill 内嵌了可直接运行的 Python 监控脚本：

**路径：** `scripts/monitor_weaver_e10.py`

**脚本功能：**
1. 抓取泛微安全下载页 HTML
2. 解析 `patch-grid-main` 区域中的 E10 全量补丁卡片
3. 提取版本号（格式 vYYYYMMDD）和发布日期
4. 与本地的状态文件 (`.weaver_e10_state.json`) 中的版本对比
5. 发现新版本时，通过企业微信机器人发送 Markdown 格式通知

**前置条件：**
- Python 3.10+
- 依赖包：`requests`, `beautifulsoup4`, `lxml`
- 企业微信群机器人 Webhook URL

### 配置步骤

1. 获取企业微信群机器人的 Webhook URL
   - 企业微信 → 群设置 → 群机器人 → 添加机器人 → 复制 Webhook

2. 修改脚本中的配置参数
   ```python
   WECOM_WEBHOOK_URL = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY_HERE"
   ```

3. 手动运行测试
   ```bash
   python scripts/monitor_weaver_e10.py
   ```

### 定时任务设置

通过 Windows 计划任务实现每日自动运行。

创建计划任务时需指定：
- **执行程序：** Python 解释器路径
- **参数：** `monitor_weaver_e10.py` 的绝对路径
- **起始位置：** 脚本所在目录（确保状态文件在同一目录）
- **执行频率：** 建议每天 1 次（如上午 9:00）

### 通知格式

企业微信通知内容包含：
- 产品名称（E-cology 10.0）
- 更新类型（全量安全补丁）
- 旧版本号与新版本号
- 发布日期
- 下载链接

### 效果演示

当脚本检测到版本从 v20251201 变为 v20260312 时，企业微信将收到如下 Markdown 消息：

```
## [安全更新] E-cology 10.0 全量补丁更新

**产品：** E-cology 10.0
**更新类型：** 全量安全补丁

**旧版本：** v20251201
**新版本：** v20260312
**发布日期：** 2026-03-12

> 前往下载页
> 监控时间：2026-06-05 11:00
```

### 状态文件

脚本会在自身同级目录下生成 `.weaver_e10_state.json`，用于记录上次检测到的版本号，避免重复通知。

### 版本格式说明

E-cology 10.0 的版本号采用日期编码格式：`vYYYYMMDD`（如 v20260312），与 E-cology 9.0 的 v10.xx 格式不同，请勿将两个脚本的状态文件混淆。
