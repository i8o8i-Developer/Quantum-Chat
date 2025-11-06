# NotificationManager.py
# Manages System Notifications And Alerts
# Provides Desktop Notifications For Events

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction
from Utils.Logger import AppLogger
import platform

class NotificationManager(QObject):
    """
    Notification Manager For System Alerts And Tray Icon
    """
    
    NotificationClicked = pyqtSignal(str)  # Notification ID
    
    def __init__(self, Parent=None):
        super().__init__(Parent)
        self.TrayIcon = None
        self.NotificationHistory = []
        self.InitializeTrayIcon()
    
    def InitializeTrayIcon(self):
        """
        Initialize System Tray Icon With Custom App Icon
        """
        try:
            import os
            IconPath = os.path.join(os.path.dirname(__file__), "..", "FrontEnd", "AppIcon.png")
            IconPath = os.path.abspath(IconPath)
            self.TrayIcon = QSystemTrayIcon(QIcon(IconPath), self)

            # Create Tray Menu
            TrayMenu = QMenu()

            ShowAction = QAction("Show", self)
            ShowAction.triggered.connect(self.OnShowClicked)
            TrayMenu.addAction(ShowAction)

            QuitAction = QAction("Quit", self)
            QuitAction.triggered.connect(self.OnQuitClicked)
            TrayMenu.addAction(QuitAction)

            self.TrayIcon.setContextMenu(TrayMenu)
            self.TrayIcon.show()

            AppLogger.Info(f"System Tray Icon Initialized With Icon: {IconPath}")
        except Exception as E:
            AppLogger.Error(f"Failed To Initialize Tray Icon: {E}")
    
    def ShowNotification(self, Title: str, Message: str, NotificationType: str = "info"):
        """
        Show Desktop Notification
        
        Args:
            Title: Notification Title
            Message: Notification Message
            NotificationType: Type (info, warning, error)
        """
        try:
            if self.TrayIcon:
                Icon = QSystemTrayIcon.MessageIcon.Information
                if NotificationType == "warning":
                    Icon = QSystemTrayIcon.MessageIcon.Warning
                elif NotificationType == "error":
                    Icon = QSystemTrayIcon.MessageIcon.Critical
                
                self.TrayIcon.showMessage(Title, Message, Icon, 3000)
                
                # Store In History
                self.NotificationHistory.append({
                    "Title": Title,
                    "Message": Message,
                    "Type": NotificationType
                })
                
                AppLogger.Info(f"Notification Shown: {Title}")
        except Exception as E:
            AppLogger.Error(f"Failed To Show Notification: {E}")
    
    def OnShowClicked(self):
        """
        Handle Show Action From Tray
        """
        AppLogger.Info("Show Action Triggered From Tray")
    
    def OnQuitClicked(self):
        """
        Handle Quit Action From Tray
        """
        AppLogger.Info("Quit Action Triggered From Tray")
