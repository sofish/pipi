#include "pipi_control/mecanum_hardware_interface.hpp"

#include <chrono>
#include <cmath>
#include <limits>
#include <memory>
#include <vector>

#include "hardware_interface/types/hardware_interface_type_values.hpp"
#include "rclcpp/rclcpp.hpp"

namespace pipi_control
{

hardware_interface::CallbackReturn MecanumHardwareInterface::on_init(
  const hardware_interface::HardwareInfo & info)
{
  if (
    hardware_interface::SystemInterface::on_init(info) !=
    hardware_interface::CallbackReturn::SUCCESS)
  {
    return hardware_interface::CallbackReturn::ERROR;
  }

  // Read parameters from URDF
  serial_device_ = info_.hardware_parameters["serial_port"];
  baud_rate_ = std::stoi(info_.hardware_parameters["baud_rate"]);
  wheel_radius_ = std::stod(info_.hardware_parameters["wheel_radius"]);
  wheel_separation_x_ = std::stod(info_.hardware_parameters["wheel_separation_x"]);
  wheel_separation_y_ = std::stod(info_.hardware_parameters["wheel_separation_y"]);

  RCLCPP_INFO(
    rclcpp::get_logger("MecanumHardwareInterface"),
    "Serial device: %s, Baud rate: %d", serial_device_.c_str(), baud_rate_);
  RCLCPP_INFO(
    rclcpp::get_logger("MecanumHardwareInterface"),
    "Wheel radius: %.3f m, Separation X: %.3f m, Y: %.3f m",
    wheel_radius_, wheel_separation_x_, wheel_separation_y_);

  // Get joint names (should be 4 wheels for mecanum)
  for (const hardware_interface::ComponentInfo & joint : info_.joints)
  {
    joint_names_.push_back(joint.name);
  }

  if (joint_names_.size() != 4)
  {
    RCLCPP_ERROR(
      rclcpp::get_logger("MecanumHardwareInterface"),
      "Expected 4 wheels, got %zu", joint_names_.size());
    return hardware_interface::CallbackReturn::ERROR;
  }

  // Initialize state and command vectors
  hw_positions_.resize(joint_names_.size(), std::numeric_limits<double>::quiet_NaN());
  hw_velocities_.resize(joint_names_.size(), std::numeric_limits<double>::quiet_NaN());
  hw_commands_.resize(joint_names_.size(), std::numeric_limits<double>::quiet_NaN());

  return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::CallbackReturn MecanumHardwareInterface::on_configure(
  const rclcpp_lifecycle::State & /*previous_state*/)
{
  RCLCPP_INFO(rclcpp::get_logger("MecanumHardwareInterface"), "Configuring...");

  // Initialize hardware positions and velocities to zero
  for (size_t i = 0; i < hw_positions_.size(); i++)
  {
    hw_positions_[i] = 0.0;
    hw_velocities_[i] = 0.0;
    hw_commands_[i] = 0.0;
  }

  RCLCPP_INFO(rclcpp::get_logger("MecanumHardwareInterface"), "Successfully configured!");
  return hardware_interface::CallbackReturn::SUCCESS;
}

std::vector<hardware_interface::StateInterface>
MecanumHardwareInterface::export_state_interfaces()
{
  std::vector<hardware_interface::StateInterface> state_interfaces;

  for (size_t i = 0; i < joint_names_.size(); i++)
  {
    state_interfaces.emplace_back(
      hardware_interface::StateInterface(
        joint_names_[i], hardware_interface::HW_IF_POSITION, &hw_positions_[i]));
    state_interfaces.emplace_back(
      hardware_interface::StateInterface(
        joint_names_[i], hardware_interface::HW_IF_VELOCITY, &hw_velocities_[i]));
  }

  return state_interfaces;
}

std::vector<hardware_interface::CommandInterface>
MecanumHardwareInterface::export_command_interfaces()
{
  std::vector<hardware_interface::CommandInterface> command_interfaces;

  for (size_t i = 0; i < joint_names_.size(); i++)
  {
    command_interfaces.emplace_back(
      hardware_interface::CommandInterface(
        joint_names_[i], hardware_interface::HW_IF_VELOCITY, &hw_commands_[i]));
  }

  return command_interfaces;
}

hardware_interface::CallbackReturn MecanumHardwareInterface::on_activate(
  const rclcpp_lifecycle::State & /*previous_state*/)
{
  RCLCPP_INFO(rclcpp::get_logger("MecanumHardwareInterface"), "Activating...");

  // Open serial port
  if (!open_serial_port())
  {
    RCLCPP_ERROR(rclcpp::get_logger("MecanumHardwareInterface"), "Failed to open serial port");
    return hardware_interface::CallbackReturn::ERROR;
  }

  RCLCPP_INFO(rclcpp::get_logger("MecanumHardwareInterface"), "Successfully activated!");
  return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::CallbackReturn MecanumHardwareInterface::on_deactivate(
  const rclcpp_lifecycle::State & /*previous_state*/)
{
  RCLCPP_INFO(rclcpp::get_logger("MecanumHardwareInterface"), "Deactivating...");

  // Stop all motors
  send_motor_commands(0.0, 0.0, 0.0, 0.0);

  // Close serial port
  close_serial_port();

  RCLCPP_INFO(rclcpp::get_logger("MecanumHardwareInterface"), "Successfully deactivated!");
  return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::return_type MecanumHardwareInterface::read(
  const rclcpp::Time & /*time*/, const rclcpp::Duration & /*period*/)
{
  // TODO: Read encoder feedback from control board
  // For now, use commanded velocities as feedback (open-loop)
  for (size_t i = 0; i < hw_velocities_.size(); i++)
  {
    hw_velocities_[i] = hw_commands_[i];
    // Integrate velocity to get position (for odometry)
    hw_positions_[i] += hw_velocities_[i] * 0.02;  // Assuming 50Hz update rate
  }

  return hardware_interface::return_type::OK;
}

hardware_interface::return_type MecanumHardwareInterface::write(
  const rclcpp::Time & /*time*/, const rclcpp::Duration & /*period*/)
{
  // Get wheel velocities from commands (set by mecanum_drive_controller)
  double wheel_fl = hw_commands_[0];  // Front Left
  double wheel_fr = hw_commands_[1];  // Front Right
  double wheel_rl = hw_commands_[2];  // Rear Left
  double wheel_rr = hw_commands_[3];  // Rear Right

  // Send commands to motor controller
  send_motor_commands(wheel_fl, wheel_fr, wheel_rl, wheel_rr);

  return hardware_interface::return_type::OK;
}

void MecanumHardwareInterface::calculate_inverse_kinematics(
  double linear_x, double linear_y, double angular_z,
  double &wheel_fl, double &wheel_fr, double &wheel_rl, double &wheel_rr)
{
  // Mecanum wheel inverse kinematics
  // ω_fl = (1/r)[vx - vy - (lx + ly)ωz]
  // ω_fr = (1/r)[vx + vy + (lx + ly)ωz]
  // ω_rl = (1/r)[vx + vy - (lx + ly)ωz]
  // ω_rr = (1/r)[vx - vy + (lx + ly)ωz]

  double l_sum = wheel_separation_x_ + wheel_separation_y_;

  wheel_fl = (1.0 / wheel_radius_) * (linear_x - linear_y - l_sum * angular_z);
  wheel_fr = (1.0 / wheel_radius_) * (linear_x + linear_y + l_sum * angular_z);
  wheel_rl = (1.0 / wheel_radius_) * (linear_x + linear_y - l_sum * angular_z);
  wheel_rr = (1.0 / wheel_radius_) * (linear_x - linear_y + l_sum * angular_z);
}

void MecanumHardwareInterface::send_motor_commands(
  double wheel_fl, double wheel_fr, double wheel_rl, double wheel_rr)
{
  // TODO: 等待确认控制板协议后实现
  // 这里需要将轮子角速度 (rad/s) 转换为控制板能理解的命令
  //
  // 可能的协议格式：
  // 1. ASCII: "M1:100,M2:-50,M3:80,M4:-30\n"
  // 2. 二进制: [0xFF, motor1_high, motor1_low, motor2_high, motor2_low, ...]
  // 3. JSON: {"motors": [100, -50, 80, -30]}
  //
  // 示例代码（假设使用 ASCII 格式）:
  /*
  if (serial_port_ && serial_port_->IsOpen())
  {
    // 转换为 RPM 或 PWM 值
    int motor1_cmd = static_cast<int>(wheel_fl * conversion_factor);
    int motor2_cmd = static_cast<int>(wheel_fr * conversion_factor);
    int motor3_cmd = static_cast<int>(wheel_rl * conversion_factor);
    int motor4_cmd = static_cast<int>(wheel_rr * conversion_factor);

    // 构建命令字符串
    std::string command = "M1:" + std::to_string(motor1_cmd) +
                          ",M2:" + std::to_string(motor2_cmd) +
                          ",M3:" + std::to_string(motor3_cmd) +
                          ",M4:" + std::to_string(motor4_cmd) + "\n";

    // 发送命令
    serial_port_->Write(command);
  }
  */

  RCLCPP_DEBUG(
    rclcpp::get_logger("MecanumHardwareInterface"),
    "Motor commands - FL: %.2f, FR: %.2f, RL: %.2f, RR: %.2f",
    wheel_fl, wheel_fr, wheel_rl, wheel_rr);
}

bool MecanumHardwareInterface::open_serial_port()
{
  try
  {
    serial_port_ = std::make_unique<LibSerial::SerialPort>(serial_device_);

    serial_port_->SetBaudRate(
      static_cast<LibSerial::BaudRate>(baud_rate_));
    serial_port_->SetCharacterSize(LibSerial::CharacterSize::CHAR_SIZE_8);
    serial_port_->SetFlowControl(LibSerial::FlowControl::FLOW_CONTROL_NONE);
    serial_port_->SetParity(LibSerial::Parity::PARITY_NONE);
    serial_port_->SetStopBits(LibSerial::StopBits::STOP_BITS_1);

    RCLCPP_INFO(
      rclcpp::get_logger("MecanumHardwareInterface"),
      "Serial port %s opened successfully", serial_device_.c_str());

    return true;
  }
  catch (const LibSerial::OpenFailed & e)
  {
    RCLCPP_ERROR(
      rclcpp::get_logger("MecanumHardwareInterface"),
      "Failed to open serial port %s: %s", serial_device_.c_str(), e.what());
    return false;
  }
}

void MecanumHardwareInterface::close_serial_port()
{
  if (serial_port_ && serial_port_->IsOpen())
  {
    serial_port_->Close();
    RCLCPP_INFO(
      rclcpp::get_logger("MecanumHardwareInterface"),
      "Serial port closed");
  }
}

}  // namespace pipi_control

#include "pluginlib/class_list_macros.hpp"
PLUGINLIB_EXPORT_CLASS(
  pipi_control::MecanumHardwareInterface, hardware_interface::SystemInterface)
