# 游戏输入法悬浮候选框设计规格

## 目标

构建一个 Python 打包的 Windows 独立 exe，用外部透明悬浮窗解决 DOTA2 等游戏中中文输入法候选框不显示的问题。

## 核心边界

- 不注入游戏进程。
- 不 Hook DirectX、Vulkan、OpenGL 或图形驱动链路。
- 不读取或修改游戏内存。
- 第一版固定使用 Python，不迁移到 C#。
- 优先支持无边框窗口 / 窗口化全屏；独占全屏只作为兼容性观察项。

## MVP 成功标准

- 能启动一个透明、置顶、鼠标穿透、不抢焦点的悬浮窗。
- 能识别当前前台窗口是否属于配置中的目标进程。
- 能通过 Windows IMM32 API 尝试读取组合串和候选词。
- 读不到候选词时，能输出明确诊断日志，而不是静默失败。
- 能通过 PyInstaller 打包为单文件 exe。

## 架构

```text
[目标游戏窗口]
        ↓
[WindowTracker] 读取前台窗口、焦点 HWND、进程名、窗口矩形
        ↓
[IMEProbe] 调用 ImmGetContext / ImmGetCompositionStringW / ImmGetCandidateListW
        ↓
[OverlayState] 归一化组合串、候选词、选中项、诊断信息
        ↓
[OverlayWindow] PySide6 透明置顶渲染
```

## 模块职责

- `config.py`：集中管理目标进程、刷新间隔、悬浮窗样式、调试开关。
- `logging_setup.py`：初始化文件日志和控制台日志。
- `win32/constants.py`：保存 Win32 常量，避免魔法数字散落。
- `win32/user32.py`：封装窗口、线程、进程、窗口样式相关 API。
- `win32/imm32.py`：封装 IMM32 API 和候选词结构解析。
- `core/window_tracker.py`：生成当前前台窗口快照。
- `core/ime_probe.py`：根据窗口快照读取输入法状态。
- `core/overlay_state.py`：纯数据模型和显示决策，便于单测。
- `ui/overlay_window.py`：创建透明悬浮窗并应用扩展样式。
- `app.py`：程序入口，连接定时器、窗口追踪、IME 探测和 UI。

## 数据流与异常处理

- 定时器以 30ms 左右刷新，避免过高 CPU 占用。
- 前台进程不在白名单时隐藏悬浮窗。
- Win32 API 调用失败时返回诊断状态，并写入 debug 日志。
- `ImmGetContext` 返回空时不崩溃，记录 `IME context unavailable`。
- 候选词为空但组合串存在时仍显示组合串，方便判断是候选词读取失败还是输入法未展开候选。

## 测试与打包

- 单元测试覆盖状态模型、候选词结构解析、窗口过滤逻辑。
- UI 和真实 DOTA2 场景作为手动验证项。
- 使用 `venv + pip` 管理依赖，使用 `PyInstaller --onefile --windowed` 打包。
- 日志默认写入用户目录下 `gameime.log`，便于复盘兼容性问题。
