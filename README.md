# EagleEye自动追踪摄像头系统

## 项目简介

EagleEye是一个基于海康威视（Hikvision）PTZ摄像头的智能自动追踪系统，采用模块化分层架构设计。采用YOLOv11目标检测算法，系统能够实时检测指定目标（如行人、车辆等等COCO数据集中80类常见物品）并自动控制云台进行平滑追踪。

### 总体流程图

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   硬件抽象层     │    │   视觉抽象层      │    │   逻辑控制层     │
│   (HAL)         │    │   (VAL)          │    │   (LCL)         │
│                 │    │                  │    │                 │
│  CameraController│───▶│ ObjectDetector   │───▶│ Tracker         │
│  - 视频流获取    │    │  - YOLO目标检测  │    │  - 状态机       │
│  - 云台控制      │    │  - 结果标准化    │    │  - PID控制      │
│  - VISCA协议     │    │                  │    │  - 决策逻辑     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                        │                        │
         │                        │                        │
         ▼                        ▼                        ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   海康摄像头      │    │   AI推理引擎      │    │   控制指令       │
│   - RTSP流      │    │   - YOLOv11      │    │   - 云台速度     │
│   - VISCA控制    │    │   - COCO数据集   │    │   - 状态切换     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## 目前能实现的功能

### 核心功能
1. **实时视频流处理** - 通过RTSP协议获取摄像头视频流
2. **多目标检测** - 基于YOLOv11模型的80类COCO目标检测
3. **智能追踪** - 自动选择最佳目标并进行平滑追踪
4. **状态管理** - SEARCHING（搜索）和TRACKING（追踪）双状态机
5. **云台控制** - 通过VISCA协议精确控制PTZ云台运动

### 操作模式
- **自动追踪模式**：自动检测并追踪指定目标类别
- **手动调试模式**：通过调试脚本测试云台运动功能
- **安全复位**：程序退出时自动复位云台位置

## 文件夹架构

```
eagleeye-system/
├── __pycache__               # pyc文件夹
├── camera_controller.py      # HAL层 - 摄像头硬件控制
├── object_detector.py        # VAL层 - 视觉检测处理  
├── tracker.py                # LCL层 - 追踪逻辑算法
├── LCL_main.py               # 主程序入口
├── config.py                 # 统一配置文件
├── debug_pan_spin.py         # 云台调试脚本
├── model/
    └── yolo11n.pt 
    └── yolo11n.onnx
    └── yolo11n_opset21.onnx  # YOLO模型文件（需自行下载,注意根据实际情况调整代码中的模型绝对路径）
└── README.md                 # 项目说明文档
```

### 模块职责说明

- **HAL (Hardware Abstraction Layer)**
  - `CameraController`: 负责所有硬件通信，包括视频流获取和云台控制
  - VISCA协议封装，速度映射，断线重连处理

- **VAL (Vision Abstraction Layer)**  
  - `ObjectDetector`: AI模型加载和推理，检测结果标准化
  - 支持GPU加速，多目标类别过滤

- **LCL (Logic Control Layer)**
  - `Tracker`: 核心追踪算法，状态机管理，PID控制器
  - 目标选择策略，平滑运动控制

## 快速开始

### 1. 配置摄像头参数
编辑 `config.py` 文件：
```python
CAMERA_IP = "192.168.5.163"    # 修改为你的摄像头IP
USERNAME = "admin"             # 摄像头用户名
PASSWORD = "admin"             # 摄像头密码
```
使用网线将摄像头与计算机连接，注意需要将本地连接的以太网口IP与你的摄像头IP设置在同一号段

### 2. 设置追踪目标
在 `LCL_main.py` 中修改：
```python
TARGET_OBJECTS = ["person"]  # 可改为 ["car", "person"] 等多目标
```

### 3. 运行系统
```bash
python LCL_main.py
```

### 4. 调试云台
```bash
python debug_pan_spin.py
```

## PID参数调试说明

### 当前默认参数
```python
# config.py 中的默认PID参数
PID_PAN_GAINS = (0.002, 0.000001, 0.001)   # (Kp, Ki, Kd) - 水平方向
PID_TILT_GAINS = (0.002, 0.000001, 0.001)  # (Kp, Ki, Kd) - 垂直方向
```

### 调试步骤

1. **初步调试Kp（比例项）**
   ```python
   # 增大Kp使响应更快，减小Kp减少振荡
   PID_PAN_GAINS = (0.005, 0.0, 0.0)  # 先调P，I和D设为0
   ```

2. **添加Kd（微分项）抑制振荡**
   ```python
   # 当出现振荡时增加Kd
   PID_PAN_GAINS = (0.005, 0.0, 0.002)
   ```

3. **微调Ki（积分项）消除稳态误差**
   ```python
   # 如果存在固定偏差，添加小的Ki值
   PID_PAN_GAINS = (0.005, 0.000001, 0.002)
   ```

4. **垂直方向单独调试**
   ```python
   # 垂直方向通常需要不同的参数
   PID_TILT_GAINS = (0.003, 0.000001, 0.0015)
   ```

### 调试技巧
- 使用`debug_pan_spin.py`测试云台基础运动
- 观察主程序界面中的中心十字线和目标框
- 目标在画面中心时应输出接近0的速度值
- 调整参数直到追踪平滑且无显著超调

## 安装的依赖

### 基础依赖
```bash
pip install opencv-python
pip install numpy
pip install torch torchvision
pip install ultralytics  # YOLOv11
pip install simple-pid
```

### 可选依赖（GPU加速）
```bash
# CUDA版本 (NVIDIA GPU)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# macOS (Apple Silicon)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

### 系统要求
- Python 3.8+
- 支持VISCA协议的PTZ摄像头
- 网络连接（RTSP流和云台控制）
- 推荐使用GPU进行AI推理加速

### 模型文件
需要下载YOLOv11模型文件：
```bash
# 从Ultralytics下载预训练模型
wget https://github.com/ultralytics/assets/releases/download/v8.2.0/yolo11n.pt -O model/yolo11n.pt
```

或使用程序自动下载（首次运行时会自动下载）。

## 故障排除

### 常见问题

1. **摄像头连接失败**
   - 检查IP地址和网络连接
   - 验证用户名和密码
   - 确认RTSP端口和路径

2. **云台控制无响应**
   - 确认VISCA协议支持
   - 检查控制端口(默认1259)
   - 验证网络防火墙设置

3. **AI检测速度慢**
   - 切换到GPU模式
   - 降低检测分辨率
   - 调整置信度阈值

4. **追踪抖动或振荡**
   - 重新调试PID参数
   - 降低PID增益值
   - 增加微分项D

## 配置文件说明

主要配置参数在 `config.py` 中：

```python
# 网络配置
CAMERA_IP = "192.168.5.163"
USERNAME = "admin"
PASSWORD = "admin"

# AI配置
AI_MODEL_PATH = "model/yolo11n.pt"
AI_CONFIDENCE_THRESHOLD = 0.8

# 追踪配置
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
SEARCH_PAN_SPEED = 0.4
```
---

*注意：使用前请根据实际摄像头配置修改`config.py`中的网络参数和RTSP路径。*