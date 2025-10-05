#!/bin/bash
# ============================================================
# Entrypoint Template for pipi Robot ROS 2 Containers
# Usage: Copy and customize for each service
# ============================================================

set -e

# Source ROS 2 installation
source /opt/ros/${ROS_DISTRO}/setup.bash

# Source workspace (if built)
if [ -f /workspace/install/setup.bash ]; then
    source /workspace/install/setup.bash
fi

# Setup ROS 2 environment
export RMW_IMPLEMENTATION=${RMW_IMPLEMENTATION:-rmw_cyclonedds_cpp}
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-42}

# Optional: Source underlay workspace
# if [ -f /workspace/underlay_ws/install/setup.bash ]; then
#     source /workspace/underlay_ws/install/setup.bash
# fi

# Execute the command passed to docker run
exec "$@"
