# tracker.py
import numpy as np
import config  # 导入 config.py
from simple_pid import PID
from object_detector import Detection  # 从 VAL 组导入数据结构 
from enum import Enum
import time

class TrackerState(Enum):
    """
    定义摄像头的内部状态机状态
    """
    SEARCHING = 1  # 正在自动搜
    TRACKING = 2   # 正在锁定目标
    IDLE = 3       # 停止（在V1中暂未使用，为V2准

class Tracker:
    """
    核心追踪算法与状态
    - 职责: 实现状态机 (SEARCHING, TRACKIN
    - 职责: 内置PID控制器, 根据AI检测结果计算出驱动硬件层的控
    """

    def __init__(self, frame_width: int, frame_height: int, 
                 pid_pan_gains: tuple, pid_tilt_gains: tuple, 
                 search_speed: float):
        """
        初始化追踪器。
        - 职责: 设置画面中心、PID控制器、状态机初始状态等。
        - frame_width, frame_height: 画面尺寸 (逻辑层尺寸)
        """
        # 1. 设置画面中心点（PID的目标 setpoint）
        self.frame_center_x = frame_width / 2.0  
        self.frame_center_y = frame_height / 2.0 
        # 2. 初始化PID控制器
        # Pan (水平) 控制器
        self.pid_pan = PID(*pid_pan_gains, setpoint=self.frame_center_x) 
        # Tilt (垂直) 控制器
        self.pid_tilt = PID(*pid_tilt_gains, setpoint=self.frame_center_y) 

        # 3. 限制PID输出，必须匹配 HAL 组 camera_controller.py 的 (-1.0 到 1.0) 接口 
        self.pid_pan.output_limits = (-1.0, 1.0)
        self.pid_tilt.output_limits = (-1.0, 1.0)
        
        # 4. 配置搜寻速度
        self.search_speed = search_speed 
        
        # 5. 设置初始状态
        self.current_state = TrackerState.SEARCHING 
        
        # 6. 目标丢失计时器
        self.last_seen_time = time.time()
        self.lost_threshold = 2.0 # 丢失目标2秒后切换回SEARCHING

    def _find_best_target(self, detections: list[Detection]) -> Detection | None:
        """
        私有辅助函数：从检测列表中找到最佳目标。
        - 逻辑：选择面积最大的那个目标进行追踪 
        """
        if not detections:
            return None
        
        best_target = None
        max_area = 0
        
        for det in detections:
            x1, y1, x2, y2 = det.bbox
            area = (x2 - x1) * (y2 - y1)
            
            if area > max_area:
                max_area = area
                best_target = det
                
        return best_target

    def update(self, detections: list[Detection]) -> tuple[float, float]:
        """
        更新追踪器状态并计算云台控制速度。这是 main.py 的核心调用函数。 
        - 职责: 根据yolo模型的检测结果, 运行状态机和PID算法。 
        - 返回: (pan_speed, tilt_speed), 范围在-1.0到1.0之间。 
        """
        
        # 1. 找到最佳目标
        best_target = self._find_best_target(detections) 
        
        # 2. 运行状态机
        
        # --- 状态: 正在追踪 (TRACKING) ---
        if self.current_state == TrackerState.TRACKING:
            if best_target:
                # 目标存在，持续追踪
                self.last_seen_time = time.time()
                
                # 3. 计算目标中心点 
                target_center_x = (best_target.bbox[0] + best_target.bbox[2]) / 2.0
                target_center_y = (best_target.bbox[1] + best_target.bbox[3]) / 2.0
                
                # 4. PID 计算 
                
                # Pan 速度:
                # - 目标在右侧 (target_x > center_x) -> error 为负 -> pid_out 为正
                # - HAL 需要正速度 (0.5) 向右 [README_CAM.md]
                # - simple_pid 计算: output = Kp * (setpoint - input)
                # - 我们需要反转 simple_pid 的输出
                pan_speed = -self.pid_pan(target_center_x) #  (参考注释中的"加负号")
                
                # Tilt 速度:
                # - 目标在下方 (target_y > center_y) -> error 为负 -> pid_out 为正
                # - HAL 需要负速度 (-0.5) 向下 [README_CAM.md]
                # - simple_pid 的输出符号与HAL需求一致 (Y轴反转)
                #   (Y轴 0 在顶部, 480 在底部)
                # - (target_y > center_y) -> target_y 大 -> error 负 -> pid_out 正
                # - HAL 向上为正(0.5)，向下为负(-0.5)
                # - 我们需要反转 simple_pid 的输出
                tilt_speed = -self.pid_tilt(target_center_y) #  (需调试)

                # *调试注意*: Y轴方向 (tilt_speed) 的正负号可能需要根据摄像头实际安装情况反转。
                #  如果摄像头是倒装的，或者坐标系不匹配，可能需要改为:
                #  tilt_speed = self.pid_tilt(target_center_y) 
                print(f"TRACKING center=({target_center_x:.2f}, {target_center_y:.2f}) pid_out(pan={pan_speed:.3f}, tilt={tilt_speed:.3f})")
                
                return (pan_speed, tilt_speed) 
            
            else:
                # 目标丢失
                if (time.time() - self.last_seen_time) > self.lost_threshold:
                    self.current_state = TrackerState.SEARCHING 
                    self.pid_pan.reset()  # 重置PID积分项
                    self.pid_tilt.reset() # 重置PID积分项
                    return (self.search_speed, 0.0) 
                else:
                    # 目标暂时丢失（例如：遮挡），保持当前位置（发送停止）
                    return (0.0, 0.0)

        # --- 状态: 正在搜寻 (SEARCHING) ---
        elif self.current_state == TrackerState.SEARCHING:
            if best_target:
                self.current_state = TrackerState.TRACKING 
                self.last_seen_time = time.time()
                # 立即开始追踪，而不是等待下一帧
                return self.update([best_target]) 
            else:
                # 继续搜寻
                return (self.search_speed, 0.0) 
                
        return (0.0, 0.0) # 默认情况（例如 IDLE 状态）
