param(
    [string]$PythonExe = "py"
)

$ErrorActionPreference = "Stop"

function Write-Step($message) {
    Write-Host "[+] $message"
}

try {
    Write-Step "Checking if Python command '$PythonExe' exists"
    if (-not (Get-Command $PythonExe -ErrorAction SilentlyContinue)) {
        throw "Hindi mahanap ang '$PythonExe'. Siguraduhing naka-install ang Python at nakalagay sa PATH."
    }

    $pythonVersion = & $PythonExe --version
    Write-Step "Gamit na Python: $pythonVersion"

    $venvPath = Join-Path (Get-Location) ".venv"
    if (-not (Test-Path $venvPath)) {
        Write-Step "Gumagawa ng virtual environment sa $venvPath"
        & $PythonExe -m venv $venvPath
    } else {
        Write-Step "May existing na virtual environment, gagamitin ito"
    }

    $venvPython = Join-Path $venvPath "Scripts\python.exe"
    if (-not (Test-Path $venvPython)) {
        throw "Hindi makita ang $venvPython. Maaaring pumalya ang paglikha ng venv."
    }

    Write-Step "Ina-update ang pip"
    & $venvPython -m pip install --upgrade pip

    Write-Step "Ini-install ang requirements"
    & $venvPython -m pip install -r requirements.txt

    Write-Step "Setup complete. Para patakbuhin ang app:"
    Write-Host "    .\\.venv\\Scripts\\Activate.ps1"
    Write-Host "    python app.py"
}
catch {
    Write-Error $_
    exit 1
}
