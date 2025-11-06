# PeerManager.py
# Manages Peer Discovery, Connection, And Message Routing
# Handles Bluetooth P2P Communication With Bleak For Windows

import asyncio
import socket
import json
import threading
import platform
import datetime
from PyQt6.QtCore import QObject, pyqtSignal
from typing import List, Optional, Dict

# Check Platform For Bluetooth Support
CurrentPlatform = platform.system()
BLUETOOTH_AVAILABLE = False
BluetoothModule = None

# Windows Uses Bleak For BLE Support
if CurrentPlatform == "Windows":
    try:
        from bleak import BleakScanner, BleakClient
        BLUETOOTH_AVAILABLE = True
        BluetoothModule = "bleak"
        print("✓ Windows Bluetooth BLE Support Enabled Via Bleak")
    except ImportError:
        print("⚠ Bleak Not Available - Install With: pip install bleak")
        print("  Falling Back To TCP/IP Networking")
# Linux Uses PyBluez For Classic Bluetooth
elif CurrentPlatform == "Linux":
    try:
        import bluetooth
        BLUETOOTH_AVAILABLE = True
        BluetoothModule = "pybluez"
        print("✓ Linux Bluetooth Support Enabled Via PyBluez")
    except ImportError:
        print("⚠ PyBluez Not Available - Install With: pip install pybluez")
        print("  Falling Back To TCP/IP Networking")
else:
    print(f"⚠ Bluetooth Not Supported On {CurrentPlatform}")
    print("  Using TCP/IP Networking Only")

import time

from Models.Peer import Peer
from Models.Message import Message
from Encryption.EncryptionManager import EncryptionManager
from Utils.Logger import AppLogger
from Utils.FileTransfer import FileTransfer
from Config import Config

class PeerManager(QObject):
    """
    Peer Manager For P2P Network Operations
    Handles Discovery, Connection, And Message Exchange
    With Enhanced Status Reporting And Error Handling
    """

    PeerDiscovered = pyqtSignal(Peer)
    MessageReceived = pyqtSignal(Message)
    ConnectionStatusChanged = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        # Always Use TCP For Cross-Platform Compatibility
        self.LocalPeer = Peer(
            Config.UserName,
            self.GetLocalAddress(),
            Config.TcpPort,
            ConnectionType="tcp"
        )
        self.DiscoveredPeers: Dict[str, Peer] = {}
        self.ConnectedPeers: Dict[str, Peer] = {}
        self.ServerSocket: Optional[socket.socket] = None
        self.ClientSockets: Dict[str, socket.socket] = {}
        # Track Accept Task So It Can Be Cancelled Cleanly During Shutdown
        self.AcceptTask: Optional[asyncio.Task] = None
        self.IsDiscovering: bool = False
        self.EncryptionManager = EncryptionManager()
        self.FileTransfer = FileTransfer(self.EncryptionManager)
        self.DiscoveryThread: Optional[threading.Thread] = None

        # Update Local Peer With Public Key
        self.LocalPeer.PublicKey = self.EncryptionManager.IdentityPublicKey.public_bytes_raw()

        AppLogger.Info(f"PeerManager Initialized - Platform: {CurrentPlatform}, Module: TCP (Universal)")

    def GetLocalAddress(self) -> str:
        """
        Get The Local Address (IP For TCP, Bluetooth MAC For Bluetooth)

        Returns:
            str: Local Address
        """
        # Windows With Bleak - Use TCP/IP Address
        if CurrentPlatform == "Windows":
            try:
                # Get Local IP Address
                Sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                Sock.connect(("8.8.8.8", 80))
                LocalIP = Sock.getsockname()[0]
                Sock.close()
                AppLogger.Info(f"Local Address (Windows TCP): {LocalIP}")
                return LocalIP
            except Exception as E:
                AppLogger.Warning(f"Could Not Get Local IP: {E}")
                return "127.0.0.1"
        
        # Linux With PyBluez - Use Bluetooth MAC
        elif CurrentPlatform == "Linux" and BLUETOOTH_AVAILABLE:
            try:
                import bluetooth
                BluetoothMAC = bluetooth.read_local_bdaddr()[0]
                AppLogger.Info(f"Local Address (Linux Bluetooth): {BluetoothMAC}")
                return BluetoothMAC
            except Exception as E:
                AppLogger.Warning(f"Could Not Get Bluetooth MAC: {E}")
                return "00:00:00:00:00:00"
        
        # Fallback To TCP IP
        else:
            try:
                Sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                Sock.connect(("8.8.8.8", 80))
                LocalIP = Sock.getsockname()[0]
                Sock.close()
                return LocalIP
            except:
                return "127.0.0.1"

    async def StartDiscovery(self):
        """
        Start Peer Discovery
        Always Use TCP/IP For Cross-Platform Compatibility
        """
        if self.IsDiscovering:
            AppLogger.Warning("Discovery Already In Progress")
            return

        self.IsDiscovering = True
        self.ConnectionStatusChanged.emit("Starting Peer Discovery...")
        AppLogger.Info(f"Starting Discovery On {CurrentPlatform} Using TCP (Universal)")

        try:
            # Prefer Bluetooth Discovery On Linux When Available
            if CurrentPlatform == "Linux" and BLUETOOTH_AVAILABLE and BluetoothModule == "pybluez":
                await self.StartPyBluezDiscovery()
            else:
                await self.StartTcpDiscovery()
        except Exception as E:
            AppLogger.Error(f"Discovery Error: {E}")
            self.ConnectionStatusChanged.emit(f"Discovery Error: {str(E)}")
        finally:
            self.IsDiscovering = False
            self.ConnectionStatusChanged.emit("Discovery Complete")

    async def StopDiscovery(self):
        """
        Stop Peer Discovery With Cleanup
        """
        AppLogger.Info("Stopping Peer Discovery")
        self.IsDiscovering = False
        self.ConnectionStatusChanged.emit("Peer Discovery Stopped")

    async def StartBluetoothDiscovery(self):
        """
        Start Bluetooth Peer Discovery (Linux Only With PyBluez)
        Note: Windows Does Not Support Classic Bluetooth RFCOMM In Python
        """
        if not BLUETOOTH_AVAILABLE:
            AppLogger.Warning("Bluetooth Support Not Available, Skipping Discovery")
            self.ConnectionStatusChanged.emit("Bluetooth Not Available - Using TCP")
            await self.StartTcpDiscovery()
            return

        # Only Linux With PyBluez Supports Classic Bluetooth
        if BluetoothModule == "pybluez" and CurrentPlatform == "Linux":
            AppLogger.Info("Starting PyBluez Classic Bluetooth Discovery (Linux)")
            await self.StartPyBluezDiscovery()
        else:
            AppLogger.Info("Classic Bluetooth Not Available - Using TCP Discovery")
            await self.StartTcpDiscovery()

    async def StartPyBluezDiscovery(self):
        """
        Start Linux Classic Bluetooth Discovery Using PyBluez
        Uses RFCOMM Protocol For P2P Communication
        """
        def DiscoverBluetooth():
            try:
                import bluetooth
                AppLogger.Info("Starting PyBluez Bluetooth Device Discovery")
                self.ConnectionStatusChanged.emit("Scanning For Bluetooth Devices...")
                
                # Discover Nearby Bluetooth Devices
                NearbyDevices = bluetooth.discover_devices(
                    duration=8,
                    lookup_names=True,
                    flush_cache=True
                )
                
                AppLogger.Info(f"Discovered {len(NearbyDevices)} Bluetooth Devices")
                self.ConnectionStatusChanged.emit(f"Found {len(NearbyDevices)} Bluetooth Device(s)")
                
                for Addr, Name in NearbyDevices:
                    if Name:  # Ensure Name Is Not Empty
                        BluetoothPeer = Peer(Name, Addr, Config.DefaultPort, ConnectionType="bluetooth")
                        self.OnPeerDiscovered(BluetoothPeer)
                        AppLogger.Info(f"Discovered Bluetooth Peer: {Name} at {Addr}")
                    else:
                        AppLogger.Warning(f"Discovered Device With No Name At {Addr}")
            
            except Exception as E:
                AppLogger.Error(f"Bluetooth Discovery Error: {E}")
                self.ConnectionStatusChanged.emit(f"Bluetooth Discovery Error: {str(E)}")

        # Run In Thread To Avoid Blocking
        try:
            Loop = asyncio.get_event_loop()
            await Loop.run_in_executor(None, DiscoverBluetooth)
        except Exception as E:
            AppLogger.Error(f"Error Running Bluetooth Discovery: {E}")
            self.ConnectionStatusChanged.emit("Bluetooth Discovery Failed")

    async def StartTcpDiscovery(self):
        """
        Start TCP Peer Discovery Using UDP Multicast
        """
        def DiscoverTcp():
            try:
                AppLogger.Info("Starting TCP Device Discovery Via Multicast")
                
                # Create UDP Socket For Multicast
                UdpSock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
                UdpSock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                # Enable Multicast Loopback For Local Testing (Allows Two Instances On Same Host To Discover Each Other)
                UdpSock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 1)
                
                # Bind To Discovery Port
                UdpSock.bind(("", Config.DiscoveryPort))
                
                # Join Multicast Group
                import struct
                MreqGroup = struct.pack("4sl", socket.inet_aton(Config.MulticastGroup), socket.INADDR_ANY)
                UdpSock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, MreqGroup)
                UdpSock.settimeout(Config.DiscoveryTimeout)
                
                # Send Discovery Announcement
                BroadcastMessage = json.dumps({
                    "Type": "discovery",
                    "Name": self.LocalPeer.Name,
                    "Address": self.LocalPeer.Address,
                    "Port": self.LocalPeer.Port
                })
                UdpSock.sendto(BroadcastMessage.encode(), (Config.MulticastGroup, Config.DiscoveryPort))
                AppLogger.Info("Discovery Announcement Sent")
                
                # Listen For Peers
                StartTime = time.time()
                while (time.time() - StartTime) < Config.DiscoveryTimeout:
                    try:
                        Data, Addr = UdpSock.recvfrom(1024)
                        PeerAddress = Addr[0]
                        PeerPort = Addr[1]
                        # Ignore Our Own Messages Only If Both Address And Port Match
                        if PeerAddress == self.LocalPeer.Address and PeerPort == self.LocalPeer.Port:
                            continue
                        
                        try:
                            Message = json.loads(Data.decode())
                            if Message.get("Type") == "discovery":
                                # Respond With Our Info
                                ResponseMessage = json.dumps({
                                    "Type": "discovery_response",
                                    "Name": self.LocalPeer.Name,
                                    "Address": self.LocalPeer.Address,
                                    "Port": self.LocalPeer.Port
                                })
                                UdpSock.sendto(ResponseMessage.encode(), Addr)
                                
                                # Add The Peer
                                PeerName = Message["Name"]
                                PeerPort = int(Message["Port"])
                                TcpPeer = Peer(PeerName, PeerAddress, PeerPort, ConnectionType="tcp")
                                self.OnPeerDiscovered(TcpPeer)
                                AppLogger.Info(f"Discovered TCP Peer: {PeerName} At {PeerAddress}:{PeerPort}")
                            
                            elif Message.get("Type") == "discovery_response":
                                # Add Responding Peer
                                PeerName = Message["Name"]
                                PeerPort = int(Message["Port"])
                                TcpPeer = Peer(PeerName, PeerAddress, PeerPort, ConnectionType="tcp")
                                self.OnPeerDiscovered(TcpPeer)
                                AppLogger.Info(f"Discovered TCP Peer (Response): {PeerName} At {PeerAddress}:{PeerPort}")
                        except json.JSONDecodeError:
                            pass
                    except socket.timeout:
                        continue
                
                UdpSock.close()
                AppLogger.Info(f"Discovery Complete - Found {len(self.DiscoveredPeers)} Peers")

            except Exception as E:
                AppLogger.Error(f"TCP Discovery Error: {E}")

        # Run In Thread
        try:
            Loop = asyncio.get_event_loop()
            await Loop.run_in_executor(None, DiscoverTcp)
        except Exception as E:
            AppLogger.Error(f"Error Running TCP Discovery: {E}")
            self.ConnectionStatusChanged.emit("Discovery Failed")

    def OnPeerDiscovered(self, PeerInstance):
        """
        Handle Peer Discovery

        Args:
            PeerInstance (Peer): Discovered Peer
        """
        if PeerInstance.Address not in self.DiscoveredPeers:
            self.DiscoveredPeers[PeerInstance.Address] = PeerInstance
            self.PeerDiscovered.emit(PeerInstance)

    async def ConnectToPeer(self, PeerInstance):
        """
        Connect To A Discovered Peer

        Args:
            PeerInstance (Peer): Peer To Connect To
        """
        # Avoid Simultaneous Connections: Only Connect If Local Port > Peer Port, Or If Equal, Local Name > Peer Name
        if self.LocalPeer.Port < PeerInstance.Port or (self.LocalPeer.Port == PeerInstance.Port and self.LocalPeer.Name <= PeerInstance.Name):
            AppLogger.Info(f"Skipping Connection To {PeerInstance.Name} As Local Port {self.LocalPeer.Port} <= Peer Port {PeerInstance.Port} Or Names Equal/Tie")
            return
        
        try:
            AppLogger.Info(f"Attempting To Connect To Peer: {PeerInstance.Name} at {PeerInstance.Address}")
            if PeerInstance.ConnectionType == "bluetooth":
                # Bluetooth Connection
                if BLUETOOTH_AVAILABLE:
                    Sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
                    Sock.connect((PeerInstance.Address, 1))  # Port 1 for RFCOMM
                    self.ClientSockets[PeerInstance.Address] = Sock

                    # Start Listening For Messages
                    asyncio.create_task(self.ListenForMessages(Sock, PeerInstance))
                    AppLogger.Info(f"Successfully Connected To {PeerInstance.Name}")
                else:
                    raise Exception("Bluetooth Not Available")
            elif PeerInstance.ConnectionType == "tcp":
                # TCP Connection
                Sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                await asyncio.get_event_loop().sock_connect(Sock, (PeerInstance.Address, PeerInstance.Port))
                self.ClientSockets[PeerInstance.Address] = Sock

                # Start Listening For Messages
                asyncio.create_task(self.ListenForMessages(Sock, PeerInstance))
                AppLogger.Info(f"Successfully Connected To {PeerInstance.Name}")
            else:
                raise ValueError(f"Unsupported Connection Type: {PeerInstance.ConnectionType}")

            PeerInstance.IsConnected = True
            self.ConnectedPeers[PeerInstance.Address] = PeerInstance
            self.ConnectionStatusChanged.emit(f"Connected To {PeerInstance.Name}")

            # Initiate 3-Way Handshake
            HandshakeInit = self.EncryptionManager.InitiateHandshake(PeerInstance.Address)
            HandshakeMessage = Message(
                self.LocalPeer.Name,
                PeerInstance.Name,
                json.dumps(HandshakeInit),
                datetime.datetime.now().isoformat(),
                Type="handshake_init"
            )
            await self.SendMessage(HandshakeMessage, PeerInstance)

        except Exception as E:
            AppLogger.Error(f"Failed To Connect To {PeerInstance.Name}: {E}")
            self.ConnectionStatusChanged.emit(f"Connection Failed: {E}")

    async def StartServer(self, Port=None):
        """
        Start Server To Accept Incoming Connections

        Args:
            Port (int): Port To Listen On
        """
        if Port is None:
            Port = Config.DefaultPort if BLUETOOTH_AVAILABLE else Config.TcpPort

        try:
            if BLUETOOTH_AVAILABLE and BluetoothModule == "pybluez":
                import bluetooth
                AppLogger.Info(f"Starting Bluetooth Server On Port {Port}")
                self.ServerSocket = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
                self.ServerSocket.bind(("", Port))
                self.ServerSocket.listen(5)
                self.LocalPeer.Port = Port

                AppLogger.Info(f"Bluetooth Server Started On Port {self.LocalPeer.Port}")
                # Start Accepting Connections In Background
                # Schedule Accept Loop And Keep Reference For Shutdown
                self.AcceptTask = asyncio.create_task(self.AcceptConnections())
                AppLogger.Info("AcceptConnections Task Scheduled (pybluez)")
                # Notify UI That Server Is Running
                try:
                    self.ConnectionStatusChanged.emit(f"Server Running On Port {self.LocalPeer.Port}")
                except Exception:
                    AppLogger.Warning("Failed To Emit ConnectionStatusChanged For Server Start (pybluez)")
                return
            elif BLUETOOTH_AVAILABLE and BluetoothModule == "bleak":
                # BLE Does Not Support Server Mode, Fall Back To TCP
                AppLogger.Warning("BLE Does Not Support Server Mode, Using TCP Fallback")
                AppLogger.Info(f"Starting TCP Server On Port {Config.TcpPort}")
                self.ServerSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                try:
                    self.ServerSocket.bind(('0.0.0.0', Config.TcpPort))
                except OSError as E:
                    AppLogger.Warning(f"Port {Config.TcpPort} In Use, Binding To Random Port: {E}")
                    self.ServerSocket.bind(('0.0.0.0', 0))
                self.ServerSocket.listen(5)
                self.LocalPeer.Port = self.ServerSocket.getsockname()[1]

                AppLogger.Info(f"TCP Server Started On Port {self.LocalPeer.Port}")
                # Start Accepting Connections In Background
                # Schedule Accept Loop And Keep Reference For Shutdown
                self.AcceptTask = asyncio.create_task(self.AcceptConnections())
                AppLogger.Info("AcceptConnections Task Scheduled (bleak/tcp fallback)")
                try:
                    self.ConnectionStatusChanged.emit(f"Server Running On Port {self.LocalPeer.Port}")
                except Exception:
                    AppLogger.Warning("Failed To Emit ConnectionStatusChanged For Server Start (bleak)")
                return
            else:
                AppLogger.Info(f"Starting TCP Server On Port {Port}")
                self.ServerSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.ServerSocket.bind(('0.0.0.0', Port))
                self.ServerSocket.listen(5)
                self.LocalPeer.Port = self.ServerSocket.getsockname()[1]

                AppLogger.Info(f"TCP Server Started On Port {self.LocalPeer.Port}")

                # Start Accepting Connections In Background
                # Schedule Accept Loop And Keep Reference For Shutdown
                self.AcceptTask = asyncio.create_task(self.AcceptConnections())
                AppLogger.Info("AcceptConnections Task Scheduled (tcp)")
                try:
                    self.ConnectionStatusChanged.emit(f"Server Running On Port {self.LocalPeer.Port}")
                except Exception:
                    AppLogger.Warning("Failed To Emit ConnectionStatusChanged For Server Start (tcp)")
                return

            while True:
                try:
                    if BLUETOOTH_AVAILABLE:
                        ClientSock, Addr = await asyncio.get_event_loop().sock_accept(self.ServerSocket)
                        PeerAddr = Addr[0]
                    else:
                        ClientSock, Addr = await asyncio.get_event_loop().sock_accept(self.ServerSocket)
                        PeerAddr, PeerPort = Addr

                    AppLogger.Info(f"Incoming Connection From {PeerAddr}")
                    # Create Peer Object For Incoming Connection
                    ConnectionType = "bluetooth" if BLUETOOTH_AVAILABLE else "tcp"
                    IncomingPeer = Peer(f"Peer_{PeerAddr}", PeerAddr, Port, ConnectionType=ConnectionType)
                    self.ConnectedPeers[PeerAddr] = IncomingPeer

                    # Listen For Messages From This Peer
                    asyncio.create_task(self.ListenForMessages(ClientSock, IncomingPeer))
                except Exception as E:
                    AppLogger.Error(f"Error Accepting Connection: {E}")
                    break

        except Exception as E:
            AppLogger.Error(f"Failed To Start Server: {E}")
            self.ConnectionStatusChanged.emit(f"Server Start Failed: {E}")

    async def AcceptConnections(self):
        """
        Accept Incoming Connections In A Loop
        """
        AppLogger.Info("AcceptConnections Loop Started")
        while True:
            try:
                ClientSock, Addr = await asyncio.get_event_loop().sock_accept(self.ServerSocket)
                PeerAddr, PeerPort = Addr

                AppLogger.Info(f"Incoming Connection From {PeerAddr}")
                # Create Peer Object For Incoming Connection
                ConnectionType = "tcp"
                IncomingPeer = Peer(f"Peer_{PeerAddr}", PeerAddr, PeerPort, ConnectionType=ConnectionType)
                self.ConnectedPeers[PeerAddr] = IncomingPeer

                # Listen For Messages From This Peer
                asyncio.create_task(self.ListenForMessages(ClientSock, IncomingPeer))
            except asyncio.CancelledError:
                AppLogger.Info("AcceptConnections Task Cancelled")
                return
            except OSError as E:
                # Common When Socket Is Closed From Another Thread/Operation During Shutdown
                AppLogger.Warning(f"AcceptConnections OSError (Likely Shutdown): {E}")
                return
            except Exception as E:
                AppLogger.Error(f"Error Accepting Connection: {E}")
                return

    # def RegisterService(self):
    #     """
    #     Register This Device As A Service Using Zeroconf
    #     """
    #     if not self.ZeroconfInstance:
    #         self.ZeroconfInstance = Zeroconf()

    #     ServiceInfo = ServiceInfo(
    #         "_quantumchat._tcp.local.",
    #         f"{self.LocalPeer.Name}._quantumchat._tcp.local.",
    #         addresses=[socket.inet_aton(self.LocalPeer.Address)],
    #         port=self.LocalPeer.Port,
    #         properties={}
    #     )
    #     self.ZeroconfInstance.register_service(ServiceInfo)

    async def ListenForMessages(self, Sock, PeerInstance):
        """
        Listen For Incoming Messages From A Connected Peer

        Args:
            Sock: Socket Connection
            PeerInstance (Peer): Connected Peer
        """
    
        AppLogger.Info(f"ListenForMessages Started For {PeerInstance.Address}:{PeerInstance.Port}")
        Buffer = ""
        while True:
            try:
                Data = await asyncio.get_event_loop().sock_recv(Sock, 1024)
                if not Data:
                    break

                Buffer += Data.decode()
                while "\n" in Buffer:
                    Line, Buffer = Buffer.split("\n", 1)
                    try:
                        MessageData = json.loads(Line)
                        ReceivedMessage = Message.FromDict(MessageData)
                        AppLogger.Info(f"Received Message From {PeerInstance.Name}: {ReceivedMessage.Content[:50]}...")
                        if ReceivedMessage.Type == "key_exchange":
                            self.HandleKeyExchange(ReceivedMessage, PeerInstance)
                        elif ReceivedMessage.Type.startswith("handshake_"):
                            self.HandleHandshakeMessage(ReceivedMessage, PeerInstance)
                        elif ReceivedMessage.Type == "file_transfer":
                            self.HandleFileTransfer(ReceivedMessage, PeerInstance)
                        else:
                            self.MessageReceived.emit(ReceivedMessage)
                    except json.JSONDecodeError as E:
                        AppLogger.Warning(f"Invalid Message Format From {PeerInstance.Address}: {E}")

            except Exception as E:
                AppLogger.Error(f"Error Receiving Message From {PeerInstance.Address}: {E}")
                PeerInstance.IsConnected = False
                break

        # Connection Closed
        AppLogger.Info(f"Connection Closed With {PeerInstance.Address}")
        Sock.close()
        if PeerInstance.Address in self.ConnectedPeers:
            del self.ConnectedPeers[PeerInstance.Address]
        if PeerInstance.Address in self.ClientSockets:
            del self.ClientSockets[PeerInstance.Address]
        PeerInstance.IsConnected = False

    async def SendMessage(self, MessageInstance, PeerInstance):
        """
        Send A Message To A Connected Peer

        Args:
            MessageInstance (Message): Message To Send
            PeerInstance (Peer): Target Peer
        """
        if PeerInstance.Address not in self.ClientSockets:
            await self.ConnectToPeer(PeerInstance)

        Sock = self.ClientSockets.get(PeerInstance.Address)
        if Sock:
            try:
                MessageJson = json.dumps(MessageInstance.ToDict()) + "\n"
                await asyncio.get_event_loop().sock_sendall(Sock, MessageJson.encode())
                MessageInstance.MarkAsDelivered()
                AppLogger.Info(f"Message Sent To {PeerInstance.Name}")
            except Exception as E:
                AppLogger.Error(f"Error Sending Message To {PeerInstance.Address}: {E}")
        else:
            AppLogger.Error(f"No Socket Available For {PeerInstance.Address}")

    async def SendTypingStatus(self, IsTyping, PeerInstance):
        """
        Send Typing Status To A Connected Peer

        Args:
            IsTyping (bool): True For Typing Start, False For Stop
            PeerInstance (Peer): Target Peer
        """
        if PeerInstance.Address not in self.ClientSockets:
            await self.ConnectToPeer(PeerInstance)

        Sock = self.ClientSockets.get(PeerInstance.Address)
        if Sock:
            try:
                TypingType = "typing_start" if IsTyping else "typing_stop"
                TypingMessage = Message(
                    Sender=self.LocalPeer.Name,
                    Receiver=PeerInstance.Name,
                    Content="",
                    Timestamp=datetime.datetime.now().isoformat(),
                    Type=TypingType,
                    IsEncrypted=False
                )
                MessageJson = json.dumps(TypingMessage.ToDict()) + "\n"
                await asyncio.get_event_loop().sock_sendall(Sock, MessageJson.encode())
                AppLogger.Info(f"Typing Status Sent To {PeerInstance.Name}: {TypingType}")
            except Exception as E:
                AppLogger.Error(f"Error Sending Typing Status To {PeerInstance.Address}: {E}")
        else:
            AppLogger.Error(f"No Socket Available For {PeerInstance.Address}")

    async def Shutdown(self):
        """
        Cleanly Shutdown Networking Components: Cancel Accept Loop, Close Server And Client Sockets.
        """
        AppLogger.Info("PeerManager.Shutdown: Initiating Shutdown Of Networking Components")
        # Cancel Accept Task If Running
        try:
            if self.AcceptTask and not self.AcceptTask.done():
                AppLogger.Info("PeerManager.Shutdown: Cancelling Accept Task")
                self.AcceptTask.cancel()
                try:
                    await self.AcceptTask
                except asyncio.CancelledError:
                    AppLogger.Info("PeerManager.Shutdown: Accept Task Cancelled")
        except Exception as E:
            AppLogger.Warning(f"PeerManager.Shutdown: Error Cancelling Accept Task: {E}")

        # Close Server Socket
        try:
            if self.ServerSocket:
                try:
                    self.ServerSocket.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                try:
                    self.ServerSocket.close()
                except Exception:
                    pass
                self.ServerSocket = None
        except Exception as E:
            AppLogger.Warning(f"PeerManager.Shutdown: Error Closing Server Socket: {E}")

        # Close Client Sockets
        try:
            for addr, sock in list(self.ClientSockets.items()):
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                try:
                    sock.close()
                except Exception:
                    pass
            self.ClientSockets.clear()
        except Exception as E:
            AppLogger.Warning(f"PeerManager.Shutdown: Error Closing Client Sockets: {E}")

        AppLogger.Info("PeerManager.Shutdown: Networking Components Shutdown Complete")

    def GetConnectedPeers(self):
        """
        Get List Of Currently Connected Peers

        Returns:
            list: List Of Connected Peer Objects
        """
        return list(self.ConnectedPeers.values())

    def GetDiscoveredPeers(self):
        """
        Get List Of Discovered Peers

        Returns:
            list: List Of Discovered Peer Objects
        """
        return list(self.DiscoveredPeers.values())

    def HandleHandshakeMessage(self, Message, Peer):
        """
        Handle Handshake Messages For 3-Way Protocol

        Args:
            Message: Handshake Message
            Peer: Peer Instance
        """
        try:
            HandshakeData = json.loads(Message.Content)
            MessageType = HandshakeData.get("type")

            if MessageType == "handshake_init":
                # Respond To Handshake Initiation
                PeerKeys = HandshakeData["keys"]
                Response = self.EncryptionManager.RespondHandshake(Peer.Address, PeerKeys)
                ResponseMessage = Message(
                    self.LocalPeer.Name,
                    Peer.Name,
                    json.dumps(Response),
                    datetime.datetime.now().isoformat(),
                    Type="handshake_response"
                )
                asyncio.create_task(self.SendMessage(ResponseMessage, Peer))
                self.ConnectionStatusChanged.emit(f"Handshake: Responding To {Peer.Name}")
                AppLogger.Info(f"Handshake Response Sent To {Peer.Name}")

            elif MessageType == "handshake_response":
                # Confirm Handshake
                PeerKeys = HandshakeData["keys"]
                Confirmation = self.EncryptionManager.ConfirmHandshake(Peer.Address, PeerKeys)
                ConfirmMessage = Message(
                    self.LocalPeer.Name,
                    Peer.Name,
                    json.dumps(Confirmation),
                    datetime.datetime.now().isoformat(),
                    Type="handshake_confirm"
                )
                asyncio.create_task(self.SendMessage(ConfirmMessage, Peer))
                self.ConnectionStatusChanged.emit(f"Handshake: Confirming With {Peer.Name}")
                AppLogger.Info(f"Handshake Confirmation Sent To {Peer.Name}")

            elif MessageType == "handshake_confirm":
                # Finalize Handshake
                ConfirmationSig = HandshakeData["confirmation"]
                if self.EncryptionManager.FinalizeHandshake(Peer.Address, ConfirmationSig):
                    AppLogger.Info(f"Handshake Completed With {Peer.Name}")
                    self.ConnectionStatusChanged.emit(f"Secure Connection Established With {Peer.Name}")
                else:
                    AppLogger.Error(f"Handshake Failed With {Peer.Name}")
                    self.ConnectionStatusChanged.emit(f"Handshake Failed With {Peer.Name}")

        except Exception as E:
            AppLogger.Error(f"Handshake Failed With {Peer.Name}: {E}")
            self.ConnectionStatusChanged.emit(f"Handshake Error: {E}")

    def HandleKeyExchange(self, Message, Peer):
        """
        Handle Legacy Key Exchange Message (For Backward Compatibility)

        Args:
            Message: Key Exchange Message
            Peer: Peer Instance
        """
        # For now, just log that legacy key exchange is not supported
        AppLogger.Warning(f"Received Legacy Key Exchange From {Peer.Name} - Handshake Required")
        self.ConnectionStatusChanged.emit(f"Incompatible Peer: {Peer.Name} (Legacy Protocol)")

    def HandleFileTransfer(self, Message, Peer):
        """
        Handle File Transfer Message

        Args:
            Message: File Transfer Message
            Peer: Peer Instance
        """
        try:
            import os
            SavePath = os.path.join(os.path.expanduser("~"), "Downloads", f"Received_File_{Message.MessageId}")
            self.FileTransfer.ReceiveFile(Message.Content, SavePath, Peer.Address)
            AppLogger.Info(f"File Received From {Peer.Name}")
        except Exception as E:
            AppLogger.Error(f"File Transfer Failed From {Peer.Name}: {E}")