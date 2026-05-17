# 聊天中转焦点加固实现计划

> **给执行者：** 必须按 TDD 执行。每个任务先写失败测试，再实现，再验证并提交。本文只规划焦点流和异常交互，不引入输入法候选词、不注入游戏、不 Hook 图形 API。

**目标:** 让游戏聊天输入中转在真实玩家交互下保持可预测：该打开时打开，该关闭时关闭，该提交时只提交一次，不因为焦点抖动、用户切窗、目标窗口变化或异步回调产生误操作。

**架构:** 以 `ChatRelayState` 作为唯一业务状态源，把“输入盒是否显示”“是否正在发送”“是否等待打开”“是否等待失焦判定”都收敛成明确状态。UI 只上报事件，Win32 层只执行动作，`app.py` 负责按状态机调度。

**技术栈:** Python 3.14、PySide6、ctypes Win32、pytest、ruff、PyInstaller。

---

## 当前焦点流程基线

```text
[游戏前台] --玩家 Enter--> [游戏聊天框打开]
      ↓ 全局 Enter 监听
[延迟 120ms] --open_for_target--> [外部输入盒获取焦点]
      ↓
  ┌── 输入中文 + Enter ──> [隐藏输入盒] -> [激活游戏] -> [Ctrl+V] -> [Enter 发送]
  ├── Esc / 空提交 ──────> [关闭输入盒] -> [激活游戏] -> [Escape 关闭游戏聊天]
  └── 点击回游戏 ────────> [输入盒失焦] -> [关闭输入盒] -> [Escape 关闭游戏聊天]
```

这个流程现在能跑通，但还缺少对“延迟窗口”和“焦点抖动”的严格建模。

## 目标状态机

```text
[IDLE]
  ├─ 目标游戏 Enter ───────────────→ [OPEN_SCHEDULED]
  └─ 其他窗口 Enter ───────────────→ [IDLE]

[OPEN_SCHEDULED]
  ├─ 延迟到期且游戏仍是前台 ───────→ [INPUT_ACTIVE]
  ├─ 延迟期间前台已变化 ───────────→ [IDLE]
  └─ 用户再次 Enter / 注入 Enter ──→ [OPEN_SCHEDULED]

[INPUT_ACTIVE]
  ├─ 非空 Enter 提交 ──────────────→ [SENDING]
  ├─ 空 Enter / Esc ───────────────→ [CANCELING]
  ├─ 窗口失活 ────────────────────→ [FOCUS_LOST_PENDING]
  └─ IME 候选窗短暂焦点变化 ───────→ [INPUT_ACTIVE]

[FOCUS_LOST_PENDING]
  ├─ 仍回到原游戏窗口 ─────────────→ [CANCELING]
  ├─ 切到非游戏窗口 ───────────────→ [IDLE]
  └─ 输入盒重新激活 ───────────────→ [INPUT_ACTIVE]

[SENDING]
  ├─ 激活/粘贴/发送成功 ───────────→ [IDLE]
  ├─ 任一步失败 ──────────────────→ [INPUT_ACTIVE]
  └─ 期间 Enter / 失焦事件 ────────→ [SENDING]

[CANCELING]
  ├─ 原游戏仍可用且需要关闭聊天 ───→ [IDLE]
  └─ 原游戏不可用 / 用户切到其他窗 ─→ [IDLE]
```

核心原则：

- `IDLE` 之外的任何全局 Enter 都不能创建新的输入盒。
- `OPEN_SCHEDULED` 必须有 token，延迟回调只能打开当前 token 对应的输入盒。
- `FOCUS_LOST_PENDING` 不是立即取消；必须延迟一个很短窗口再判定，避免 IME 候选窗或系统焦点抖动误触。
- `SENDING` 期间所有 UI 失焦事件都只记录日志，不改变发送流程。

## 需要覆盖的用户与异常交互

1. 玩家在游戏中按 Enter 后，120ms 内又 Alt+Tab 到浏览器。
   - 预期：不再打开输入盒，状态回到 `IDLE`。
   - 原因：输入盒只服务于原游戏聊天，不应该跨窗口弹出。

2. 玩家打开输入盒后，用鼠标点回原游戏。
   - 预期：输入盒关闭，原游戏聊天框被 Escape 关闭，状态回到 `IDLE`。
   - 原因：用户明确放弃外部输入盒，游戏应该恢复干净状态。

3. 玩家打开输入盒后，用鼠标点到微信、浏览器或桌面。
   - 预期：输入盒关闭，状态回到 `IDLE`，但不强行激活游戏。
   - 原因：不能抢走用户主动切换到其他窗口的焦点。

4. 中文输入过程中 IME 候选窗出现或短暂抢焦点。
   - 预期：输入盒继续保持，不触发取消。
   - 原因：候选窗是输入过程的一部分，不是用户取消。

5. 输入盒中按 Enter 提交后，用户继续快速按键或点击。
   - 预期：发送流程只执行一次；全局 Enter、失焦和重复提交都被 `SENDING` 吸收。
   - 原因：提交是事务，不能产生二次打开或二次粘贴。

6. 提交期间用户复制了其他内容。
   - 预期：如果剪贴板仍是本工具写入的文本，则恢复旧剪贴板；如果已变更，则不覆盖用户新剪贴板。
   - 原因：不要为了恢复旧状态破坏用户更晚的操作。

7. 游戏窗口被关闭、崩溃或 hwnd 失效。
   - 预期：不发送按键，关闭输入盒，记录日志，状态回到 `IDLE` 或恢复输入盒等待用户重试。
   - 原因：不能把 Ctrl+V / Enter 发送给错误窗口。

## 文件职责调整

- `src/gameime/core/chat_relay.py`
  - 扩展为显式枚举状态，而不是 `pending_target_hwnd + is_sending` 两个布尔/字段组合。
  - 对外只暴露事件方法：`on_game_enter`、`on_open_timer`、`on_submit`、`on_cancel`、`on_focus_lost`、`on_focus_lost_timer`、`on_send_finished`。

- `src/gameime/app.py`
  - 保持调度层职责：读取前台窗口快照、启动 timer、调用输入盒和发送器。
  - 不直接判断业务状态，只执行状态机返回的 action。

- `src/gameime/ui/input_window.py`
  - 只负责输入盒 UI 和事件上报。
  - `WindowDeactivate` 只上报，不直接等价于取消。

- `src/gameime/win32/input_sender.py`
  - 继续负责异步发送。
  - 增加发送 token 或 generation，避免过期 timer 回调污染新发送任务。

- `src/gameime/win32/user32.py`
  - 增加轻量窗口有效性检查，例如 `IsWindow` 包装。
  - 发送动作前统一校验目标 hwnd。

## 实施任务

### 任务 1：显式焦点状态机

**文件:**
- 修改: `src/gameime/core/chat_relay.py`
- 测试: `tests/test_chat_relay.py`

- [ ] 写失败测试：`OPEN_SCHEDULED` 期间再次 Enter 被忽略。
- [ ] 写失败测试：打开 timer 到期时，如果前台已不是原目标，返回忽略并清空状态。
- [ ] 写失败测试：`SENDING` 期间 `focus_lost` 不会取消发送。
- [ ] 实现 `ChatRelayPhase` 枚举：`IDLE`、`OPEN_SCHEDULED`、`INPUT_ACTIVE`、`FOCUS_LOST_PENDING`、`SENDING`、`CANCELING`。
- [ ] 跑 `.\.venv\Scripts\python -m pytest tests\test_chat_relay.py`。
- [ ] 提交：`加固聊天中转焦点状态机`。

### 任务 2：延迟打开前重新校验前台窗口

**文件:**
- 修改: `src/gameime/app.py`
- 测试: `tests/test_app_focus_flow.py`

- [ ] 写失败测试：Enter 后 timer 到期前切到非目标窗口，不调用 `open_for_target`。
- [ ] 写失败测试：Enter 后 timer 到期时 hwnd 变化，不打开旧输入盒。
- [ ] 在 `QTimer.singleShot` 回调里重新 `capture()`，并把当前 hwnd 交给状态机判断。
- [ ] 跑 `.\.venv\Scripts\python -m pytest tests\test_app_focus_flow.py tests\test_chat_relay.py`。
- [ ] 提交：`校验输入盒延迟打开目标窗口`。

### 任务 3：失焦延迟判定和分流处理

**文件:**
- 修改: `src/gameime/app.py`
- 修改: `src/gameime/ui/input_window.py`
- 测试: `tests/test_input_window.py`
- 测试: `tests/test_app_focus_flow.py`

- [ ] 写失败测试：`WindowDeactivate` 后输入盒重新激活，不取消。
- [ ] 写失败测试：失焦后前台是原游戏，关闭输入盒并发送 Escape。
- [ ] 写失败测试：失焦后前台是非游戏窗口，关闭输入盒但不激活游戏、不发送 Escape。
- [ ] 把 `focus_lost` 改成“请求判定”，由 `app.py` 延迟 30ms 到 80ms 后读取前台窗口。
- [ ] 跑 `.\.venv\Scripts\python -m pytest tests\test_input_window.py tests\test_app_focus_flow.py`。
- [ ] 提交：`区分输入盒失焦目标窗口`。

### 任务 4：发送任务 token 和剪贴板保护

**文件:**
- 修改: `src/gameime/win32/input_sender.py`
- 测试: `tests/test_input_sender.py`

- [ ] 写失败测试：旧发送任务的延迟回调不会结束新任务。
- [ ] 写失败测试：发送期间用户修改剪贴板时，不覆盖用户新剪贴板。
- [ ] 为 `AsyncGameTextSender` 增加 generation token。
- [ ] 恢复剪贴板前检查当前剪贴板是否仍等于本次发送文本。
- [ ] 跑 `.\.venv\Scripts\python -m pytest tests\test_input_sender.py`。
- [ ] 提交：`保护异步发送任务和剪贴板`。

### 任务 5：目标窗口有效性校验

**文件:**
- 修改: `src/gameime/win32/user32.py`
- 修改: `src/gameime/win32/input_sender.py`
- 测试: `tests/test_input_sender.py`
- 测试: `tests/test_user32_input_struct.py`

- [ ] 写失败测试：目标 hwnd 无效时不发送 Ctrl+V / Enter。
- [ ] 写失败测试：取消聊天时目标 hwnd 无效，不发送 Escape。
- [ ] 增加 `is_window(hwnd: int) -> bool`。
- [ ] 在发送和取消前校验 hwnd。
- [ ] 跑 `.\.venv\Scripts\python -m pytest tests\test_input_sender.py tests\test_user32_input_struct.py`。
- [ ] 提交：`校验游戏目标窗口有效性`。

### 任务 6：焦点流程回归验证

**文件:**
- 修改: `README.md`
- 修改: `docs/superpowers/specs/2026-05-17-chat-relay-focus-fix.md`

- [ ] 更新 README 的使用建议：说明点击回游戏、切到其他窗口、提交失败恢复输入盒的预期行为。
- [ ] 更新焦点修复记录，补充最终状态机。
- [ ] 跑 `.\.venv\Scripts\python -m pytest`。
- [ ] 跑 `.\.venv\Scripts\python -m ruff check .`。
- [ ] 跑 `.\scripts\build_exe.ps1`。
- [ ] 冒烟启动 `.\dist\gameime.exe`，确认能启动后关闭进程。
- [ ] 提交：`记录聊天中转焦点行为`。

## 手工验证清单

- [ ] DOTA2 前台按 Enter，输入盒正常出现。
- [ ] 输入盒出现前快速 Alt+Tab，输入盒不应弹出。
- [ ] 输入盒中输入中文并按 Enter，只粘贴并发送一次。
- [ ] 输入盒中按 Esc，游戏聊天框关闭。
- [ ] 输入盒为空按 Enter，游戏聊天框关闭。
- [ ] 输入盒打开后点击回游戏，输入盒关闭，游戏聊天框关闭。
- [ ] 输入盒打开后点击浏览器，不强行拉回游戏。
- [ ] 输入盒打开后使用中文 IME 候选词，不误关闭输入盒。
- [ ] 发送期间连续按 Enter，不重新打开输入盒。
- [ ] 发送期间复制其他内容，不被工具恢复旧剪贴板覆盖。

## 不做的事

- 不实现自建输入法或拼音候选源。
- 不注入游戏进程。
- 不 Hook 图形 API。
- 不通过内存读写判断游戏聊天状态。
- 不为了关闭游戏聊天而在用户切到非游戏窗口时强行抢焦点。
