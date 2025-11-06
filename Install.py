#!/usr/bin/env python3
"""
Cross-Platform Installer For QuantumChat
Creates Venv, Installs Dependencies Based On OS, And Launches App
"""

import os
import sys
import subprocess
import platform
import logging

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def RunCommand(Command, Shell=False):
    """
    Run A Shell Command And Log Output
    """
    logger.info(f"Running: {Command}")
    try:
        Result = subprocess.run(Command, shell=Shell, check=True, capture_output=True, text=True)
        logger.info(f"Success: {Result.stdout}")
        return True
    except subprocess.CalledProcessError as E:
        logger.error(f"Failed: {E.stderr}")
        return False

def Main():
    ProjectRoot = os.path.dirname(os.path.abspath(__file__))
    SourceDir = os.path.join(ProjectRoot, 'Source')
    VenvPath = os.path.join(ProjectRoot, '.venv')

    logger.info("Starting Installation")

    # Check Python
    if not RunCommand([sys.executable, '--version']):
        logger.error("Python Not Found")
        sys.exit(1)

    # Create Venv
    if not os.path.exists(VenvPath):
        if not RunCommand([sys.executable, '-m', 'venv', VenvPath]):
            logger.error("Failed To Create Venv")
            sys.exit(1)

    # Activate Venv (For Windows)
    if platform.system() == 'Windows':
        PythonExe = os.path.join(VenvPath, 'Scripts', 'python.exe')
        PipExe = os.path.join(VenvPath, 'Scripts', 'pip.exe')
    else:
        PythonExe = os.path.join(VenvPath, 'bin', 'python')
        PipExe = os.path.join(VenvPath, 'bin', 'pip')

    # Upgrade Pip
    if not RunCommand([PythonExe, '-m', 'pip', 'install', '--upgrade', 'pip']):
        logger.error("Failed To Upgrade Pip")
        sys.exit(1)

    # Install Common Packages
    Packages = ['PyQt6', 'qasync', 'cryptography']

    # Add OS-Specific Bluetooth Package
    if platform.system() == 'Windows':
        Packages.append('bleak')
        logger.info("Installing Bleak For Windows Bluetooth")
    elif platform.system() == 'Linux':
        Packages.append('pybluez')
        logger.info("Installing PyBluez For Linux Bluetooth")
    else:
        logger.info("No Bluetooth Support For This OS, Using TCP Only")

    # Install Packages
    if not RunCommand([PipExe, 'install'] + Packages):
        logger.error("Failed To Install Packages")
        sys.exit(1)

    # Launch App
    logger.info("Launching Application")
    os.chdir(SourceDir)
    if platform.system() == 'Windows':
        subprocess.run([PythonExe, 'Main.py'])
    else:
        subprocess.run([PythonExe, 'Main.py'])

if __name__ == "__main__":
    Main()