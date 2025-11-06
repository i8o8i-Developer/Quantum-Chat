# MainWindow.py
# Main Application Window For QuantumChat
# Provides The Primary User Interface With Retro Theme And Professional Feedback

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QTextEdit, QListWidget, QPushButton, QLabel, QLineEdit,
    QSplitter, QFrame, QScrollArea, QGridLayout, QProgressBar,
    QMessageBox, QFileDialog, QDialog, QDialogButtonBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QDateTime, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QFont, QPalette, QColor, QIcon
import asyncio
from qasync import QEventLoop, asyncSlot
import socket
import os

from Networking.PeerManager import PeerManager
from Encryption.EncryptionManager import EncryptionManager
from Models.Message import Message
from Models.Peer import Peer
from Utils.Logger import AppLogger
from Utils.NotificationManager import NotificationManager
from Utils.MessageHistory import MessageHistory
from Utils.FileTransfer import FileTransfer
from Config import Config

class MainWindow(QMainWindow):
    """
    Main Window Class For The Chat Application
    Handles UI Layout, Peer Management, And Message Display
    With Professional Feedback And Status Indicators
    """

    # Signals For Asynchronous Operations
    PeerDiscovered = pyqtSignal(Peer)
    MessageReceived = pyqtSignal(Message)
    StatusUpdate = pyqtSignal(str)
    ProgressUpdate = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.PeerManagerInstance = None
        self.EncryptionManagerInstance = EncryptionManager()
        self.NotificationManagerInstance = None
        self.MessageHistoryInstance = None
        self.FileTransferInstance = None
        self.CurrentPeer = None
        self.MessageHistory = []
        self.ChatMessages = []  # list of (Message, DisplayText)
        self.IsDiscoveryActive = False
        self.IsServerRunning = False
        self.ActiveOperations = []

        # Typing Indicator
        self.IsTyping = False
        self.TypingTimer = QTimer(self)
        self.TypingTimer.setSingleShot(True)
        self.TypingTimer.timeout.connect(self.StopTyping)

        # Set Main Window Icon
        IconPath = os.path.abspath(os.path.join(os.path.dirname(__file__), "AppIcon.png"))
        self.setWindowIcon(QIcon(IconPath))

        self.InitUI()
        self.InitNetworking()
        self.InitModules()
        self.ConnectSignals()
        # Start Server After Event Loop Is Running
        QTimer.singleShot(100, self.StartServer)
        
        AppLogger.Info("MainWindow Initialized Successfully")

    def InitModules(self):
        """
        Initialize Additional Modules Like Notifications And Message History
        """
        try:
            self.NotificationManagerInstance = NotificationManager(self)
            self.MessageHistoryInstance = MessageHistory()
            self.FileTransferInstance = FileTransfer(self.EncryptionManagerInstance)
            
            AppLogger.Info("All Modules Initialized Successfully")
        except Exception as E:
            AppLogger.Error(f"Error Initializing Modules: {E}")
            QMessageBox.warning(self, "Initialization Error", f"Some Features May Not Work: {str(E)}")

    def InitUI(self):
        """
        Initialize The User Interface Components
        """
        self.setWindowTitle(Config.AppName)
        self.setGeometry(100, 100, Config.WindowWidth, Config.WindowHeight)

        # Create Central Widget
        CentralWidget = QWidget()
        self.setCentralWidget(CentralWidget)

        # Main Layout
        MainLayout = QHBoxLayout(CentralWidget)

        # Create Splitter For Resizable Panels
        MainSplitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Panel - Peer List And Controls
        LeftPanel = self.CreateLeftPanel()
        MainSplitter.addWidget(LeftPanel)

        # Right Panel - Chat Area
        RightPanel = self.CreateRightPanel()
        MainSplitter.addWidget(RightPanel)

        # Set Splitter Proportions
        MainSplitter.setSizes([300, 900])

        MainLayout.addWidget(MainSplitter)

        # Apply Retro Styling
        self.ApplyRetroStyling()

    def CreateLeftPanel(self):
        """
        Create The Left Panel With Peer List And Network Controls
        Enhanced With Professional Status Indicators
        """
        LeftPanel = QWidget()
        LeftLayout = QVBoxLayout(LeftPanel)

        # Header
        HeaderLabel = QLabel("PEERS & NETWORK")
        HeaderLabel.setObjectName("PanelTitle")
        LeftLayout.addWidget(HeaderLabel)

        # Network Status With Enhanced Feedback
        StatusFrame = QFrame()
        StatusFrame.setObjectName("Panel")
        StatusLayout = QVBoxLayout(StatusFrame)

        self.NetworkStatusLabel = QLabel("Network Status: Initializing...")
        self.NetworkStatusLabel.setObjectName("StatusLabel")
        StatusLayout.addWidget(self.NetworkStatusLabel)

        self.ConnectionProgress = QProgressBar()
        self.ConnectionProgress.setRange(0, 100)
        self.ConnectionProgress.setValue(0)
        self.ConnectionProgress.setTextVisible(True)
        StatusLayout.addWidget(self.ConnectionProgress)

        # Activity Indicator
        self.ActivityLabel = QLabel("● Idle")
        self.ActivityLabel.setObjectName("ActivityLabel")
        self.ActivityLabel.setStyleSheet("color: #666666;")
        StatusLayout.addWidget(self.ActivityLabel)

        # Server Status Indicator
        self.ServerStatusLabel = QLabel("Server: Not Started")
        self.ServerStatusLabel.setObjectName("ServerStatus")
        self.ServerStatusLabel.setStyleSheet("color: #ff6b6b;")
        StatusLayout.addWidget(self.ServerStatusLabel)

        LeftLayout.addWidget(StatusFrame)

        # Peer List With Counter
        PeerListFrame = QFrame()
        PeerListFrame.setObjectName("Panel")
        PeerListLayout = QVBoxLayout(PeerListFrame)

        # Peer List Header With Count
        PeerHeaderLayout = QHBoxLayout()
        PeerListLabel = QLabel("Available Peers")
        PeerListLabel.setObjectName("SectionTitle")
        PeerHeaderLayout.addWidget(PeerListLabel)
        
        self.PeerCountLabel = QLabel("(0)")
        self.PeerCountLabel.setStyleSheet("color: #29b929; font-weight: bold;")
        PeerHeaderLayout.addWidget(self.PeerCountLabel)
        PeerHeaderLayout.addStretch()
        
        PeerListLayout.addLayout(PeerHeaderLayout)

        self.PeerListWidget = QListWidget()
        self.PeerListWidget.itemClicked.connect(self.OnPeerSelected)
        PeerListLayout.addWidget(self.PeerListWidget)

        LeftLayout.addWidget(PeerListFrame)

        # Network Controls With Feedback
        ControlsFrame = QFrame()
        ControlsFrame.setObjectName("Panel")
        ControlsLayout = QVBoxLayout(ControlsFrame)

        ControlsLabel = QLabel("Network Controls")
        ControlsLabel.setObjectName("SectionTitle")
        ControlsLayout.addWidget(ControlsLabel)

        # Discovery Buttons
        self.StartDiscoveryButton = QPushButton("🔍 Start Peer Discovery")
        self.StartDiscoveryButton.setObjectName("ActionButton")
        self.StartDiscoveryButton.clicked.connect(self.StartPeerDiscovery)
        ControlsLayout.addWidget(self.StartDiscoveryButton)

        self.StopDiscoveryButton = QPushButton("⏹ Stop Peer Discovery")
        self.StopDiscoveryButton.setObjectName("ActionButton")
        self.StopDiscoveryButton.setEnabled(False)
        self.StopDiscoveryButton.clicked.connect(self.StopPeerDiscovery)
        ControlsLayout.addWidget(self.StopDiscoveryButton)

        # Clear Peer List Button
        self.ClearPeersButton = QPushButton("🗑 Clear Peer List")
        self.ClearPeersButton.setObjectName("ActionButton")
        self.ClearPeersButton.clicked.connect(self.ClearPeerList)
        ControlsLayout.addWidget(self.ClearPeersButton)

        # Shutdown Button - Graceful Application Exit
        self.ShutdownButton = QPushButton("⏻ Shutdown")
        self.ShutdownButton.setObjectName("DangerButton")
        # Use async slot wrapper To Allow Awaiting Cleanup
        self.ShutdownButton.clicked.connect(self.ShutdownApp)
        ControlsLayout.addWidget(self.ShutdownButton)

        LeftLayout.addWidget(ControlsFrame)

        return LeftPanel

    def CreateRightPanel(self):
        """
        Create The Right Panel With Chat Interface
        Enhanced With File Transfer And History Controls
        """
        RightPanel = QWidget()
        RightLayout = QVBoxLayout(RightPanel)

        # Chat Header With Selected Peer Info
        ChatHeaderLayout = QHBoxLayout()
        ChatHeader = QLabel("CHAT INTERFACE")
        ChatHeader.setObjectName("PanelTitle")
        ChatHeaderLayout.addWidget(ChatHeader)
        
        self.SelectedPeerLabel = QLabel("No Peer Selected")
        self.SelectedPeerLabel.setStyleSheet("color: #ffaa00; font-weight: bold;")
        ChatHeaderLayout.addWidget(self.SelectedPeerLabel)
        ChatHeaderLayout.addStretch()
        
        RightLayout.addLayout(ChatHeaderLayout)

        # Search Bar
        SearchLayout = QHBoxLayout()
        SearchLabel = QLabel("🔍")
        SearchLayout.addWidget(SearchLabel)
        self.SearchInput = QLineEdit()
        self.SearchInput.setPlaceholderText("Search Messages...")
        self.SearchInput.textChanged.connect(self.OnSearchChanged)
        SearchLayout.addWidget(self.SearchInput)
        self.ClearSearchButton = QPushButton("❌")
        self.ClearSearchButton.clicked.connect(self.ClearSearch)
        SearchLayout.addWidget(self.ClearSearchButton)
        
        RightLayout.addLayout(SearchLayout)

        # Chat Display Area
        ChatFrame = QFrame()
        ChatFrame.setObjectName("Panel")
        ChatLayout = QVBoxLayout(ChatFrame)

        self.ChatDisplay = QTextEdit()
        self.ChatDisplay.setReadOnly(True)
        self.ChatDisplay.setObjectName("ChatDisplay")
        ChatLayout.addWidget(self.ChatDisplay)

        # Typing Indicator
        self.TypingLabel = QLabel("")
        self.TypingLabel.setObjectName("TypingLabel")
        self.TypingLabel.setStyleSheet("color: #666666; font-style: italic;")
        self.TypingLabel.setVisible(False)
        ChatLayout.addWidget(self.TypingLabel)

        RightLayout.addWidget(ChatFrame)

        # Message Input Area
        InputFrame = QFrame()
        InputFrame.setObjectName("Panel")
        InputLayout = QVBoxLayout(InputFrame)

        self.MessageInput = QTextEdit()
        self.MessageInput.setMaximumHeight(100)
        self.MessageInput.setObjectName("MessageInput")
        self.MessageInput.setPlaceholderText("Type Your Encrypted Message Here...")
        InputLayout.addWidget(self.MessageInput)

        # Button Row With All Controls
        ButtonLayout = QHBoxLayout()

        # Encryption Status
        self.EncryptionStatusLabel = QLabel("🔒 Encryption: Ready")
        self.EncryptionStatusLabel.setObjectName("StatusLabel")
        self.EncryptionStatusLabel.setStyleSheet("color: #29b929;")
        ButtonLayout.addWidget(self.EncryptionStatusLabel)

        ButtonLayout.addStretch()

        # File Transfer Button
        self.SendFileButton = QPushButton("📎 Send File")
        self.SendFileButton.setObjectName("ActionButton")
        self.SendFileButton.clicked.connect(self.SendFile)
        self.SendFileButton.setEnabled(False)
        ButtonLayout.addWidget(self.SendFileButton)

        # Clear Chat Button
        self.ClearChatButton = QPushButton("🗑 Clear Chat")
        self.ClearChatButton.setObjectName("ActionButton")
        self.ClearChatButton.clicked.connect(self.ClearChat)
        ButtonLayout.addWidget(self.ClearChatButton)

        # Emoji Button
        self.EmojiButton = QPushButton("😊")
        self.EmojiButton.setObjectName("ActionButton")
        self.EmojiButton.clicked.connect(self.OpenEmojiPicker)
        ButtonLayout.addWidget(self.EmojiButton)

        # Send Message Button
        self.SendButton = QPushButton("📨 Send Message")
        self.SendButton.setObjectName("ActionButton")
        self.SendButton.clicked.connect(self.SendMessage)
        self.SendButton.setEnabled(False)
        ButtonLayout.addWidget(self.SendButton)

        InputLayout.addLayout(ButtonLayout)

        RightLayout.addWidget(InputFrame)

        return RightPanel

    def ApplyRetroStyling(self):
        """
        Apply Retro Theme Styling To The Interface
        """
        # This Will Be Enhanced With Custom CSS Integration
        RetroPalette = self.palette()
        RetroPalette.setColor(QPalette.ColorRole.Window, QColor("#0a0e14"))
        RetroPalette.setColor(QPalette.ColorRole.WindowText, QColor("#29b929"))
        self.setPalette(RetroPalette)

    def InitNetworking(self):
        """
        Initialize Networking Components With Status Feedback
        """
        try:
            self.PeerManagerInstance = PeerManager()
            self.PeerManagerInstance.PeerDiscovered.connect(self.OnPeerDiscovered)
            self.PeerManagerInstance.MessageReceived.connect(self.OnMessageReceived)
            self.PeerManagerInstance.ConnectionStatusChanged.connect(self.UpdateConnectionStatus)
            AppLogger.Info("Networking Components Initialized")
        except Exception as E:
            AppLogger.Error(f"Error Initializing Networking: {E}")
            QMessageBox.critical(self, "Network Error", f"Failed To Initialize Network Components: {str(E)}")

    def ConnectSignals(self):
        """
        Connect UI Signals To Slots
        """
        self.PeerDiscovered.connect(self.AddPeerToList)
        self.MessageReceived.connect(self.DisplayMessage)
        self.StatusUpdate.connect(self.UpdateNetworkStatus)
        self.ProgressUpdate.connect(self.UpdateProgress)
        self.MessageInput.textChanged.connect(self.OnTextChanged)

    def UpdateConnectionStatus(self, Status: str):
        """
        Update Connection Status Label With Visual Feedback
        """
        self.NetworkStatusLabel.setText(f"Network Status: {Status}")
        
        # Change Activity Indicator Color Based On Status
        if "Discovering" in Status or "Connecting" in Status:
            self.ActivityLabel.setText("● Active")
            self.ActivityLabel.setStyleSheet("color: #29b929;")
        elif "Error" in Status or "Failed" in Status:
            self.ActivityLabel.setText("● Error")
            self.ActivityLabel.setStyleSheet("color: #ff6b6b;")
        else:
            self.ActivityLabel.setText("● Idle")
            self.ActivityLabel.setStyleSheet("color: #666666;")
        
        # Update Encryption Status Based On Connection Status
        if "Secure Connection Established" in Status:
            self.EncryptionStatusLabel.setText("🔒 Encryption: Active (Quantum-Resistant)")
            self.EncryptionStatusLabel.setStyleSheet("color: #29b929;")
        elif "Handshake" in Status:
            self.EncryptionStatusLabel.setText("🔒 Encryption: Handshaking...")
            self.EncryptionStatusLabel.setStyleSheet("color: #ffaa00;")
        elif "Incompatible Peer" in Status:
            self.EncryptionStatusLabel.setText("🔒 Encryption: Incompatible")
            self.EncryptionStatusLabel.setStyleSheet("color: #ff6b6b;")
        
        AppLogger.Info(f"Connection Status Updated: {Status}")

    def UpdateNetworkStatus(self, Status: str):
        """
        Update Network Status With User-Friendly Messages
        """
        self.NetworkStatusLabel.setText(f"Network Status: {Status}")

    def UpdateProgress(self, Value: int):
        """
        Update Progress Bar With Visual Feedback
        """
        # Ensure Determinate Range Before Setting Value
        if self.ConnectionProgress.maximum() == 0 and self.ConnectionProgress.minimum() == 0:
            self.ConnectionProgress.setRange(0, 100)

        self.ConnectionProgress.setValue(Value)

        # Keep The Completed State Visible Briefly Before Resetting To 0
        if Value >= 100:
            QTimer.singleShot(3000, lambda: self.ConnectionProgress.setValue(0))

    @asyncSlot()
    async def StartPeerDiscovery(self):
        """
        Start Discovering Peers On The Network
        With Enhanced User Feedback And Progress Indication
        """
        try:
            AppLogger.Info("User Initiated Peer Discovery")
            
            # Update UI To Show Discovery Is Active
            self.StartDiscoveryButton.setEnabled(False)
            self.StartDiscoveryButton.setText("🔍 Discovering...")
            self.StopDiscoveryButton.setEnabled(True)
            self.IsDiscoveryActive = True
            
            # Update Status Labels
            self.NetworkStatusLabel.setText("Network Status: Discovering Peers...")
            self.ActivityLabel.setText("● Active")
            self.ActivityLabel.setStyleSheet("color: #29b929;")
            
            # Animate Progress Bar
            self.AnimateProgressBar()
            
            # Show Notification
            if self.NotificationManagerInstance:
                self.NotificationManagerInstance.ShowNotification(
                    "Peer Discovery Started",
                    "Searching For Available Peers On The Network",
                    "info"
                )
            
            # Start Discovery
            await self.PeerManagerInstance.StartDiscovery()
            
            # Update Status After Discovery
            PeerCount = len(self.PeerManagerInstance.GetDiscoveredPeers())
            self.NetworkStatusLabel.setText(f"Network Status: Discovery Complete - Found {PeerCount} Peer(s)")
            self.ProgressUpdate.emit(100)
            
            AppLogger.Info(f"Peer Discovery Completed - Found {PeerCount} Peers")
            
        except asyncio.CancelledError:
            AppLogger.Info("Peer Discovery Task Was Cancelled")
            # If Cancelled During Shutdown, Avoid UI Access
            return
        except Exception as E:
            AppLogger.Error(f"Error During Peer Discovery: {E}")
            try:
                QMessageBox.warning(self, "Discovery Error", f"Error During Peer Discovery: {str(E)}")
            except RuntimeError:
                AppLogger.Warning("Cannot Show QMessageBox; UI Likely Shutting Down")
            try:
                self.NetworkStatusLabel.setText("Network Status: Discovery Failed")
                self.ActivityLabel.setText("● Error")
                self.ActivityLabel.setStyleSheet("color: #ff6b6b;")
            except RuntimeError:
                AppLogger.Warning("StartPeerDiscovery: UI Widgets Unavailable During Error Handling")
        finally:
            # UI Widgets May Be Deleted During Shutdown; Guard Against RuntimeError
            try:
                self.StartDiscoveryButton.setEnabled(True)
                self.StartDiscoveryButton.setText("🔍 Start Peer Discovery")
            except RuntimeError:
                AppLogger.Warning("StartPeerDiscovery: UI Widgets Unavailable During Shutdown")

    def AnimateProgressBar(self):
        """
        Animate Progress Bar To Show Activity
        """
        # Put Progress Bar Into Indeterminate (Busy) Mode While Discovering
        self.ConnectionProgress.setRange(0, 0)  # Indeterminate Mode
        # After A Short Delay Switch Back To Determinate So We Can Show Final Value
        QTimer.singleShot(2000, lambda: self.ConnectionProgress.setRange(0, 100))

    @asyncSlot()
    async def StopPeerDiscovery(self):
        """
        Stop Peer Discovery With User Feedback
        """
        try:
            AppLogger.Info("User Stopped Peer Discovery")
            
            self.StartDiscoveryButton.setEnabled(True)
            # Ensure Button Text Resets Even If Discovery Was Stopped Externally
            self.StartDiscoveryButton.setText("🔍 Start Peer Discovery")
            self.StopDiscoveryButton.setEnabled(False)
            self.IsDiscoveryActive = False
            
            self.NetworkStatusLabel.setText("Network Status: Discovery Stopped")
            self.ActivityLabel.setText("● Idle")
            self.ActivityLabel.setStyleSheet("color: #666666;")
            
            self.ConnectionProgress.setValue(0)

            await self.PeerManagerInstance.StopDiscovery()
            
            if self.NotificationManagerInstance:
                self.NotificationManagerInstance.ShowNotification(
                    "Discovery Stopped",
                    "Peer Discovery Has Been Stopped",
                    "info"
                )
        except Exception as E:
            AppLogger.Error(f"Error Stopping Discovery: {E}")
            QMessageBox.warning(self, "Error", f"Error Stopping Discovery: {str(E)}")

    @asyncSlot()
    async def StartServer(self):
        """
        Start The P2P Server For Incoming Connections
        With Status Feedback
        """
        try:
            AppLogger.Info("Starting P2P Server")
            self.ServerStatusLabel.setText("Server: Starting...")
            self.ServerStatusLabel.setStyleSheet("color: #ffaa00;")
            
            await self.PeerManagerInstance.StartServer()
            
            self.IsServerRunning = True
            self.ServerStatusLabel.setText(f"Server: Running On Port {self.PeerManagerInstance.LocalPeer.Port}")
            self.ServerStatusLabel.setStyleSheet("color: #29b929;")
            
            AppLogger.Info(f"P2P Server Started Successfully On Port {self.PeerManagerInstance.LocalPeer.Port}")
            
            if self.NotificationManagerInstance:
                self.NotificationManagerInstance.ShowNotification(
                    "Server Started",
                    f"P2P Server Running On Port {self.PeerManagerInstance.LocalPeer.Port}",
                    "info"
                )
        except Exception as E:
            AppLogger.Error(f"Error Starting Server: {E}")
            self.ServerStatusLabel.setText("Server: Failed To Start")
            self.ServerStatusLabel.setStyleSheet("color: #ff6b6b;")
            QMessageBox.critical(self, "Server Error", f"Failed To Start Server: {str(E)}")

    @asyncSlot()
    async def ShutdownApp(self):
        """
        Gracefully Shutdown Networking And Close The Application.
        This Attempts To Stop Discovery, Close Server And Client Sockets,
        And Then Closes The Main Window On The Qt Event Loop.
        """
        Reply = QMessageBox.question(
            self,
            "Shutdown Application",
            "Are You Sure You Want To Shutdown The Application?\nThis Will Disconnect All Peers And Close The App.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if Reply != QMessageBox.StandardButton.Yes:
            return

        try:
            AppLogger.Info("User initiated application shutdown")
            # Disable Interactive Controls Promptly
            try:
                self.StartDiscoveryButton.setEnabled(False)
                self.StopDiscoveryButton.setEnabled(False)
                self.ClearPeersButton.setEnabled(False)
                self.SendButton.setEnabled(False)
                self.SendFileButton.setEnabled(False)
                self.ShutdownButton.setEnabled(False)
            except RuntimeError:
                # Widgets May Already Be In The Process Of Being Deleted
                AppLogger.Warning("ShutdownApp: UI Widgets Unavailable While Disabling Controls")

            try:
                self.NetworkStatusLabel.setText("Network Status: Shutting down...")
            except RuntimeError:
                AppLogger.Warning("ShutdownApp: NetworkStatusLabel Unavailable")

            # Delegate full networking shutdown to PeerManager for a clean, centralised shutdown
            try:
                await self.PeerManagerInstance.Shutdown()
            except Exception as E:
                AppLogger.Warning(f"Shutdown: PeerManager shutdown error: {E}")

        except Exception as E:
            AppLogger.Error(f"Error During Shutdown: {E}")
        finally:
            AppLogger.Info("Shutdown: Closing MainWindow")
            # Close The Window On The Qt Event Loop To Avoid Deleted-Widget Races
            QTimer.singleShot(50, self.close)

    def OnPeerDiscovered(self, PeerInstance):
        """
        Handle When A New Peer Is Discovered
        With Notification And Logging
        """
        self.PeerDiscovered.emit(PeerInstance)
        
        if self.NotificationManagerInstance:
            self.NotificationManagerInstance.ShowNotification(
                "New Peer Found",
                f"Discovered: {PeerInstance.Name} ({PeerInstance.Address})",
                "info"
            )
        
        AppLogger.Info(f"New Peer Discovered: {PeerInstance.Name}")

    def AddPeerToList(self, PeerInstance):
        """
        Add A Discovered Peer To The UI List
        With Enhanced Display And Counter Update
        """
        PeerItemText = f"{PeerInstance.Name} ({PeerInstance.Address}:{PeerInstance.Port})"
        
        # Check If Peer Already Exists
        ExistingItems = self.PeerListWidget.findItems(PeerItemText, Qt.MatchFlag.MatchExactly)
        if not ExistingItems:
            self.PeerListWidget.addItem(PeerItemText)
            
            # Update Peer Count
            PeerCount = self.PeerListWidget.count()
            self.PeerCountLabel.setText(f"({PeerCount})")
            
            AppLogger.Info(f"Added Peer To List: {PeerInstance.Name}")

    def ClearPeerList(self):
        """
        Clear All Peers From The List
        """
        Reply = QMessageBox.question(
            self,
            "Clear Peer List",
            "Are You Sure You Want To Clear All Discovered Peers?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if Reply == QMessageBox.StandardButton.Yes:
            self.PeerListWidget.clear()
            self.PeerCountLabel.setText("(0)")
            self.CurrentPeer = None
            self.SelectedPeerLabel.setText("No Peer Selected")
            self.SendButton.setEnabled(False)
            self.SendFileButton.setEnabled(False)
            AppLogger.Info("Peer List Cleared By User")

    def OnMessageReceived(self, MessageInstance):
        """
        Handle Incoming Messages With Notification
        """
        self.MessageReceived.emit(MessageInstance)
        
        if MessageInstance.Type not in ["typing_start", "typing_stop"]:
            if self.NotificationManagerInstance:
                self.NotificationManagerInstance.ShowNotification(
                    f"New Message From {MessageInstance.Sender}",
                    "You Have Received A New Encrypted Message",
                    "info"
                )

    def DisplayMessage(self, MessageInstance):
        """
        Display A Received Message In The Chat Area
        With Enhanced Formatting And History Saving
        """
        # Handle Typing Indicators
        if MessageInstance.Type == "typing_start":
            self.TypingLabel.setText(f"{MessageInstance.Sender} Is Typing...")
            self.TypingLabel.setVisible(True)
            return
        elif MessageInstance.Type == "typing_stop":
            self.TypingLabel.setVisible(False)
            return
        
        try:
            DecryptedContent = self.EncryptionManagerInstance.DecryptMessage(
                MessageInstance.Content, 
                MessageInstance.Sender
            )
            
            # Format Message With Color Coding
            if MessageInstance.Sender == self.PeerManagerInstance.LocalPeer.Name:
                DisplayText = f'<span style="color: #29b929;">[{MessageInstance.Timestamp}] You: {DecryptedContent}</span><br>'
            else:
                DisplayText = f'<span style="color: #00aaff;">[{MessageInstance.Timestamp}] {MessageInstance.Sender}: {DecryptedContent}</span><br>'
            
            self.ChatDisplay.append(DisplayText)
            self.ChatMessages.append((MessageInstance, DisplayText))
            self.MessageHistory.append(MessageInstance)
            
            # Save To Database
            if self.MessageHistoryInstance:
                self.MessageHistoryInstance.SaveMessage(
                    MessageInstance.Sender,
                    MessageInstance.Receiver,
                    DecryptedContent,
                    MessageInstance.Timestamp
                )
            
            AppLogger.Info(f"Message Displayed From {MessageInstance.Sender}")
        except Exception as E:
            AppLogger.Error(f"Error Displaying Message: {E}")
            self.ChatDisplay.append(f'<span style="color: #ff6b6b;">[Error] Failed To Decrypt Message</span><br>')

    def OnTextChanged(self):
        """
        Handle Text Changes In Message Input For Typing Indicator
        """
        if self.CurrentPeer and self.MessageInput.toPlainText().strip():
            if not self.IsTyping:
                self.IsTyping = True
                asyncio.create_task(self.SendTypingStart())
            self.TypingTimer.start(3000) 
        else:
            self.StopTyping()

    def StopTyping(self):
        """
        Stop Typing Indicator
        """
        if self.IsTyping:
            self.IsTyping = False
            self.TypingTimer.stop()
            asyncio.create_task(self.SendTypingStop())

    async def SendTypingStart(self):
        """
        Send Typing Start Status
        """
        if self.CurrentPeer:
            await self.PeerManagerInstance.SendTypingStatus(True, self.CurrentPeer)

    async def SendTypingStop(self):
        """
        Send Typing Stop Status
        """
        if self.CurrentPeer:
            await self.PeerManagerInstance.SendTypingStatus(False, self.CurrentPeer)

    def OnSearchChanged(self):
        """
        Handle Search Input Changes
        """
        search = self.SearchInput.text().lower()
        self.ChatDisplay.clear()
        for msg, display in self.ChatMessages:
            if not search or search in msg.Content.lower() or search in display.lower():
                self.ChatDisplay.append(display)
        # Re-show typing if active
        if self.TypingLabel.isVisible():
            self.ChatDisplay.append(f'<span style="color: #666666; font-style: italic;">{self.TypingLabel.text()}</span><br>')

    def ClearSearch(self):
        """
        Clear Search Input
        """
        self.SearchInput.clear()

    def OpenEmojiPicker(self):
        """
        Open Emoji Picker Dialog
        """
        dialog = EmojiDialog(self)
        if dialog.exec():
            emoji = dialog.selected_emoji
            self.MessageInput.insertPlainText(emoji)

    @asyncSlot()
    async def SendMessage(self):
        """
        Send A Message To The Currently Selected Peer
        With Comprehensive Validation And User Feedback
        """
        # Validate Peer Selection
        if not self.CurrentPeer:
            QMessageBox.warning(
                self,
                "No Peer Selected",
                "Please Select A Peer From The List Before Sending A Message"
            )
            return
        # Prevent Sending To Self (Check Name, Address, and Port)
        if (
            self.CurrentPeer.Name == self.PeerManagerInstance.LocalPeer.Name and
            self.CurrentPeer.Address == self.PeerManagerInstance.LocalPeer.Address and
            int(self.CurrentPeer.Port) == int(self.PeerManagerInstance.LocalPeer.Port)
        ):
            QMessageBox.warning(
                self,
                "Invalid Peer",
                "Cannot Send Messages To Yourself. Please Select Another Peer."
            )
            return

        # Check If Peer Is Connected
        if not self.CurrentPeer.IsConnected:
            QMessageBox.warning(
                self,
                "Peer Not Connected",
                "Please Connect To The Peer First Before Sending A Message."
            )
            return

        # Get The Socket
        PeerSocket = self.PeerManagerInstance.ClientSockets.get(self.CurrentPeer.Address)
        if not PeerSocket:
            QMessageBox.warning(
                self,
                "Connection Error",
                "No Active Connection To The Selected Peer."
            )
            return

        MessageContent = self.MessageInput.toPlainText().strip()
        if not MessageContent:
            QMessageBox.warning(
                self,
                "Empty Message",
                "Please Enter A Message To Send"
            )
            return

        try:
            # Encrypt The Message
            EncryptedContent = self.EncryptionManagerInstance.EncryptMessage(
                MessageContent, 
                self.CurrentPeer.Address
            )
            
            # Create Message With Encrypted Content
            NewMessage = Message(
                self.PeerManagerInstance.LocalPeer.Name,
                self.CurrentPeer.Name,
                EncryptedContent,
                QDateTime.currentDateTime().toString(),
                Type="message"
            )
            
            # Send The Message
            await self.PeerManagerInstance.SendMessage(NewMessage, self.CurrentPeer)
            
            # Display In Chat
            DisplayText = f'<span style="color: #29b929;">[{NewMessage.Timestamp}] You: {MessageContent}</span><br>'
            self.ChatDisplay.append(DisplayText)
            self.ChatMessages.append((NewMessage, DisplayText))
            
            # Clear Input
            self.MessageInput.clear()
            self.StopTyping()
            
            # Save To History
            if self.MessageHistoryInstance:
                self.MessageHistoryInstance.SaveMessage(
                    NewMessage.Sender,
                    NewMessage.Receiver,
                    MessageContent,  # Save Decrypted Content
                    NewMessage.Timestamp
                )
            
            AppLogger.Info(f"Message Sent To {self.CurrentPeer.Name}")
            
        except Exception as E:
            AppLogger.Error(f"Error Sending Message: {E}")
            QMessageBox.warning(
                self,
                "Send Error",
                f"Failed To Send Message: {str(E)}"
            )

    def OnPeerSelected(self, Item):
        """
        Handle Peer Selection From The List
        With UI Updates And Status Feedback

        Args:
            Item: Selected List Item
        """
        try:
            PeerInfo = Item.text().split(' (')[0]
            PeerName, PeerPort = PeerInfo.split(':') if ':' in PeerInfo else (PeerInfo, None)
            for PeerInstance in self.PeerManagerInstance.GetDiscoveredPeers():
                if PeerInstance.Name == PeerName and (PeerPort is None or str(PeerInstance.Port) == PeerPort):
                    self.CurrentPeer = PeerInstance
                    self.StopTyping()
                    self.TypingLabel.setVisible(False)
                    # Update UI To Show Selection
                    self.SelectedPeerLabel.setText(f"Chatting With: {PeerName}:{PeerInstance.Port}")
                    self.SelectedPeerLabel.setStyleSheet("color: #29b929; font-weight: bold;")
                    # Show In Chat
                    self.ChatDisplay.append(f'<span style="color: #ffaa00;">═══ Connecting To {PeerName}:{PeerInstance.Port} ═══</span><br>')
                    AppLogger.Info(f"User Selected Peer: {PeerName}:{PeerInstance.Port}")
                    # Attempt Connection
                    try:
                        import asyncio
                        loop = asyncio.get_event_loop()
                        loop.create_task(self.ConnectAndEnable(PeerInstance))
                    except Exception as E:
                        AppLogger.Error(f"Error Starting Connection Task: {E}")
                    # Load Message History If Available
                    if self.MessageHistoryInstance:
                        History = self.MessageHistoryInstance.GetMessageHistory(f"{PeerName}:{PeerInstance.Port}", Limit=20)
                        if History:
                            self.ChatDisplay.append('<span style="color: #666666;">--- Message History ---</span><br>')
                            for Msg in History:
                                SenderName, Content, Timestamp = Msg[1], Msg[3], Msg[4]
                                Color = "#29b929" if SenderName == self.PeerManagerInstance.LocalPeer.Name else "#00aaff"
                                self.ChatDisplay.append(f'<span style="color: {Color};">[{Timestamp}] {SenderName}: {Content}</span><br>')
                            self.ChatDisplay.append('<span style="color: #666666;">--- End History ---</span><br>')
                    break
        except Exception as E:
            AppLogger.Error(f"Error Selecting Peer: {E}")
            QMessageBox.warning(self, "Selection Error", f"Error Selecting Peer: {str(E)}")

    def ClearChat(self):
        """
        Clear The Chat Display Area
        """
        Reply = QMessageBox.question(
            self,
            "Clear Chat",
            "Are You Sure You Want To Clear The Chat Display?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if Reply == QMessageBox.StandardButton.Yes:
            self.ChatDisplay.clear()
            self.ChatMessages.clear()
            AppLogger.Info("Chat Display Cleared By User")

    async def ConnectAndEnable(self, PeerInstance):
        """
        Connect To Peer And Enable Send Buttons On Success
        """
        try:
            await self.PeerManagerInstance.ConnectToPeer(PeerInstance)
            if PeerInstance.IsConnected:
                self.SendButton.setEnabled(True)
                self.SendFileButton.setEnabled(True)
                self.ChatDisplay.append(f'<span style="color: #29b929;">Connected To {PeerInstance.Name}:{PeerInstance.Port}</span><br>')
            else:
                self.SendButton.setEnabled(False)
                self.SendFileButton.setEnabled(False)
                self.ChatDisplay.append(f'<span style="color: #ff6b6b;">Failed To Connect To {PeerInstance.Name}:{PeerInstance.Port}</span><br>')
        except Exception as E:
            self.SendButton.setEnabled(False)
            self.SendFileButton.setEnabled(False)
            self.ChatDisplay.append(f'<span style="color: #ff6b6b;">Connection Error: {str(E)}</span><br>')

    @asyncSlot()
    async def SendFile(self):
        """
        Send A File To The Selected Peer
        With Progress Dialog And Status Updates
        """
        if not self.CurrentPeer:
            QMessageBox.warning(
                self,
                "No Peer Selected",
                "Please Select A Peer Before Sending A File"
            )
            return
        # Prevent Sending File To Self (Check Name, Address, and Port)
        if (
            self.CurrentPeer.Name == self.PeerManagerInstance.LocalPeer.Name and
            self.CurrentPeer.Address == self.PeerManagerInstance.LocalPeer.Address and
            int(self.CurrentPeer.Port) == int(self.PeerManagerInstance.LocalPeer.Port)
        ):
            QMessageBox.warning(
                self,
                "Invalid Peer",
                "Cannot Send Files To Yourself. Please Select Another Peer."
            )
            return

        # Check If Peer Is Connected
        if not self.CurrentPeer.IsConnected:
            QMessageBox.warning(
                self,
                "Peer Not Connected",
                "Please connect to the peer first before sending a file."
            )
            return
        
        try:
            # Open File Dialog
            FilePath, _ = QFileDialog.getOpenFileName(
                self,
                "Select File To Send",
                "",
                "All Files (*.*)"
            )
            
            if not FilePath:
                return
            
            # Check File Size
            FileSize = os.path.getsize(FilePath)
            MaxFileSize = 50 * 1024 * 1024  # 50MB Limit
            
            if FileSize > MaxFileSize:
                QMessageBox.warning(
                    self,
                    "File Too Large",
                    f"File Size ({FileSize / (1024*1024):.2f} MB) Exceeds Maximum Of 50 MB"
                )
                return
            
            # Show Confirmation
            FileName = os.path.basename(FilePath)
            Reply = QMessageBox.question(
                self,
                "Confirm File Transfer",
                f"Send File: {FileName}\nSize: {FileSize / 1024:.2f} KB\nTo: {self.CurrentPeer.Name}",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if Reply == QMessageBox.StandardButton.No:
                return
            
            # Disable Button During Transfer
            self.SendFileButton.setEnabled(False)
            self.SendFileButton.setText("📎 Sending...")
            
            # Send File
            self.ChatDisplay.append(f'<span style="color: #ffaa00;">[File Transfer] Sending {FileName}...</span><br>')
            Encrypted = self.FileTransferInstance.SendFile(FilePath, self.CurrentPeer.Address)
            FileMessage = Message(self.PeerManagerInstance.LocalPeer.Name, self.CurrentPeer.Name, Encrypted, QDateTime.currentDateTime().toString(), Type="file_transfer")
            await self.PeerManagerInstance.SendMessage(FileMessage, self.CurrentPeer)
            self.ChatDisplay.append(f'<span style="color: #29b929;">[File Transfer] {FileName} Sent Successfully</span><br>')
            AppLogger.Info(f"File {FileName} Sent To {self.CurrentPeer.Name}")
            
        except Exception as E:
            AppLogger.Error(f"Error Sending File: {E}")
            QMessageBox.critical(self, "File Transfer Error", f"Failed To Send File: {str(E)}")
            self.ChatDisplay.append(f'<span style="color: #ff6b6b;">[File Transfer] Error: {str(E)}</span><br>')
        finally:
            self.SendFileButton.setEnabled(True)
            self.SendFileButton.setText("📎 Send File")

    def OnFileTransferProgress(self, FileName: str, Progress: int):
        """
        Handle File Transfer Progress Updates
        """
        self.ConnectionProgress.setValue(Progress)
        AppLogger.Info(f"File Transfer Progress: {FileName} - {Progress}%")

    def OnFileTransferComplete(self, FileName: str, Success: bool):
        """
        Handle File Transfer Completion
        """
        if Success:
            if self.NotificationManagerInstance:
                self.NotificationManagerInstance.ShowNotification(
                    "File Transfer Complete",
                    f"Successfully Transferred: {FileName}",
                    "info"
                )
        else:
            QMessageBox.warning(self, "Transfer Failed", f"Failed To Transfer: {FileName}")


class EmojiDialog(QDialog):
    """
    Simple Emoji Picker Dialog
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pick an Emoji")
        self.selected_emoji = None
        self.InitUI()

    def InitUI(self):
        layout = QGridLayout(self)
        emojis = ["😀", "😃", "😄", "😁", "😆", "😅", "😂", "🤣", "😊", "😇", "🙂", "🙃", "😉", "😌", "😍", "🥰", "😘", "😗", "😙", "😚", "😋", "😛", "😝", "😜", "🤪", "🤨", "🧐", "🤓", "😎", "🤩", "🥳", "😏", "😒", "😞", "😔", "😟", "😕", "🙁", "☹️", "😣", "😖", "😫", "😩", "🥺", "😢", "😭", "😤", "😠", "😡", "🤬", "🤯", "😳", "🥵", "🥶", "😱", "😨", "😰", "😥", "😓", "🤗", "🤔", "🤭", "🤫", "🤥", "😶", "😐", "😑", "😬", "🙄", "😯", "😦", "😧", "😮", "😲", "🥱", "😴", "🤤", "😪", "😵", "🤐", "🥴", "🤢", "🤮", "🤧", "😷", "🤒", "🤕", "🤑", "🤠", "😈", "👿", "👹", "👺", "🤡", "💩", "👻", "💀", "☠️", "👽", "👾", "🤖", "🎃", "😺", "😸", "😹", "😻", "😼", "😽", "🙀", "😿", "😾"]
        row = 0
        col = 0
        for emoji in emojis:
            button = QPushButton(emoji)
            button.clicked.connect(lambda checked, e=emoji: self.SelectEmoji(e))
            layout.addWidget(button, row, col)
            col += 1
            if col > 9:
                col = 0
                row += 1

    def SelectEmoji(self, emoji):
        self.selected_emoji = emoji
        self.accept()
