# QuantumChat 🔐

```
  /$$$$$$                                  /$$                                    /$$$$$$  /$$                   /$$    
 /$$__  $$                                | $$                                   /$$__  $$| $$                  | $$    
| $$  \ $$ /$$   /$$  /$$$$$$  /$$$$$$$  /$$$$$$   /$$   /$$ /$$$$$$/$$$$       | $$  \__/| $$$$$$$   /$$$$$$  /$$$$$$  
| $$  | $$| $$  | $$ |____  $$| $$__  $$|_  $$_/  | $$  | $$| $$_  $$_  $$      | $$      | $$__  $$ |____  $$|_  $$_/  
| $$  | $$| $$  | $$  /$$$$$$$| $$  \ $$  | $$    | $$  | $$| $$ \ $$ \ $$      | $$      | $$  \ $$  /$$$$$$$  | $$    
| $$/$$ $$| $$  | $$ /$$__  $$| $$  | $$  | $$ /$$| $$  | $$| $$ | $$ | $$      | $$    $$| $$  | $$ /$$__  $$  | $$ /$$
|  $$$$$$/|  $$$$$$/|  $$$$$$$| $$  | $$  |  $$$$/|  $$$$$$/| $$ | $$ | $$      |  $$$$$$/| $$  | $$|  $$$$$$$  |  $$$$/
 \____ $$$ \______/  \_______/|__/  |__/   \___/   \______/ |__/ |__/ |__/       \______/ |__/  |__/ \_______/   \___/  
      \__/                                                                                                              
```

## Overview 🌟

QuantumChat Is A Secure, Decentralized Messaging Solution That Leverages Advanced Cryptographic Techniques To Ensure End-To-End Encryption Resistant To Quantum Computing Attacks. Built With Python And PyQt6, This Application Provides A Retro-Styled User Interface For Seamless Peer-To-Peer Communication Over Local Networks. 🔒

## Features ✨ 

- **Quantum-Resistant Encryption**: Utilizes Ed25519 And X25519 For Secure Key Exchange And Message Encryption.
- **Peer Discovery**: Automatic Discovery Of Nearby Peers Using UDP Multicast.
- **Cross-Platform Support**: Runs On Windows, Linux, And MacOS With Bluetooth Fallback.
- **Retro UI Theme**: Nostalgic Interface With Custom CSS Styling.
- **File Transfer**: Secure File Sharing Between Peers.
- **Message History**: Persistent Storage Of Chat Messages.
- **Real-Time Notifications**: System Notifications For New Messages.
- **Professional Status Indicators**: Detailed Network And Connection Status.
- **Typing Indicators**: Shows When Peers Are Typing Messages.
- **Message Search**: Real-Time Search And Filtering Of Chat Messages.
- **Emoji Support**: Built-In Emoji Picker For Expressive Communication.

## Architecture 🏗️

### Core Components 🔧

- **⚡ Main.py**: Application Entry Point And Qt Event Loop Management.
- **🖥️ MainWindow.py**: Primary GUI Implementation With Retro Styling.
- **🌐 PeerManager.py**: Handles Peer Discovery, Connection Management, And Message Routing.
- **🔐 EncryptionManager.py**: Manages Cryptographic Operations Including Key Generation And Message Encryption/Decryption.
- **📋 Models/**: Data Structures For Messages And Peers.
- **🛠️ Utils/**: Logging, File Transfer, Notifications, And Message History Utilities.

### Networking 🌍

QuantumChat Uses TCP Sockets For Reliable Cross-Platform Communication, With Optional Bluetooth Support On Compatible Systems. Peer Discovery Is Implemented Using UDP Multicast Broadcasting. 📡

### Security 🛡️

- **🔒 End-To-End Encryption**: All Messages Are Encrypted Using AES-GCM With Ephemeral Keys.
- **🔄 Perfect Forward Secrecy**: Session Keys Are Regenerated For Each Connection.
- **⚛️ Quantum Resistance**: Employs Post-Quantum Cryptographic Primitives.

## Installation 📦

### Prerequisites ✅

- 🐍 Python 3.8 Or Higher
- 📦 pip Package Manager

### Automated Installation ⚡

1. Run The Installer Script:
   ```bash
   python Install.py
   ```

   Or On Windows:
   ```cmd
   Startup.bat
   ```

2. The Script Will:
   - 🏠 Create A Virtual Environment
   - 📥 Install Required Dependencies
   - ⚡ Launch The Application

### Manual Installation 🔧

1. Create A Virtual Environment:
   ```bash
   python -m venv .venv
   ```

2. Activate The Environment:
   - 🪟 Windows: `.venv\Scripts\activate`
   - 🐧 Linux/Mac: `source .venv/bin/activate`

3. Install Dependencies:
   ```bash
   pip install -r Requirements.txt
   ```

4. Run The Application:
   ```bash
   python Source/Main.py
   ```

## Usage 📖

1. ⚡ Launch The Application Using The Startup Script Or Directly.
2. 🖥️ The Main Window Will Appear With Peer Discovery Starting Automatically.
3. 👆 Select A Discovered Peer From The List To Initiate A Chat.
4. ✍️ Type Messages In The Input Field And Press Send.
5. 📎 Use The File Transfer Feature To Share Files Securely.
6. 🔍 Use The Search Bar To Filter Chat Messages.
7. 😊 Click The Emoji Button To Add Emojis To Your Messages.
8. ⌨️ Typing Indicators Will Show When Peers Are Composing Messages.

### Interface Overview 🎛️

- **⬅️ Left Panel**: Peer List, Network Status, And Control Buttons.
- **➡️ Right Panel**: Chat Area With Message History, Search Bar, And Input Field.
- **📈 Status Indicators**: Real-Time Updates On Network State And Connections.

## Configuration ⚙️

Configuration Settings Are Located In `Source/Config.py`:

- 🌐 **Network Settings**: Ports, Timeouts, And Multicast Addresses.
- 🔐 **Security Settings**: Key Sizes And Encryption Algorithms.
- 🎨 **UI Settings**: Window Dimensions And Styling.
- 📝 **Logging Settings**: Log Levels And File Locations.

## Dependencies 📚

- 🖥️ **PyQt6**: GUI Framework
- 🔄 **qasync**: Async Support For Qt
- 🔐 **cryptography**: Cryptographic Operations
- 📱 **bleak**: Bluetooth Low Energy Support (Windows)
- 📞 **pybluez**: Classic Bluetooth Support (Linux)

## Development 🛠️

### Project Structure 📁

```
Bluetooth-P2P-ChatApplication/
├── Install.py                 # Installation Script
├── Requirements.txt           # Python Dependencies
├── Startup.bat               # Windows Startup Script
└── Source/
    ├── Config.py             # Application Configuration
    ├── Main.py               # Application Entry Point
    ├── Encryption/           # Cryptographic Modules
    ├── FrontEnd/             # GUI Components
    ├── Models/               # Data Models
    ├── Networking/           # Network Communication
    └── Utils/                # Utility Functions
```

### Contributing 🤝

1. 🍴 Fork The Repository
2. 🌿 Create A Feature Branch
3. 🔧 Make Your Changes
4. ✅ Test Thoroughly
5. 🔄 Submit A Pull Request

## Security Considerations 🔒

- 📨 Messages Are Encrypted End-To-End Using State-Of-The-Art Cryptography.
- 🚫 No Central Server Stores Messages Or Keys.
- 🏠 Peer Discovery Is Limited To Local Networks.
- 🔄 All Dependencies Are Regularly Updated For Security Patches.

## License 📄

This Project Is Licensed Under The MIT License - See The LICENSE File For Details.

## Support ❓

For Issues And Feature Requests, Please Create An Issue In The Repository.

---

**QuantumChat** 💬🔐 - Secure, Decentralized Communication For The Modern Age. ✨