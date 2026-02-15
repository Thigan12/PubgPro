import winreg
import os

def get_local_reg(name, path="AppMarket"):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            rf'SOFTWARE\WOW6432Node\Tencent\MobileGamePC\{path}') as registry_key:
            value, regtype = winreg.QueryValueEx(registry_key, name)
            return value
    except OSError:
        return None

ui_path = get_local_reg('InstallPath', path='UI')
market_path = get_local_reg('InstallPath', path='AppMarket')

print(f"UI Path: {ui_path}")
print(f"Market Path: {market_path}")

if ui_path:
    parent = os.path.dirname(ui_path)
    print(f"Gameloop Parent: {parent}")
    # Search for tvm in parent
    for root, dirs, files in os.walk(parent):
        if 'tvm' in root.lower():
            print(f"Found TVM: {root}")
            for f in files:
                if 'script' in f.lower():
                    print(f"Found Script file: {os.path.join(root, f)}")
