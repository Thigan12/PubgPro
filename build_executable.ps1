
# Remove old build artifacts to prevent corruption
if (Test-Path -Path "build") { Remove-Item -Path "build" -Recurse -Force }
if (Test-Path -Path "dist") { Remove-Item -Path "dist" -Recurse -Force }

# Install/Upgrade PyInstaller and dependencies
pip install --upgrade pyinstaller setuptools

# Run PyInstaller with --clean and explicit module collection
# --noconfirm: overwrite output directory
# --onefile: bundle into single exe
# --windowed: no console window
# --name: executable name
# --add-data: include assets
# --icon: set application icon
# --clean: clean cache
# --collect-all: Ensure all parts of problematic packages are included
python -m PyInstaller --noconfirm --onefile --windowed --clean `
    --name "Pubg Pro" `
    --add-data "assets;assets" `
    --icon "assets/icons/logo.ico" `
    --hidden-import "pyexpat" `
    --collect-all "adbutils" `
    --collect-all "GPUtil" `
    main.py

Write-Host "Build complete. Executable is in dist/Pubg Pro.exe"
