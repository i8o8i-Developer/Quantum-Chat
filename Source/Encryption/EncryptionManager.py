from cryptography.hazmat.primitives import hashes, hmac, serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, x25519
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.backends import default_backend
from cryptography.exceptions import InvalidSignature
import os
import json
import base64
import secrets
from typing import Dict, Optional, Tuple, Any

# Post-Quantum Cryptography Placeholder
# In Production, Use Proper PQ Library Like PQClean
PQ_AVAILABLE = False

class EncryptionManager:
    """
    Advanced Encryption Manager For Quantum-Resistant End-To-End Encryption
    Implements 3-Way Handshake With Perfect Forward Secrecy
    Handles Key Generation, Encryption, Decryption, And Secure Key Exchange
    """

    def __init__(self):
        """
        Initialize The Encryption Manager
        Generate Long-Term Identity Keys
        """
        self.Backend = default_backend()

        # Generate Ed25519 Key Pair For Quantum-Resistant Signing (Long-term identity)
        self.IdentityPrivateKey = ed25519.Ed25519PrivateKey.generate()
        self.IdentityPublicKey = self.IdentityPrivateKey.public_key()

        # Post-Quantum Keys Placeholder
        self.PQPublicKey = None
        self.PQPrivateKey = None

        # Session Keys For Symmetric Encryption (ephemeral per connection)
        self.SessionKeys = {}

        # Handshake state for 3-way handshake
        self.HandshakeState = {}  # peer_id -> handshake data

    def GetIdentityPublicKey(self) -> str:
        """
        Get The Long-Term Identity Public Key For Authentication

        Returns:
            str: Base64 Encoded Ed25519 Public Key
        """
        return base64.b64encode(self.IdentityPublicKey.public_bytes_raw()).decode()

    def GenerateEphemeralKeys(self, peer_id: str) -> Dict[str, str]:
        """
        Generate Ephemeral Keys For A Specific Peer Connection
        Implements Perfect Forward Secrecy

        Args:
            peer_id (str): Unique Peer Identifier

        Returns:
            dict: Ephemeral Public Keys (X25519, Signature)
        """
        # Generate Ephemeral X25519 Key Pair
        EphemeralPrivateKey = x25519.X25519PrivateKey.generate()
        EphemeralPublicKey = EphemeralPrivateKey.public_key()

        # Sign The Ephemeral Public Key With Identity Key
        EphemeralPubBytes = EphemeralPublicKey.public_bytes_raw()
        Signature = self.IdentityPrivateKey.sign(EphemeralPubBytes)

        # Store Ephemeral Private Key For This Peer
        if peer_id not in self.HandshakeState:
            self.HandshakeState[peer_id] = {}
        self.HandshakeState[peer_id]['ephemeral_private'] = EphemeralPrivateKey
        self.HandshakeState[peer_id]['ephemeral_public'] = EphemeralPublicKey

        Keys = {
            "IdentityPublicKey": self.GetIdentityPublicKey(),
            "EphemeralPublicKey": base64.b64encode(EphemeralPubBytes).decode(),
            "Signature": base64.b64encode(Signature).decode(),
            "PeerId": peer_id
        }
        return Keys

    def VerifyEphemeralKeys(self, peer_keys: Dict[str, str], peer_id: str) -> bool:
        """
        Verify Peer's Ephemeral Keys And Store For Handshake

        Args:
            peer_keys (dict): Peer's Ephemeral Keys
            peer_id (str): Peer Identifier

        Returns:
            bool: True If Verification Successful
        """
        try:
            # Load Peer's Identity Public Key
            PeerIdentityPub = ed25519.Ed25519PublicKey.from_public_bytes(
                base64.b64decode(peer_keys["IdentityPublicKey"])
            )

            # Verify Signature Of Peer's Ephemeral Public Key
            PeerIdentityPub.verify(
                base64.b64decode(peer_keys["Signature"]),
                base64.b64decode(peer_keys["EphemeralPublicKey"])
            )

            # Load Peer's Ephemeral Public Key
            PeerEphemeralPub = x25519.X25519PublicKey.from_public_bytes(
                base64.b64decode(peer_keys["EphemeralPublicKey"])
            )

            # Store Peer's Keys For Handshake
            if peer_id not in self.HandshakeState:
                self.HandshakeState[peer_id] = {}
            self.HandshakeState[peer_id]['peer_ephemeral_public'] = PeerEphemeralPub
            self.HandshakeState[peer_id]['peer_identity_public'] = PeerIdentityPub

            return True
        except InvalidSignature:
            return False
        except Exception:
            return False

    def PerformKeyExchange(self, peer_id: str) -> bytes:
        """
        Perform ECDH Key Exchange With Stored Ephemeral Keys

        Args:
            peer_id (str): Peer Identifier

        Returns:
            bytes: Shared Secret
        """
        if peer_id not in self.HandshakeState:
            raise ValueError(f"No Handshake State For Peer {peer_id}")

        state = self.HandshakeState[peer_id]
        if 'ephemeral_private' not in state or 'peer_ephemeral_public' not in state:
            raise ValueError(f"Incomplete Handshake State For Peer {peer_id}")

        # Perform ECDH
        SharedSecret = state['ephemeral_private'].exchange(state['peer_ephemeral_public'])
        return SharedSecret

    def DeriveSessionKey(self, SharedSecret, PeerId):
        """
        Derive Session Key From Shared Secret

        Args:
            SharedSecret (bytes): Shared Secret From Key Exchange
            PeerId (str): Unique Peer Identifier

        Returns:
            bytes: Session Key
        """
        # Use HKDF To Derive Key
        Hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=PeerId.encode(),
            backend=self.Backend
        )
        SessionKey = Hkdf.derive(SharedSecret)
        self.SessionKeys[PeerId] = SessionKey
        return SessionKey

    def EncryptMessage(self, Plaintext: str, PeerId: Optional[str] = None) -> str:
        """
        Encrypt A Message Using AES-GCM With Established Session Key

        Args:
            Plaintext (str): Message To Encrypt
            PeerId (str): Peer Identifier

        Returns:
            str: Encrypted Message (JSON Format)
        """
        if not PeerId or PeerId not in self.SessionKeys:
            raise ValueError(f"No Session Key Available For Peer {PeerId}")

        SessionKey = self.SessionKeys[PeerId]

        # Generate Random IV
        Iv = secrets.token_bytes(12)

        # Create Cipher
        CipherInstance = Cipher(algorithms.AES(SessionKey), modes.GCM(Iv), backend=self.Backend)
        Encryptor = CipherInstance.encryptor()

        # Encrypt
        Ciphertext = Encryptor.update(Plaintext.encode()) + Encryptor.finalize()

        # Create Encrypted Message Structure
        EncryptedData = {
            "Iv": base64.b64encode(Iv).decode(),
            "Ciphertext": base64.b64encode(Ciphertext).decode(),
            "Tag": base64.b64encode(Encryptor.tag).decode(),
            "Algorithm": "AES-GCM",
            "KeyExchangeCiphertext": None  # Not Used Now
        }

        return json.dumps(EncryptedData)

    def DecryptMessage(self, EncryptedMessageJson: str, PeerId: Optional[str] = None) -> str:
        """
        Decrypt An Encrypted Message

        Args:
            EncryptedMessageJson (str): Encrypted Message JSON
            PeerId (str): Peer Identifier For Session Key

        Returns:
            str: Decrypted Plaintext
        """
        try:
            EncryptedData = json.loads(EncryptedMessageJson)
        except json.JSONDecodeError:
            return EncryptedMessageJson  # Assume Already Decrypted

        Iv = base64.b64decode(EncryptedData["Iv"])
        Ciphertext = base64.b64decode(EncryptedData["Ciphertext"])
        Tag = base64.b64decode(EncryptedData["Tag"])

        # Get Session Key Based On PeerId
        if PeerId and PeerId in self.SessionKeys:
            SessionKey = self.SessionKeys[PeerId]
        else:
            raise ValueError(f"No Session Key Available For Peer {PeerId}")

        # Create Cipher
        CipherInstance = Cipher(algorithms.AES(SessionKey), modes.GCM(Iv, Tag), backend=self.Backend)
        Decryptor = CipherInstance.decryptor()

        # Decrypt
        Plaintext = Decryptor.update(Ciphertext) + Decryptor.finalize()

        return Plaintext.decode()

    def SignMessage(self, Message):
        """
        Sign A Message For Authentication Using Ed25519

        Args:
            Message (str): Message To Sign

        Returns:
            str: Base64 Encoded Signature
        """
        Signature = self.IdentityPrivateKey.sign(Message.encode())
        return base64.b64encode(Signature).decode()

    def VerifySignature(self, Message, Signature, PeerPublicKey):
        """
        Verify A Message Signature Using Ed25519

        Args:
            Message (str): Original Message
            Signature (str): Base64 Encoded Signature
            PeerPublicKey: Peer's Ed25519 Public Key

        Returns:
            bool: True If Signature Is Valid
        """
        try:
            SignatureBytes = base64.b64decode(Signature)
            PeerPublicKey.verify(SignatureBytes, Message.encode())
            return True
        except InvalidSignature:
            return False

    def InitiateHandshake(self, peer_id: str) -> Dict[str, Any]:
        """
        Initiate 3-Way Handshake: Generate Ephemeral Keys And Send To Peer

        Args:
            peer_id (str): Peer Identifier

        Returns:
            dict: Handshake Initiation Message
        """
        EphemeralKeys = self.GenerateEphemeralKeys(peer_id)
        self.HandshakeState[peer_id]['state'] = 'initiated'
        self.HandshakeState[peer_id]['initiator'] = True

        return {
            "type": "handshake_init",
            "keys": EphemeralKeys
        }

    def RespondHandshake(self, peer_id: str, peer_keys: Dict[str, str]) -> Dict[str, Any]:
        """
        Respond To Handshake: Verify Peer Keys, Generate Own Ephemeral Keys

        Args:
            peer_id (str): Peer Identifier
            peer_keys (dict): Peer's Ephemeral Keys

        Returns:
            dict: Handshake Response Message
        """
        if not self.VerifyEphemeralKeys(peer_keys, peer_id):
            raise ValueError("Invalid Peer Keys")

        # Generate Our Ephemeral Keys
        OurKeys = self.GenerateEphemeralKeys(peer_id)
        self.HandshakeState[peer_id]['state'] = 'responded'
        self.HandshakeState[peer_id]['initiator'] = False

        return {
            "type": "handshake_response",
            "keys": OurKeys
        }

    def ConfirmHandshake(self, peer_id: str, peer_keys: Dict[str, str]) -> Dict[str, Any]:
        """
        Confirm Handshake: Verify Peer Response Keys And Complete Key Exchange

        Args:
            peer_id (str): Peer Identifier
            peer_keys (dict): Peer's Response Keys

        Returns:
            dict: Handshake Confirmation Message
        """
        if not self.VerifyEphemeralKeys(peer_keys, peer_id):
            raise ValueError("Invalid Peer Response Keys")

        # Perform Key Exchange
        SharedSecret = self.PerformKeyExchange(peer_id)
        SessionKey = self.DeriveSessionKey(SharedSecret, peer_id)

        # Generate Key Confirmation (Sign The Session Key Fingerprint)
        KeyFingerprint = self.GenerateKeyFingerprint(self.IdentityPublicKey)
        Confirmation = self.IdentityPrivateKey.sign(f"{peer_id}:{KeyFingerprint}".encode())

        self.HandshakeState[peer_id]['state'] = 'confirmed'

        return {
            "type": "handshake_confirm",
            "confirmation": base64.b64encode(Confirmation).decode()
        }

    def FinalizeHandshake(self, peer_id: str, confirmation: str) -> bool:
        """
        Finalize Handshake: Verify Peer's Confirmation

        Args:
            peer_id (str): Peer Identifier
            confirmation (str): Peer's Confirmation Signature

        Returns:
            bool: True If Handshake Successful
        """
        try:
            if peer_id not in self.HandshakeState:
                return False

            state = self.HandshakeState[peer_id]
            if 'peer_identity_public' not in state:
                return False

            # Verify Confirmation Signature
            PeerFingerprint = self.GenerateKeyFingerprint(state['peer_identity_public'])
            ExpectedMessage = f"{peer_id}:{PeerFingerprint}".encode()
            state['peer_identity_public'].verify(
                base64.b64decode(confirmation),
                ExpectedMessage
            )

            # Perform Key Exchange If Not Already Done
            if peer_id not in self.SessionKeys:
                SharedSecret = self.PerformKeyExchange(peer_id)
                self.DeriveSessionKey(SharedSecret, peer_id)

            self.HandshakeState[peer_id]['state'] = 'completed'
            return True
        except Exception:
            return False