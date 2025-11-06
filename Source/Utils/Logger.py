# Logger.py
# Logging Utility For The Application
# Provides Structured Logging With Different Levels

import logging
import os
from datetime import datetime

class Logger:
    """
    Custom Logger Class For Structured Logging
    """

    def __init__(self, Name="QuantumChat", LogLevel=logging.INFO):
        """
        Initialize The Logger

        Args:
            Name (str): Logger Name
            LogLevel: Logging Level
        """
        self.Logger = logging.getLogger(Name)
        self.Logger.setLevel(LogLevel)

        # Create Logs Directory If Not Exists
        LogDir = os.path.join(os.path.dirname(__file__), '..', '..', 'Logs')
        os.makedirs(LogDir, exist_ok=True)

        # File Handler
        LogFile = os.path.join(LogDir, f"{Name}_{datetime.now().strftime('%Y%m%d')}.log")
        FileHandler = logging.FileHandler(LogFile)
        FileHandler.setLevel(LogLevel)

        # Console Handler
        ConsoleHandler = logging.StreamHandler()
        ConsoleHandler.setLevel(LogLevel)

        # Formatter
        Formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        FileHandler.setFormatter(Formatter)
        ConsoleHandler.setFormatter(Formatter)

        # Add Handlers
        self.Logger.addHandler(FileHandler)
        self.Logger.addHandler(ConsoleHandler)

    def Debug(self, Message):
        """
        Log Debug Message

        Args:
            Message (str): Message To Log
        """
        self.Logger.debug(Message)

    def Info(self, Message):
        """
        Log Info Message

        Args:
            Message (str): Message To Log
        """
        self.Logger.info(Message)

    def Warning(self, Message):
        """
        Log Warning Message

        Args:
            Message (str): Message To Log
        """
        self.Logger.warning(Message)

    def Error(self, Message):
        """
        Log Error Message

        Args:
            Message (str): Message To Log
        """
        self.Logger.error(Message)

    def Critical(self, Message):
        """
        Log Critical Message

        Args:
            Message (str): Message To Log
        """
        self.Logger.critical(Message)

# Global Logger Instance
AppLogger = Logger()