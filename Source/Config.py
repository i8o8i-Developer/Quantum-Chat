# Config.py
# Configuration Settings For The Application

class Config:
    """
    Configuration Class For Application Settings
    """
    import os
    UserName = os.environ.get("USERNAME", "LocalDevice")

    # Application Settings
    AppName = "QuantumChat"
    AppVersion = "1.1.0"
    OrganizationName = "QuantumChat"

    # Network Settings
    DefaultPort = 1  # Bluetooth RFCOMM Port
    TcpPort = 0  # TCP Port 0 For Auto-Assign
    DiscoveryPort = 9091  # UDP Port For Discovery
    DiscoveryTimeout = 5  # Seconds
    MulticastGroup = "239.255.255.250"  # Multicast Address For Discovery
    MaxMessageLength = 1000
    DiscoveryTimeout = 30  # Seconds

    # Security Settings
    KeySize = 2048
    EncryptionAlgorithm = "AES-GCM"

    # UI Settings
    WindowWidth = 1200
    WindowHeight = 800

    # Logging Settings
    LogLevel = "INFO"
    LogFile = "Logs/QuantumChat.log"