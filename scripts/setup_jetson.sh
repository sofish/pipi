#!/bin/bash
# ============================================================
# Jetson Orin Nano Super Setup Script
# Prepares the system for pipi robot
# ============================================================

set -e

echo "Setting up Jetson Orin Nano Super for pipi robot..."

# ============================================================
# System Configuration
# ============================================================
echo "Configuring system settings..."

# Enable fan for thermal management
sudo jetson_clocks --fan

# Set performance mode (maxn)
sudo nvpmodel -m 0

# ============================================================
# Docker Configuration
# ============================================================
echo "Configuring Docker..."

# Add user to docker group (if not already)
sudo usermod -aG docker $USER

# Configure Docker daemon for NVIDIA runtime
if [ ! -f /etc/docker/daemon.json ]; then
    sudo tee /etc/docker/daemon.json > /dev/null <<EOF
{
    "runtimes": {
        "nvidia": {
            "path": "nvidia-container-runtime",
            "runtimeArgs": []
        }
    },
    "default-runtime": "nvidia"
}
EOF
    sudo systemctl restart docker
fi

# ============================================================
# Install Dependencies
# ============================================================
echo "Installing system dependencies..."

# Configure Tsinghua mirrors
sudo sed -i 's@//.*archive.ubuntu.com@//mirrors.tuna.tsinghua.edu.cn@g' /etc/apt/sources.list
sudo sed -i 's@//.*security.ubuntu.com@//mirrors.tuna.tsinghua.edu.cn@g' /etc/apt/sources.list

sudo apt-get update && sudo apt-get install -y \
    git \
    wget \
    curl \
    python3-pip \
    jtop

# Configure pip Tsinghua mirror
pip3 config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

# Install Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo "Installing Docker Compose..."
    sudo apt-get install -y docker-compose
fi

# ============================================================
# Device Permissions
# ============================================================
echo "Setting device permissions..."

# Camera permissions
sudo chmod 666 /dev/video*

# Audio permissions
sudo chmod 666 /dev/snd/*

# Create udev rules for persistent permissions
sudo tee /etc/udev/rules.d/99-pipi-devices.rules > /dev/null <<EOF
# Camera devices
SUBSYSTEM=="video4linux", MODE="0666"

# Audio devices
SUBSYSTEM=="sound", MODE="0666"
EOF

sudo udevadm control --reload-rules
sudo udevadm trigger

echo "Jetson setup complete!"
echo "Note: You may need to log out and back in for group changes to take effect."
echo "Run 'jtop' to monitor system resources."
