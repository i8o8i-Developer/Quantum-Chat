import sys
import os
import asyncio
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from qasync import QEventLoop
from FrontEnd.MainWindow import MainWindow
from Config import Config

def Main():
    """
    Main Function To Initialize And Run The Application
    Sets Up The Qt Application With Retro Styling
    """
    # Create The Qt Application Instance
    App = QApplication(sys.argv)

    # Set Application Properties
    App.setApplicationName(Config.AppName)
    App.setApplicationVersion(Config.AppVersion)
    App.setOrganizationName(Config.OrganizationName)

    # Load Retro CSS Styling
    RetroCssPath = os.path.join(os.path.dirname(__file__), 'FrontEnd', 'RetroQt.css')
    if os.path.exists(RetroCssPath):
        with open(RetroCssPath, 'r') as CssFile:
            RetroStyle = CssFile.read()
            App.setStyleSheet(RetroStyle)

    # Create And Show The Main Window
    MainWindowInstance = MainWindow()
    MainWindowInstance.show()

    # Start The Event Loop
    Loop = QEventLoop(App)
    asyncio.set_event_loop(Loop)

    with Loop:
        sys.exit(Loop.run_forever())

if __name__ == "__main__":
    Main()