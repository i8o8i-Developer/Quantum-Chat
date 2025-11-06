# MessageHistory.py
# Handles Message Persistence And History Management
# Stores Messages In SQLite Database

import sqlite3
import json
from datetime import datetime
from typing import List, Optional
from Utils.Logger import AppLogger

class MessageHistory:
    """
    Message History Manager For Persistent Storage
    """
    
    def __init__(self, DatabasePath: str = "Data/MessageHistory.db"):
        """
        Initialize Message History Database
        
        Args:
            DatabasePath: Path To SQLite Database File
        """
        self.DatabasePath = DatabasePath
        self.Connection = None
        self.InitializeDatabase()
    
    def InitializeDatabase(self):
        """
        Create Database Tables If They Don't Exist
        """
        try:
            import os
            os.makedirs(os.path.dirname(self.DatabasePath), exist_ok=True)
            
            self.Connection = sqlite3.connect(self.DatabasePath)
            Cursor = self.Connection.cursor()
            
            # Create Messages Table
            Cursor.execute('''
                CREATE TABLE IF NOT EXISTS Messages (
                    MessageId TEXT PRIMARY KEY,
                    Sender TEXT NOT NULL,
                    Receiver TEXT NOT NULL,
                    Content TEXT NOT NULL,
                    Timestamp TEXT NOT NULL,
                    IsEncrypted INTEGER NOT NULL,
                    DeliveryStatus TEXT NOT NULL
                )
            ''')
            
            # Create Peers Table
            Cursor.execute('''
                CREATE TABLE IF NOT EXISTS Peers (
                    PeerId TEXT PRIMARY KEY,
                    Name TEXT NOT NULL,
                    Address TEXT NOT NULL,
                    LastSeen TEXT,
                    ConnectionType TEXT
                )
            ''')
            
            self.Connection.commit()
            AppLogger.Info("Message History Database Initialized")
            
        except Exception as E:
            AppLogger.Error(f"Failed To Initialize Database: {E}")
    
    def SaveMessage(self, MessageInstance):
        """
        Save Message To Database
        
        Args:
            MessageInstance: Message Object To Save
        """
        try:
            Cursor = self.Connection.cursor()
            Cursor.execute('''
                INSERT OR REPLACE INTO Messages 
                (MessageId, Sender, Receiver, Content, Timestamp, IsEncrypted, DeliveryStatus)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                MessageInstance.MessageId,
                MessageInstance.Sender,
                MessageInstance.Receiver,
                MessageInstance.Content,
                MessageInstance.Timestamp,
                1 if MessageInstance.IsEncrypted else 0,
                MessageInstance.DeliveryStatus
            ))
            self.Connection.commit()
            AppLogger.Info(f"Message Saved: {MessageInstance.MessageId}")
            
        except Exception as E:
            AppLogger.Error(f"Failed To Save Message: {E}")
    
    def GetMessageHistory(self, PeerName: str, Limit: int = 100) -> List:
        """
        Retrieve Message History With Peer
        
        Args:
            PeerName: Name Of Peer
            Limit: Maximum Number Of Messages To Retrieve
            
        Returns:
            List Of Message Dictionaries
        """
        try:
            Cursor = self.Connection.cursor()
            Cursor.execute('''
                SELECT * FROM Messages 
                WHERE Sender = ? OR Receiver = ?
                ORDER BY Timestamp DESC
                LIMIT ?
            ''', (PeerName, PeerName, Limit))
            
            Messages = []
            for Row in Cursor.fetchall():
                Messages.append({
                    "MessageId": Row[0],
                    "Sender": Row[1],
                    "Receiver": Row[2],
                    "Content": Row[3],
                    "Timestamp": Row[4],
                    "IsEncrypted": bool(Row[5]),
                    "DeliveryStatus": Row[6]
                })
            
            return Messages
            
        except Exception as E:
            AppLogger.Error(f"Failed To Retrieve Message History: {E}")
            return []
    
    def SavePeer(self, PeerInstance):
        """
        Save Peer Information To Database
        
        Args:
            PeerInstance: Peer Object To Save
        """
        try:
            Cursor = self.Connection.cursor()
            Cursor.execute('''
                INSERT OR REPLACE INTO Peers 
                (PeerId, Name, Address, LastSeen, ConnectionType)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                PeerInstance.Address,
                PeerInstance.Name,
                PeerInstance.Address,
                datetime.now().isoformat(),
                PeerInstance.ConnectionType
            ))
            self.Connection.commit()
            AppLogger.Info(f"Peer Saved: {PeerInstance.Name}")
            
        except Exception as E:
            AppLogger.Error(f"Failed To Save Peer: {E}")
    
    def Close(self):
        """
        Close Database Connection
        """
        if self.Connection:
            self.Connection.close()
            AppLogger.Info("Database Connection Closed")
