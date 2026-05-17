# 游戏中文输入中转器

这是一个 Windows Python 工具，用外部输入盒解决 DOTA2 等游戏中中文输入法候选框不显示的问题。

## 工作方式

```text
在游戏里按 Enter
        ↓
游戏打开自己的聊天框
        ↓
工具延迟弹出外部输入盒
        ↓
使用系统输入法输入中文
        ↓
在输入盒按 Enter
        ↓
自动粘贴到游戏并发送
```

## 运行方式

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\python -m gameime.app
```

## 使用建议

- 优先把 DOTA2 设置为无边框窗口或窗口化全屏。
- 真实独占全屏不保证普通桌面悬浮窗可以覆盖到游戏画面。
- 本工具不注入游戏进程，不 Hook 图形 API，不读写游戏内存。
- 外部输入盒会短暂获取焦点，这是使用系统原生输入法的必要条件。
- 输入盒默认水平居中，垂直位置靠近游戏窗口底部上方约五分之一处。
- 在输入盒里按 `Esc` 会取消输入，并尝试关闭游戏聊天框。
- 输入盒出现前如果你切到其他窗口，输入盒不会继续弹出。
- 输入盒打开后点击回原游戏，会关闭输入盒并尝试关闭游戏聊天框。
- 输入盒打开后切到浏览器、聊天软件或桌面，只关闭输入盒，不强行抢回游戏焦点。
- 提交失败时会恢复输入盒，方便你重新提交；发送期间不会重复响应 Enter。

## 验证与打包

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m ruff check .
.\scripts\build_exe.ps1
```
