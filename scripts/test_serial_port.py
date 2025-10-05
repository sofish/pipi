#!/usr/bin/env python3
"""
串口测试工具 - 用于确认控制板通信协议

使用方法:
    python3 test_serial_port.py /dev/ttyUSB0 115200
"""

import sys
import serial
import time

def test_serial_port(port, baudrate):
    """测试串口通信"""
    print(f"Opening serial port: {port} @ {baudrate} baud")

    try:
        ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=1
        )

        print(f"✓ Serial port opened successfully!")
        print(f"  Port: {ser.port}")
        print(f"  Baudrate: {ser.baudrate}")
        print(f"  Timeout: {ser.timeout}s")
        print()

        # 测试发送命令
        print("Testing communication...")
        print("=" * 60)

        # 示例命令格式（需要根据实际控制板修改）
        test_commands = [
            b"M1:0,M2:0,M3:0,M4:0\n",  # ASCII格式示例：停止所有电机
            b"M1:100,M2:100,M3:100,M4:100\n",  # 所有电机前进
            b"M1:0,M2:0,M3:0,M4:0\n",  # 停止
        ]

        for i, cmd in enumerate(test_commands, 1):
            print(f"Test {i}: Sending command: {cmd}")
            ser.write(cmd)
            time.sleep(0.5)

            # 尝试读取响应
            if ser.in_waiting > 0:
                response = ser.read(ser.in_waiting)
                print(f"  Response: {response}")
            else:
                print(f"  No response")

            time.sleep(1)

        print("=" * 60)
        print()

        # 交互模式
        print("Interactive mode (type 'quit' to exit):")
        print("Enter commands to send (e.g., M1:100,M2:100,M3:100,M4:100)")

        while True:
            cmd_str = input("> ")
            if cmd_str.lower() == 'quit':
                break

            if not cmd_str:
                continue

            # 添加换行符（如果需要）
            if not cmd_str.endswith('\n'):
                cmd_str += '\n'

            ser.write(cmd_str.encode())
            print(f"Sent: {cmd_str.encode()}")

            # 等待响应
            time.sleep(0.1)
            if ser.in_waiting > 0:
                response = ser.read(ser.in_waiting)
                print(f"Response: {response}")

        ser.close()
        print("\n✓ Serial port closed")

    except serial.SerialException as e:
        print(f"✗ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check if device exists: ls -l /dev/ttyUSB*")
        print("2. Check permissions: sudo chmod 666 /dev/ttyUSB0")
        print("3. Try different baud rates: 9600, 57600, 115200")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("✓ Serial port closed")
        sys.exit(0)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 test_serial_port.py <port> [baudrate]")
        print("Example: python3 test_serial_port.py /dev/ttyUSB0 115200")
        sys.exit(1)

    port = sys.argv[1]
    baudrate = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

    test_serial_port(port, baudrate)
