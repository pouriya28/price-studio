$ErrorActionPreference = "Stop"
$py = ".venv\Scripts\python.exe"

function Check { if ($LASTEXITCODE -ne 0) { throw "Build step failed" } }

& $py -m pip install "pyinstaller>=6.16" pillow; Check
& $py -m pytest; Check

New-Item -ItemType Directory -Force build | Out-Null
& $py -c "from PIL import Image; Image.open('price_studio/assets/icon.png').save('build/icon.ico', sizes=[(16,16),(32,32),(48,48),(256,256)])"; Check

& $py -m PyInstaller --noconfirm --clean --windowed --onedir --noupx --name PriceStudio `
    --icon build\icon.ico --add-data "price_studio/assets;price_studio/assets" run.py; Check

$iscc = Get-ChildItem "${env:ProgramFiles(x86)}\Inno Setup*\ISCC.exe",
    "$env:ProgramFiles\Inno Setup*\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup*\ISCC.exe" -ErrorAction SilentlyContinue |
    Select-Object -First 1
if (-not $iscc) { throw "Inno Setup not found" }
& $iscc.FullName installer.iss; Check