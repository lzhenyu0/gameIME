# 聊天中转焦点修复记录

## 问题

输入盒内按 Enter 提交后，游戏会出现约 1 秒卡顿，并且提交用的 Enter 有概率再次触发全局监听，导致焦点没有稳定回到游戏聊天框。

## 根因

- `GameTextSender.send_text()` 在 Qt 主线程里执行多次 `sleep`，提交期间事件循环被阻塞。
- 用户按下的物理 Enter 或程序发送的 Enter 可能在提交流程结束后才被全局钩子处理，此时输入盒已隐藏、游戏已回到前台，于是被误判成“玩家又按了一次游戏 Enter”。

## 修复策略

- 使用显式焦点状态机管理 `IDLE`、`OPEN_SCHEDULED`、`INPUT_ACTIVE`、`FOCUS_LOST_PENDING`、`SENDING`、`CANCELING`。
- 输入盒延迟打开前重新校验前台窗口，避免玩家切窗后仍弹出输入盒。
- 失焦后延迟 50ms 再判定目标窗口，避免 IME 候选窗或系统焦点抖动误触取消。
- 点击回原游戏时关闭输入盒并发送 Escape；切到非游戏窗口时只关闭输入盒，不抢焦点。
- 发送期间在状态机里标记 `SENDING`，全局 Enter 和失焦事件直接忽略。
- 将提交流程拆成事件循环里的定时步骤：激活游戏 → 延迟检查前台 → Ctrl+V → 延迟 Enter → 延迟恢复剪贴板。
- 低级键盘钩子同时忽略 `LLKHF_INJECTED` 和 `LLKHF_LOWER_IL_INJECTED`。
- 异步发送使用 generation token，旧 timer 回调不能污染新发送任务。
- 恢复剪贴板前确认剪贴板仍是本工具写入的文本，避免覆盖用户后续复制内容。
- 发送和取消前使用 `IsWindow` 校验目标窗口，避免对失效 hwnd 发送按键。
- 输入盒首次呼出时使用 Win32 原生激活窗口，并安排短延迟焦点重试；输入盒关闭或隐藏后，旧重试会自动失效，避免重新抢焦点。

## 后续行为补充

- 输入盒打开后，如果玩家用鼠标点回游戏导致输入盒窗口失活，输入盒会自动关闭并取消当前游戏聊天。
- 程序主动隐藏输入盒执行提交时，不触发失焦取消，避免和正常发送流程冲突。
- 程序刚启动后的第一次输入盒呼出，会比普通 Qt 激活多一次原生前台请求，以解决首次窗口尚未被 Windows 接受为前台窗口时无法输入的问题。

## 最终状态流

```text
IDLE
  -> OPEN_SCHEDULED
  -> INPUT_ACTIVE
  -> SENDING -> IDLE
  -> CANCELING -> IDLE

INPUT_ACTIVE
  -> FOCUS_LOST_PENDING
  -> INPUT_ACTIVE 或 CANCELING 或 IDLE
```
