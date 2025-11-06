# FileTransfer.py
# Handles File Transfer Between Peers
# Implements Secure File Sharing With Encryption

import os
import hashlib
import base64
from Utils.Logger import AppLogger

class FileTransfer:
    """
    File Transfer Manager For Secure P2P File Sharing
    """
    
    def __init__(self, EncryptionManager):
        """
        Initialize File Transfer With Encryption Manager
        
        Args:
            EncryptionManager: Instance Of EncryptionManager
        """
        self.EncryptionManager = EncryptionManager
        self.ChunkSize = 8192  # 8KB Chunks
    
    def SendFile(self, FilePath, PeerId):
        """
        Send File To Peer With Encryption
        
        Args:
            FilePath: Path To File To Send
            PeerId: Peer Identifier For Encryption
            
        Returns:
            str: Encrypted File Content As Base64
        """
        try:
            # Read File Content
            with open(FilePath, 'rb') as File:
                Content = File.read()
            
            # Encode To Base64 For Text Handling
            ContentB64 = base64.b64encode(Content).decode()
            
            # Encrypt Using Session Key
            Encrypted = self.EncryptionManager.EncryptMessage(ContentB64, PeerId=PeerId)
            
            AppLogger.Info(f"File Encrypted For Sending: {FilePath}")
            return Encrypted
            
        except Exception as E:
            AppLogger.Error(f"File Send Error: {E}")
            raise
    
    def ReceiveFile(self, EncryptedContent, SavePath, PeerId):
        """
        Receive And Decrypt File From Peer
        
        Args:
            EncryptedContent: Encrypted File Content
            SavePath: Path To Save Decrypted File
            PeerId: Peer Identifier For Decryption
        """
        try:
            # Decrypt Content
            DecryptedB64 = self.EncryptionManager.DecryptMessage(EncryptedContent, PeerId=PeerId)
            
            # Decode From Base64
            Content = base64.b64decode(DecryptedB64)
            
            # Save To File
            with open(SavePath, 'wb') as File:
                File.write(Content)
            
            AppLogger.Info(f"File Decrypted And Saved: {SavePath}")
            
        except Exception as E:
            AppLogger.Error(f"File Receive Error: {E}")
            raise
    
    def CalculateFileHash(self, FilePath: str) -> str:
        """
        Calculate SHA256 Hash Of File For Integrity Verification
        
        Args:
            FilePath: Path To File
            
        Returns:
            str: Hex Hash String
        """
        Hasher = hashlib.sha256()
        try:
            with open(FilePath, 'rb') as File:
                while Chunk := File.read(self.ChunkSize):
                    Hasher.update(Chunk)
            return Hasher.hexdigest()
        except Exception as E:
            AppLogger.Error(f"Error Calculating File Hash: {E}")
            return ""
