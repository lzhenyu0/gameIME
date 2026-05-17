# 游戏中文输入中转器实现计划

> **给执行者：** 按 TDD 执行。每个任务先写测试，再实现，再验证并提交。

**目标:** 按 Enter 呼出外部输入盒，使用系统原生输入法输入中文，再自动粘贴并发送到 DOTA2 聊天框。

**架构:** 全局键盘监听只观察 Enter，不拦截第一次 Enter。输入盒提交后通过剪贴板和 Win32 `SendInput` 把文本送回游戏。

**技术栈:** Python、PySide6、ctypes、pytest、PyInstaller。

---

## 任务 1：聊天中转状态机

- [ ] 新增 `tests/test_chat_relay.py`。
- [ ] 新增 `src/gameime/core/chat_relay.py`。
- [ ] 覆盖目标窗口 Enter、非目标窗口 Enter、提交空文本、提交有效文本、取消。
- [ ] 提交：`添加聊天输入中转状态机`

## 任务 2：输入盒和发送器

- [ ] 新增 `ui/input_window.py`。
- [ ] 新增 `win32/input_sender.py`。
- [ ] 扩展 `user32.py`，支持激活窗口和发送组合键。
- [ ] 提交：`添加游戏聊天输入盒`

## 任务 3：全局 Enter 监听和应用接线

- [ ] 新增 `win32/keyboard_hook.py`。
- [ ] 修改 `app.py`，移除默认 IME 探测展示流程。
- [ ] 更新 README 和打包验证。
- [ ] 提交：`接入 Enter 呼出聊天输入盒`
