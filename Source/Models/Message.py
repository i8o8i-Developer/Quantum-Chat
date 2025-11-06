class Message:
    """
    Message Class Representing A Chat Message
    Includes Encryption, Sender/Receiver Info, And Timestamps
    """

    def __init__(self, Sender, Receiver, Content, Timestamp, MessageId=None, IsEncrypted=True, Type="message"):
        """
        Initialize A Message Instance

        Args:
            Sender (str): Name Of The Message Sender
            Receiver (str): Name Of The Message Receiver
            Content (str): Message Content (May Be Encrypted)
            Timestamp (str): When The Message Was Sent
            MessageId (str): Unique Identifier For The Message
            IsEncrypted (bool): Whether The Content Is Encrypted
            Type (str): Message Type (message, key_exchange, file_transfer)
        """
        self.Sender = Sender
        self.Receiver = Receiver
        self.Content = Content
        self.Timestamp = Timestamp
        self.MessageId = MessageId or self.GenerateMessageId()
        self.IsEncrypted = IsEncrypted
        self.Type = Type
        self.DeliveryStatus = "sent"  # sent, delivered, read

    def GenerateMessageId(self):
        """
        Generate A Unique Message ID

        Returns:
            str: Unique Identifier
        """
        import uuid
        import hashlib

        # Create Unique ID Based On Content And Timestamp
        UniqueString = f"{self.Sender}{self.Receiver}{self.Content}{self.Timestamp}"
        return hashlib.sha256(UniqueString.encode()).hexdigest()[:16]

    def ToDict(self):
        """
        Convert Message To Dictionary For Serialization

        Returns:
            dict: Dictionary Representation Of Message
        """
        return {
            "Sender": self.Sender,
            "Receiver": self.Receiver,
            "Content": self.Content,
            "Timestamp": self.Timestamp,
            "MessageId": self.MessageId,
            "IsEncrypted": self.IsEncrypted,
            "Type": self.Type,
            "DeliveryStatus": self.DeliveryStatus
        }

    @classmethod
    def FromDict(cls, Data):
        """
        Create Message From Dictionary

        Args:
            Data (dict): Dictionary Containing Message Data

        Returns:
            Message: Message Instance
        """
        return cls(
            Sender=Data["Sender"],
            Receiver=Data["Receiver"],
            Content=Data["Content"],
            Timestamp=Data["Timestamp"],
            MessageId=Data.get("MessageId"),
            IsEncrypted=Data.get("IsEncrypted", True),
            Type=Data.get("Type", "message")
        )

    def MarkAsDelivered(self):
        """
        Mark Message As Delivered
        """
        self.DeliveryStatus = "delivered"

    def MarkAsRead(self):
        """
        Mark Message As Read
        """
        self.DeliveryStatus = "read"

    def __str__(self):
        """
        String Representation Of Message

        Returns:
            str: Formatted Message Information
        """
        EncryptedStatus = "Encrypted" if self.IsEncrypted else "Plain"
        return f"Message(Id={self.MessageId}, From={self.Sender}, To={self.Receiver}, Status={self.DeliveryStatus}, {EncryptedStatus})"

    def __eq__(self, Other):
        """
        Equality Comparison Based On MessageId

        Args:
            Other: Another Message Instance

        Returns:
            bool: True If Messages Are Equal
        """
        if not isinstance(Other, Message):
            return False
        return self.MessageId == Other.MessageId

    def __hash__(self):
        """
        Hash Function For Message

        Returns:
            int: Hash Value
        """
        return hash(self.MessageId)