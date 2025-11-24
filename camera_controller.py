# camera_controller.py
import cv2
import socket
import numpy as np
from config import *

class CameraController:
    """
    硬件抽象层 (HAL)。
    负责所有与海康摄像头底层的通信。
    """

    def __init__(self, rtsp_url: str, visca_ip: str, visca_port: int, frame_width: int, frame_height: int):
        """
        初始化摄像头连接。
        - 职责：创建 socket 和 VideoCapture 对象。
        """
        self.rtsp_url = rtsp_url
        self.cap = cv2.VideoCapture(rtsp_url)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 减少延迟
        
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # VISCA 常用 UDP
        self.sock.settimeout(2.0)
        self.visca_addr = (visca_ip, visca_port)
        
        self.target_width = frame_width
        self.target_height = frame_height
        
        print(f"摄像头控制器初始化完成")
        print(f"RTSP URL: {rtsp_url}")
        print(f"云台控制地址: {visca_ip}:{visca_port}")
        print(f"目标分辨率: {frame_width}x{frame_height}")

    def get_frame(self) -> tuple[bool, np.ndarray | None]:
        """
        从摄像头获取一帧标准化的图像。
        - 职责：处理RTSP拉流、断线重连（可选）、解码，并 **必须** resize 到 config 中的标准尺寸。
        - 返回:
        -   (True, frame): 成功获取帧，frame 是 (FRAME_HEIGHT, FRAME_WIDTH, 3) 的 numpy 数组。
        -   (False, None): 获取帧失败（如摄像头断开）。
        """
        if not self.cap.isOpened():
            print("摄像头未连接，尝试重新连接...")
            self.cap = cv2.VideoCapture(self.rtsp_url)
            if not self.cap.isOpened():
                return (False, None)
        
        ret, frame = self.cap.read()
        if not ret:
            return (False, None)
        
        # 调整到目标尺寸
        frame_resized = cv2.resize(frame, (self.target_width, self.target_height))
        return (True, frame_resized)

    def move_pan_tilt(self, pan_speed: float, tilt_speed: float):
        """
        以指定速度控制云台。
        - 职责：将 -1.0 到 1.0 的"逻辑速度"转换为摄像机能懂的VISCA十六进制字节命令。
        - pan_speed: -1.0 (最快向左) 到 1.0 (最快向右), 0.0 (停止)。
        - tilt_speed: -1.0 (最快向下) 到 1.0 (最快向上), 0.0 (停止)。
        """
        # 将 -1.0 到 1.0 的速度映射到 0x01 到 0x18 (1-24)
        def map_speed(speed: float) -> int:
            abs_speed = abs(speed)
            return max(1, min(24, int(abs_speed * 24)))
        
        pan_speed_byte = map_speed(pan_speed) if abs(pan_speed) > 0.01 else 1
        tilt_speed_byte = map_speed(tilt_speed) if abs(tilt_speed) > 0.01 else 1
        # 分别确定 pan/tilt 方向，允许同时运动
        if pan_speed > 0.01:
            pan_dir = 0x02  # 右
        elif pan_speed < -0.01:
            pan_dir = 0x01  # 左
        else:
            pan_dir = 0x03  # 停

        if tilt_speed > 0.01:
            tilt_dir = 0x01  # 上
        elif tilt_speed < -0.01:
            tilt_dir = 0x02  # 下
        else:
            tilt_dir = 0x03  # 停

        # 根据 VISCA 协议构建命令
        # 格式: 81 01 06 01 VV WW 0P 0T FF
        # VV = pan速度, WW = tilt速度, 0P = pan方向, 0T = tilt方向
        command = bytes([
            0x81, 0x01, 0x06, 0x01,
            pan_speed_byte,
            tilt_speed_byte,
            pan_dir,
            tilt_dir,
            0xFF
        ])
        
        try:
            self.sock.sendto(command, self.visca_addr)
            print(f"发送云台控制命令: {command.hex()}")
        except Exception as e:
            print(f"发送命令失败: {e}")

    def stop_move(self):
        """
        立即停止所有云台运动。
        - 职责：发送VISCA的"停止"命令。
        """
        # VISCA 停止命令: 81 01 06 01 01 01 03 03 FF
        command = bytes([0x81, 0x01, 0x06, 0x01, 0x01, 0x01, 0x03, 0x03, 0xFF])
        try:
            self.sock.sendto(command, self.visca_addr)
            print(f"发送停止命令: {command.hex()}")
        except Exception as e:
            print(f"发送停止命令失败: {e}")
    def reset_position(self):
        """
        发送云台复位指令（使用 config.py 中定义的 "TEST" 指令）。
        - 职责：获取指令并发送给云台。
        """
        try:
        # 从 config 中获取 "TEST" 指令 (0x81, 0x01, 0x06, 0x05, 0xFF)
            command = CONTROL_COMMANDS["TEST"] 
        
            print(f"发送云台复位命令: {command.hex()}")
            self.sock.sendto(command, self.visca_addr)
        except Exception as e:
            print(f"发送复位命令失败: {e}")
    def release(self):
        """
        释放所有硬件资源。
        - 职责：在程序退出时调用，关闭 socket 和 VideoCapture。
        """
        if hasattr(self, 'cap') and self.cap is not None:
            self.cap.release()
            print("VideoCapture 已释放")
        
        if hasattr(self, 'sock') and self.sock is not None:
            self.sock.close()
            print("Socket 已关闭")
        
        cv2.destroyAllWindows()
        print("所有资源已释放")
