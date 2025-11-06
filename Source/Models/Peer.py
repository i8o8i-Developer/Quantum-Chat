# Peer.py
# Data Model For A Peer In The P2P Network
# Represents A Connected Device With Networking Information

class Peer:
    """
    Peer Class Representing A Network Participant
    Contains Connection Details And Cryptographic Keys
    """

    def __init__(self, Name, Address, Port=0, PublicKey=None, ConnectionType="wifi"):
        """
        Initialize A Peer Instance

        Args:
            Name (str): Display Name Of The Peer
            Address (str): Network Address (IP Or Bluetooth MAC)
            Port (int): Port Number For Connection
            PublicKey (bytes): Public Key For Encryption
            ConnectionType (str): Type Of Connection (wifi/bluetooth)
        """
        self.Name = Name
        self.Address = Address
        self.Port = Port
        self.PublicKey = PublicKey
        self.ConnectionType = ConnectionType
        self.IsConnected = False
        self.LastSeen = None

    def ToDict(self):
        """
        Convert Peer To Dictionary For Serialization

        Returns:
            dict: Dictionary Representation Of Peer
        """
        return {
            "Name": self.Name,
            "Address": self.Address,
            "Port": self.Port,
            "PublicKey": self.PublicKey.hex() if self.PublicKey else None,
            "ConnectionType": self.ConnectionType,
            "IsConnected": self.IsConnected,
            "LastSeen": self.LastSeen
        }

    @classmethod
    def FromDict(cls, Data):
        """
        Create Peer From Dictionary

        Args:
            Data (dict): Dictionary Containing Peer Data

        Returns:
            Peer: Peer Instance
        """
        PublicKey = bytes.fromhex(Data["PublicKey"]) if Data.get("PublicKey") else None
        PeerInstance = cls(
            Name=Data["Name"],
            Address=Data["Address"],
            Port=Data.get("Port", 0),
            PublicKey=PublicKey,
            ConnectionType=Data.get("ConnectionType", "wifi")
        )
        PeerInstance.IsConnected = Data.get("IsConnected", False)
        PeerInstance.LastSeen = Data.get("LastSeen")
        return PeerInstance

    def __str__(self):
        """
        String Representation Of Peer

        Returns:
            str: Formatted Peer Information
        """
        return f"Peer(Name={self.Name}, Address={self.Address}, Type={self.ConnectionType})"

    def __eq__(self, Other):
        """
        Equality Comparison Based On Address And Name

        Args:
            Other: Another Peer Instance

        Returns:
            bool: True If Peers Are Equal
        """
        if not isinstance(Other, Peer):
            return False
        return self.Address == Other.Address and self.Name == Other.Name

    def __hash__(self):
        """
        Hash Function For Peer (Used In Sets/Dicts)

        Returns:
            int: Hash Value
        """
        return hash((self.Address, self.Name))