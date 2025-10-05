#ifndef PIPI_CONTROL__MECANUM_HARDWARE_INTERFACE_HPP_
#define PIPI_CONTROL__MECANUM_HARDWARE_INTERFACE_HPP_

#include <memory>
#include <string>
#include <vector>

#include "hardware_interface/handle.hpp"
#include "hardware_interface/hardware_info.hpp"
#include "hardware_interface/system_interface.hpp"
#include "hardware_interface/types/hardware_interface_return_values.hpp"
#include "rclcpp/macros.hpp"
#include "rclcpp_lifecycle/node_interfaces/lifecycle_node_interface.hpp"
#include "rclcpp_lifecycle/state.hpp"

// Serial communication
#include <libserial/SerialPort.h>

namespace pipi_control
{

class MecanumHardwareInterface : public hardware_interface::SystemInterface
{
public:
  RCLCPP_SHARED_PTR_DEFINITIONS(MecanumHardwareInterface)

  hardware_interface::CallbackReturn on_init(
    const hardware_interface::HardwareInfo & info) override;

  hardware_interface::CallbackReturn on_configure(
    const rclcpp_lifecycle::State & previous_state) override;

  std::vector<hardware_interface::StateInterface> export_state_interfaces() override;

  std::vector<hardware_interface::CommandInterface> export_command_interfaces() override;

  hardware_interface::CallbackReturn on_activate(
    const rclcpp_lifecycle::State & previous_state) override;

  hardware_interface::CallbackReturn on_deactivate(
    const rclcpp_lifecycle::State & previous_state) override;

  hardware_interface::return_type read(
    const rclcpp::Time & time, const rclcpp::Duration & period) override;

  hardware_interface::return_type write(
    const rclcpp::Time & time, const rclcpp::Duration & period) override;

private:
  // Serial port communication
  std::unique_ptr<LibSerial::SerialPort> serial_port_;
  std::string serial_device_;
  unsigned int baud_rate_;

  // Robot parameters
  double wheel_radius_;          // 轮子半径 (m)
  double wheel_separation_x_;    // lx: 前后轮距的一半 (m)
  double wheel_separation_y_;    // ly: 左右轮距的一半 (m)

  // Joint names
  std::vector<std::string> joint_names_;

  // State interfaces (position, velocity)
  std::vector<double> hw_positions_;
  std::vector<double> hw_velocities_;

  // Command interfaces (velocity commands)
  std::vector<double> hw_commands_;

  // Helper methods
  void calculate_inverse_kinematics(
    double linear_x, double linear_y, double angular_z,
    double &wheel_fl, double &wheel_fr, double &wheel_rl, double &wheel_rr);

  void send_motor_commands(
    double wheel_fl, double wheel_fr, double wheel_rl, double wheel_rr);

  bool open_serial_port();
  void close_serial_port();
};

}  // namespace pipi_control

#endif  // PIPI_CONTROL__MECANUM_HARDWARE_INTERFACE_HPP_
