# WhisperTRT - TensorRT-optimized Whisper for Jetson
# Based on NVIDIA's whisper_trt: https://github.com/NVIDIA-AI-IOT/whisper_trt

FROM dustynv/ros:humble-pytorch-l4t-r36.2.0

# Install dependencies
RUN apt-get update && apt-get install -y \
    python3-pip \
    git \
    cmake \
    build-essential \
    libsndfile1 \
    portaudio19-dev \
    && rm -rf /var/lib/apt/lists/*

# Clone and install whisper_trt
WORKDIR /opt
RUN git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git && \
    cd whisper_trt && \
    pip3 install -r requirements.txt

# Install ROS 2 audio dependencies
RUN apt-get update && apt-get install -y \
    ros-humble-audio-common \
    ros-humble-audio-common-msgs \
    && rm -rf /var/lib/apt/lists/*

# Create ROS 2 workspace for whisper_trt_ros
WORKDIR /workspace
RUN mkdir -p /workspace/src

# Copy ROS 2 wrapper package (will be created separately)
COPY ./whisper_trt_ros /workspace/src/whisper_trt_ros

# Build ROS 2 package
RUN . /opt/ros/humble/setup.sh && \
    cd /workspace && \
    colcon build --symlink-install

# Set up environment
RUN echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc && \
    echo "source /workspace/install/setup.bash" >> ~/.bashrc

WORKDIR /workspace

CMD ["bash"]
