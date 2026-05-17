# 游戏输入法悬浮候选框

这是一个 Windows Python 工具，用独立透明悬浮窗尝试解决 DOTA2 等游戏中中文输入法候选框不显示的问题。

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

## 验证与打包

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m ruff check .
.\scripts\build_exe.ps1
```
