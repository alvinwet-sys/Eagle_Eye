# config.py
# ---硬件与驱动配置 --- 
# 摄像头网络配置
CAMERA_IP = "192.168.5.163"    # 摄像头IP地址
USERNAME = "admin"            # 摄像头登录用户名
PASSWORD = "admin"             # 摄像头登录密码
RTSP_PORT = 554               # RTSP端口，通常为554
RTSP_PATH = "live/av0"         # RTSP流路径，常见的有: stream1, main, sub, etc.

def get_rtsp_url():
    """生成RTSP URL"""
    return f"rtsp://{USERNAME}:{PASSWORD}@{CAMERA_IP}:{RTSP_PORT}/{RTSP_PATH}"
    
# 控制指令配置 (5字节)
# 以下为示例指令，请根据摄像头协议文档修改
CONTROL_COMMANDS = {
    "UP": bytes([0x81, 0x01, 0x06, 0x01, 0x01, 0x05, 0x03, 0x01, 0xFF]),      # 向上
    "DOWN": bytes([0x81, 0x01, 0x06, 0x01, 0x01, 0x05, 0x03, 0x02, 0xFF]),    # 向下
    "LEFT": bytes([0x81, 0x01, 0x06, 0x01, 0x05, 0x01, 0x01, 0x03, 0xFF]),    # 向左
    "RIGHT": bytes([0x81, 0x01, 0x06, 0x01, 0x05, 0x01, 0x02, 0x03, 0xFF]),   # 向右
    "STOP": bytes([0x81, 0x01, 0x06, 0x01, 0x01, 0x01, 0x03, 0x03, 0xFF]),    # 停止
    "TEST": bytes([0x81, 0x01, 0x06, 0x05, 0xFF])     # 复位指令
}

# 云台控制配置
PTZ_CONTROL_PORT = 1259       # 云台控制端口
PTZ_PROTOCOL = "UDP"          # 控制协议: UDP 或 TCP

# 视频流配置
VIDEO_RESOLUTION = (1920, 1080)  # 视频分辨率
FPS = 30                         # 帧率
BUFFER_SIZE = 1                  # 缓冲区大小

# --- AI视觉配置 ---
AI_MODEL_PATH: str = "model/yolo11n.pt" # 需要更改为对应路径
AI_CONFIDENCE_THRESHOLD: float = 0.8
# 目标字典，需要确保模型中的ID和这里的名称一致 
# YOLO COCO 数据集 80 个类别完整映射
AI_CLASS_MAP: dict[str, int] = {
    "person": 0,
    "bicycle": 1,
    "car": 2,
    "motorcycle": 3,
    "airplane": 4,
    "bus": 5,
    "train": 6,
    "truck": 7,
    "boat": 8,
    "traffic light": 9,
    "fire hydrant": 10,
    "stop sign": 11,
    "parking meter": 12,
    "bench": 13,
    "bird": 14,
    "cat": 15,
    "dog": 16,
    "horse": 17,
    "sheep": 18,
    "cow": 19,
    "elephant": 20,
    "bear": 21,
    "zebra": 22,
    "giraffe": 23,
    "backpack": 24,
    "umbrella": 25,
    "handbag": 26,
    "tie": 27,
    "suitcase": 28,
    "frisbee": 29,
    "skis": 30,
    "snowboard": 31,
    "sports ball": 32,
    "kite": 33,
    "baseball bat": 34,
    "baseball glove": 35,
    "skateboard": 36,
    "surfboard": 37,
    "tennis racket": 38,
    "bottle": 39,
    "wine glass": 40,
    "cup": 41,
    "fork": 42,
    "knife": 43,
    "spoon": 44,
    "bowl": 45,
    "banana": 46,
    "apple": 47,
    "sandwich": 48,
    "orange": 49,
    "broccoli": 50,
    "carrot": 51,
    "hot dog": 52,
    "pizza": 53,
    "donut": 54,
    "cake": 55,
    "chair": 56,
    "couch": 57,
    "potted plant": 58,
    "bed": 59,
    "dining table": 60,
    "toilet": 61,
    "tv": 62,
    "laptop": 63,
    "mouse": 64,
    "remote": 65,
    "keyboard": 66,
    "cell phone": 67,
    "microwave": 68,
    "oven": 69,
    "toaster": 70,
    "sink": 71,
    "refrigerator": 72,
    "book": 73,
    "clock": 74,
    "vase": 75,
    "scissors": 76,
    "teddy bear": 77,
    "hair drier": 78,
    "toothbrush": 79
}

# --- 逻辑与通信配置 ---
# 逻辑层配置，摄像头拉流resize到这个尺寸
FRAME_WIDTH: int = 640 
FRAME_HEIGHT: int = 480
# MQTT (主控中心通信)
MQTT_BROKER_IP: str = "192.168.1.100" # 主控中心的IP
MQTT_BROKER_PORT: int = 1883
TOPIC_COMMAND_IN: str = "eagleeye/command/in"  # 接收指令的主题
TOPIC_EVENT_OUT: str = "eagleeye/event/out" # 广播“发现”事件的主题

# 追踪算法配置
# PID 控制器参数 (需调试)
PID_PAN_GAINS: tuple[float, float, float] = (0.002, 0.000001, 0.001) # (Kp, Ki, Kd) 
PID_TILT_GAINS: tuple[float, float, float] = (0.002, 0.000001, 0.001) # (Kp, Ki, Kd)
# “自动搜寻”状态下的默认巡航速度
SEARCH_PAN_SPEED: float = 0.4 # -1.0 到 1.0 之间