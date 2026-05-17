from pathlib import Path


def test_build_script_uses_trimmed_pyinstaller_spec() -> None:
    script = Path("scripts/build_exe.ps1").read_text(encoding="utf-8")

    assert "scripts\\gameime.spec" in script


def test_build_script_fails_when_pyinstaller_fails() -> None:
    script = Path("scripts/build_exe.ps1").read_text(encoding="utf-8")

    assert "$LASTEXITCODE" in script


def test_pyinstaller_spec_resolves_project_root_from_spec_path() -> None:
    spec = Path("scripts/gameime.spec").read_text(encoding="utf-8")

    assert "SPECPATH" in spec
    assert "ENTRY_SCRIPT" in spec


def test_pyinstaller_spec_excludes_unused_qt_payloads() -> None:
    spec = Path("scripts/gameime.spec").read_text(encoding="utf-8")

    assert r"PySide6\\opengl32sw.dll" in spec
    assert r"PySide6\\Qt6Quick.dll" in spec
    assert r"PySide6\\Qt6Qml.dll" in spec
    assert r"PySide6\\Qt6Pdf.dll" in spec
    assert r"PySide6\\plugins\\platforms\\qwindows.dll" not in spec
