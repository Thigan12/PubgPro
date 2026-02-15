import ctypes
import sys
from datetime import datetime
from pathlib import Path
from src.ui_functions import Window, QtWidgets
from src.update import UpdateWindow
from PyQt5 import QtCore
from os import environ

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

if not is_admin():
    # Re-run the program with admin rights
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

APP_NAME = "Pubg Pro"
APP_VERSION = ""
FULL_APP_NAME = f"{APP_NAME} - by Thigan"
ctypes.windll.kernel32.SetConsoleTitleW(FULL_APP_NAME)


def run_application():
    """
    Run the main GUI application.
    """
    from src.splash import SplashScreen
    
    splash = SplashScreen()
    splash.show()
    
    # Run progress
    splash.progress()
    
    # Initialize Main Window
    ui = Window(APP_NAME, APP_VERSION)
    
    # Close Splash and Show Main Window
    splash.close()
    ui.show()
    
    app.exec_()



if __name__ == "__main__":
    print("[#] Starting the GUI app")

    def suppress_qt_warnings():
        DS = "1.5"

        scaleFactor = str(ctypes.windll.shcore.GetScaleFactorForDevice(0) / 100)
        if float(scaleFactor) > float(DS):
            scaleFactor = DS

        environ["QT_DEVICE_PIXEL_RATIO"] = "0"
        environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "0"
        environ["QT_SCALE_FACTOR"] = "1"
        environ["QT_SCREEN_SCALE_FACTORS"] = scaleFactor


    suppress_qt_warnings()

    if hasattr(QtCore.Qt, 'AA_EnableHighDpiScaling'):
        QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)

    if hasattr(QtCore.Qt, 'AA_UseHighDpiPixmaps'):
        QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    try:
        app = QtWidgets.QApplication(sys.argv)

        update = UpdateWindow()
        update.check_for_updates(APP_VERSION)

        if update.is_update_available():
            update.show()
            if app.exec_() == 0:
                run_application()
        else:
            run_application()
    except Exception as e:
        with open(f"{Path.cwd()}/error.log", "a") as f:
            f.write(f"-------------------{datetime.now()}-------------------\n")
            f.write(f"CRASH_ERR: {e}\n")
