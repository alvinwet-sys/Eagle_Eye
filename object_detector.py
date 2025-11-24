# object_detector.py
import numpy as np
import config
import torch
from ultralytics import YOLO
from dataclasses import dataclass


@dataclass
class Detection:
    """    
    标准化的检测结果数据结构。
    """
    label: str
    confidence: float
    bbox: tuple[int, int, int, int]

class ObjectDetector:
    """
    视觉抽象层
    负责加载模型，并能按需检测指定目标。
    """

    def __init__(self, model_path: str, confidence_threshold: float):
        """
        初始化AI模型。
        - 职责:加载YOLO模型。
        """
        # 设备选择：优先使用 GPU，否则使用 CPU
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        # device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")  # macOS M1/M2 GPU
        # device = "cpu"  # 强制使用 CPU
        
        # 保存设备信息（转换为字符串格式，ultralytics 需要字符串）
        self.device = str(device) if isinstance(device, torch.device) else device
        
        # 加载YOLO模型并移动到指定设备
        self.model = YOLO(model_path)
        self.model.to(self.device)
        self.threshold = confidence_threshold
        # 从 config 加载类名到ID的映射
        self.class_map_name_to_id = config.AI_CLASS_MAP
        self.class_map_id_to_name = {v: k for k, v in config.AI_CLASS_MAP.items()}
        
        # 打印设备信息
        print(f"ObjectDetector 初始化完成，使用设备: {device}")

    def detect(self, frame: np.ndarray, target_labels: list[str]) -> list[Detection]:
        """
        - 职责：检测 target_labels 列表中的所有目标。
        - target_labels: main.py传入,例如["person"] 或 ["bottle", "cup"]
        - 返回: list[Detection]
        """
        # 1. 如果不让找任何东西，就返回空
        if not target_labels:
            return []
        
        # 2. 将传入的 ["person", "bottle"] 转换为 [0, 39]（根据config.AI_CLASS_MAP）
        target_class_ids = [self.class_map_name_to_id[label] for label in target_labels 
                             if label in self.class_map_name_to_id]
        
        # 如果没有有效的类别ID，返回空列表
        if not target_class_ids:
            return []
        
        # 3. 使用YOLO模型进行推理（在指定设备上）
        results = self.model(frame, classes=target_class_ids, conf=self.threshold, 
                            device=self.device, verbose=False)
        
        # 4. 循环 results，将结果 ID 转换回 label 字符串 (用 self.class_map_id_to_name)
        #    并打包成 Detection 对象列表返回。
        detections = []
        if results and len(results) > 0:
            result = results[0]
            boxes = result.boxes
            
            # 获取所有检测框的信息
            if boxes is not None and len(boxes) > 0:
                # 转换为numpy数组
                boxes_xyxy = boxes.xyxy.cpu().numpy()  # 边界框坐标 [x1, y1, x2, y2]
                boxes_conf = boxes.conf.cpu().numpy()  # 置信度
                boxes_cls = boxes.cls.cpu().numpy().astype(int)  # 类别ID
                
                # 遍历每个检测结果
                for i in range(len(boxes)):
                    class_id = int(boxes_cls[i])
                    confidence = float(boxes_conf[i])
                    bbox = boxes_xyxy[i]
                    
                    # 将类别ID转换回label字符串
                    label = self.class_map_id_to_name.get(class_id, f"unknown_{class_id}")
                    
                    # 创建Detection对象，bbox转换为整数元组
                    detection = Detection(
                        label=label,
                        confidence=confidence,
                        bbox=(int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3]))
                    )
                    detections.append(detection)
        
        return detections