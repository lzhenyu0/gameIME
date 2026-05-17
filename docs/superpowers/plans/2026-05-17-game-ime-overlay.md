# 游戏输入法悬浮候选框实现计划

> **给执行者：** 按任务顺序逐项实现。步骤使用复选框语法，便于追踪进度。

**目标:** 构建 Python 独立 exe MVP，在 DOTA2 等游戏外部显示中文输入法组合串和候选词悬浮窗。

**架构:** 使用 PySide6 创建透明置顶窗口，使用 `ctypes` 封装 Win32 `user32` 与 `imm32`。核心逻辑保持纯 Python 数据模型，先用单元测试保护解析和显示决策。

**技术栈:** Python 3.14、PySide6、ctypes、pytest、ruff、PyInstaller。

---

## 文件结构

- `pyproject.toml`：项目元数据、依赖、pytest 和 ruff 配置。
- `.gitignore`：忽略虚拟环境、缓存、构建产物和日志。
- `README.md`：运行、调试、打包和 DOTA2 使用说明。
- `src/gameime/`：应用源码包。
- `tests/`：单元测试。
- `scripts/build_exe.ps1`：Windows 打包脚本。

## 任务 1：项目骨架和环境

- [ ] 创建 Python 包结构、`pyproject.toml`、`.gitignore`、README 初稿。
- [ ] 创建 `.venv` 并安装开发依赖。
- [ ] 运行 `pytest`，确认测试框架可执行。
- [ ] 提交：`初始化 Python 项目骨架`

## 任务 2：状态模型

- [ ] 先写 `tests/test_overlay_state.py`，覆盖显示/隐藏决策。
- [ ] 实现 `src/gameime/core/overlay_state.py`。
- [ ] 运行相关测试，确认通过。
- [ ] 提交：`添加候选框状态模型`

## 任务 3：Win32 基础封装

- [ ] 先写 `tests/test_window_filter.py`，覆盖目标进程过滤规则。
- [ ] 实现 `win32/constants.py`、`win32/user32.py` 和 `core/window_tracker.py`。
- [ ] 对不可测的真实 Win32 调用保留薄封装，业务判断放在可测函数中。
- [ ] 提交：`添加窗口追踪基础能力`

## 任务 4：IMM32 读取和候选词解析

- [ ] 先写 `tests/test_ime_parser.py`，用构造的二进制候选词列表验证解析。
- [ ] 实现 `win32/imm32.py` 和 `core/ime_probe.py`。
- [ ] 空上下文、空组合串、空候选词都返回诊断状态。
- [ ] 提交：`添加输入法状态探测`

## 任务 5：悬浮窗界面

- [ ] 实现 `ui/candidate_view.py` 和 `ui/overlay_window.py`。
- [ ] 设置无边框、透明背景、置顶、鼠标穿透、不激活。
- [ ] 在调试状态下显示诊断文本。
- [ ] 提交：`添加透明候选框窗口`

## 任务 6：应用入口与打包

- [ ] 实现 `app.py`、日志、配置和定时刷新循环。
- [ ] 添加 `scripts/build_exe.ps1`。
- [ ] 运行 `pytest`、`ruff check` 和 PyInstaller 打包。
- [ ] 提交：`完成游戏输入法悬浮窗 MVP`
