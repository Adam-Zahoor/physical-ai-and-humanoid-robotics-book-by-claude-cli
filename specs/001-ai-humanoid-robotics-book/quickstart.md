# Quickstart Guide: Physical AI and Humanoid Robotics Book

## Overview

This guide provides a quick introduction to getting started with the Physical AI and Humanoid Robotics book project, including setting up the development environment and running the first examples.

## Prerequisites

### System Requirements
- Ubuntu Linux 22.04 LTS (recommended) or compatible system
- 8GB+ RAM (16GB recommended for simulation)
- 50GB+ free disk space
- Internet connection for package downloads

### Software Dependencies
- Python 3.11
- ROS 2 Humble Hawksbill
- Git
- Docker (optional, for containerized environments)

## Setup Instructions

### 1. Install Ubuntu Linux (if needed)
If not already using Ubuntu 22.04 LTS:
- Download Ubuntu 22.04 LTS from ubuntu.com
- Follow installation instructions for your hardware
- Update system packages: `sudo apt update && sudo apt upgrade`

### 2. Install Python 3.11
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-dev
```

### 3. Install ROS 2 Humble Hawksbill
```bash
# Set locale
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

# Add ROS 2 apt repository
sudo apt update && sudo apt install -y software-properties-common
sudo add-apt-repository universe

# Add the ROS 2 GPG key
sudo apt update && sudo apt install -y curl gnupg lsb-release
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg

# Add the repository to your sources list
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(source /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# Install ROS 2 packages
sudo apt update
sudo apt install ros-humble-desktop
sudo apt install python3-rosdep2
sudo apt install python3-colcon-common-extensions

# Initialize rosdep
sudo rosdep init
rosdep update

# Source ROS 2 environment
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### 4. Install Simulation Platforms
```bash
# Install Gazebo Garden
sudo apt install ros-humble-gazebo-*
sudo apt install gazebo

# For Unity and NVIDIA Isaac, follow specific installation guides
# These are available in the simulation platforms chapter
```

### 5. Clone and Setup the Book Repository
```bash
# Create workspace directory
mkdir -p ~/book_ws/src
cd ~/book_ws

# Clone the repository (replace with actual repository URL)
git clone https://github.com/your-repo/physical-ai-humanoid-robotics-book.git src/

# Install Python dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r src/book/requirements.txt

# Build ROS packages
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```

## Running Your First Example

### 1. Activate the Environment
```bash
cd ~/book_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
source venv/bin/activate
```

### 2. Run a Simple Simulation Example
```bash
# Navigate to examples directory
cd src/book/examples/simulation/

# Run a basic humanoid robot simulation
python3 basic_humanoid_demo.py
```

### 3. Verify Your Setup
The example should:
- Launch a simulation environment
- Display a humanoid robot model
- Show basic movement or interaction
- Output "Setup verified successfully" to the console

## Cloud-Based Alternative Setup

If you don't have access to compatible hardware, you can use cloud-based alternatives:

### Using GitHub Codespaces
1. Open the repository in GitHub Codespaces
2. The development environment will be automatically configured
3. Follow the same examples but note that some graphics-intensive simulations may be limited

### Using AWS/GCP
1. Launch an Ubuntu 22.04 LTS instance with sufficient resources (recommended: 4 vCPUs, 16GB RAM)
2. Follow the local setup instructions above
3. Access via SSH or remote desktop as needed

## Troubleshooting

### Common Issues

**ROS 2 Environment Not Found**
- Ensure you've sourced the ROS 2 setup.bash file
- Check that ROS 2 Humble is properly installed

**Python Package Issues**
- Ensure you're using the correct Python version (3.11)
- Activate the virtual environment before installing packages

**Simulation Performance**
- Ensure adequate system resources are available
- Consider using headless mode for computational tasks

## Next Steps

1. Read Chapter 1: Introduction to Physical AI
2. Complete the exercises in the chapter
3. Explore the simulation examples in `src/book/examples/simulation/`
4. Set up your first hardware experiment (if hardware is available)

## Getting Help

- Check the FAQ in Chapter 2 of the book
- Review the troubleshooting section in the simulation platforms chapter
- Join the community forum (link in the book's resources section)
- Submit issues on the GitHub repository if you encounter bugs