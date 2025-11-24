# main.py
import cv2
import time
import config  # 导入配置文件 (config.py)

# 导入 HAL, VAL, LCL 模块
from camera_controller import CameraController
from object_detector import ObjectDetector
from tracker import Tracker

# --- LCL 核心配置 ---
# 根据项目文档，程序启动时指定一个追踪目标 
TARGET_OBJECTS = ["person"]  # 可修改为需要追踪的目标列表


def draw_visualizations(frame, detections, tracker_state):
    """
    在帧上绘制检测框和状态信息 (用于调试和演示)
    """
    # 绘制检测框
    for det in detections:
        x1, y1, x2, y2 = det.bbox
        label = det.label
        confidence = det.confidence
        
        # 绘制边界框
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        # 准备文本
        text = f"{label}: {confidence:.2f}"
        
        # 绘制文本
        cv2.putText(frame, text, (x1, y1 - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    # 绘制追踪器状态
    state_text = f"State: {tracker_state.name}"
    cv2.putText(frame, state_text, (10, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    
    # 绘制目标
    target_text = f"Target: {', '.join(TARGET_OBJECTS)}"
    cv2.putText(frame, target_text, (10, 70), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
    # 绘制中心十字线 (用于PID调试)
    center_x = config.FRAME_WIDTH // 2
    center_y = config.FRAME_HEIGHT // 2
    cv2.circle(frame, (center_x, center_y), 5, (0, 0, 255), -1)
    cv2.line(frame, (center_x - 20, center_y), (center_x + 20, center_y), (0, 0, 255), 1)
    cv2.line(frame, (center_x, center_y - 20), (center_x, center_y + 20), (0, 0, 255), 1)
                
    return frame

def run():
    """主运行函数"""
    
    print("系统启动...")
    print(f"追踪目标: {TARGET_OBJECTS}")

    # --- 1. 初始化所有模块 (从 config 读取配置) ---
    
    # 初始化 HAL 
    # 使用 HAL 组的 CameraController
    print("正在初始化 CameraController (HAL)...")
    cam = CameraController(
        rtsp_url=config.get_rtsp_url(),
        visca_ip=config.CAMERA_IP,
        visca_port=config.PTZ_CONTROL_PORT,
        frame_width=config.FRAME_WIDTH,    # 逻辑层尺寸 640
        frame_height=config.FRAME_HEIGHT   # 逻辑层尺寸 480
    )
    
    # 初始化 VAL 
    # 使用 VAL 组的 ObjectDetector
    print("正在初始化 ObjectDetector (VAL)...")
    detector = ObjectDetector(
        model_path=config.AI_MODEL_PATH,
        confidence_threshold=config.AI_CONFIDENCE_THRESHOLD
    )
    
    # 初始化 LCL
    # 使用 LCL 组的 Tracker
    print("正在初始化 Tracker (LCL)...")
    tracker = Tracker(
        frame_width=config.FRAME_WIDTH,
        frame_height=config.FRAME_HEIGHT,
        pid_pan_gains=config.PID_PAN_GAINS,
        pid_tilt_gains=config.PID_TILT_GAINS,
        search_speed=config.SEARCH_PAN_SPEED
    )
    
    print("\n" + "="*50)
    print("系统启动... 按 'q' 退出。")
    print("="*50 + "\n")
    
    last_frame_time = time.time()
    
    try:
        # --- 2. 启动主循环 --- 
        while True:
            # A. HAL: 获取帧
            ret, frame = cam.get_frame()
            
            if not ret:
                print("错误：无法从摄像头获取帧，正在尝试重连...") 
                time.sleep(1.0)
                continue 
            
            # B. VAL: 检测目标 
            # 注意：我们必须传入 VAL 组 detect 接口所需的目标列表
            detections = detector.detect(frame, target_labels=TARGET_OBJECTS)
            
            # C. LCL: 更新追踪器并获取控制指令 
            pan_speed, tilt_speed = tracker.update(detections)
            
            # A. HAL: 执行控制 
            cam.move_pan_tilt(pan_speed, -tilt_speed)
            # --- 4. 可视化 (用于演示和调试) --- 
            
            # 计算FPS
            current_time = time.time()
            fps = 1.0 / (current_time - last_frame_time)
            last_frame_time = current_time
            cv2.putText(frame, f"FPS: {fps:.1f}", (config.FRAME_WIDTH - 150, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # 绘制检测框和状态
            vis_frame = draw_visualizations(frame, detections, tracker.current_state)
            
            # 显示图像
            cv2.imshow("EagleEye Tracker (LCL Main)", vis_frame) 
            
            # 退出按键
            if cv2.waitKey(1) & 0xFF == ord('q'): 
                print("接收到 'q' 键，正在退出...")
                break 
                
    except KeyboardInterrupt:
        print("\n捕获到 KeyboardInterrupt (Ctrl+C)，正在安全退出...")
    
    finally:
        # --- 5. 清理资源 ---
        print("正在停止摄像头并释放资源...")
        if 'cam' in locals():
            
            # 【新增代码：复位云台位置】
            print(">>> 发送云台复位指令...")
            cam.reset_position()

            # 停止云台移动（防止复位指令不含停止功能）
            cam.stop_move()
            
            # 释放视频流和 Socket 资源
            cam.release()
        
        cv2.destroyAllWindows()
        print("系统已安全关闭。") 

if __name__ == "__main__":
    run() 