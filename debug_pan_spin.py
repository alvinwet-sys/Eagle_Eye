import time
from camera_controller import CameraController
from config import get_rtsp_url, CAMERA_IP, PTZ_CONTROL_PORT, FRAME_WIDTH, FRAME_HEIGHT


def main():
    # 初始化控制器
    controller = CameraController(
        rtsp_url=get_rtsp_url(),
        visca_ip=CAMERA_IP,
        visca_port=PTZ_CONTROL_PORT,
        frame_width=FRAME_WIDTH,
        frame_height=FRAME_HEIGHT,
    )

    try:
        # 以最大速度水平向右转动，俯仰保持 0
        controller.move_pan_tilt(pan_speed=1.0, tilt_speed=0.0)
        # 保持运动一段时间，便于观察
    finally:
        # 停止并释放资源
        controller.stop_move()
        controller.release()


if __name__ == "__main__":
    main()
