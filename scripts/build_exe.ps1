$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Spec = Join-Path $Root "scripts\gameime.spec"

if (-not (Test-Path $Python)) {
    throw "未找到虚拟环境，请先运行 python -m venv .venv 并安装依赖。"
}

if (-not (Test-Path $Spec)) {
    throw "未找到 PyInstaller 配置文件：$Spec"
}

Push-Location $Root
try {
    & $Python -m PyInstaller `
        --noconfirm `
        --clean `
        $Spec
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller 打包失败，退出码=$LASTEXITCODE"
    }
}
finally {
    Pop-Location
}
