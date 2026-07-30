import os
import time
import numpy as np
import torch
import cv2
from typing import Dict, List, Any, Union
from pathlib import Path
from ultralytics import YOLO
from backend.utils.logger import setup_logger

logger = setup_logger("detector")

class YOLOv11Detector:
    def __init__(self, model_path: str = None, conf_threshold: float = 0.25, iou_threshold: float = 0.45, imgsz: int = 640):
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.imgsz = imgsz
        self.model = None
        self.loaded = False
        self.last_results = None
        
        # Determine fallback device
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"YOLOv11 Detector initialized. Target device: {self.device}")
        
        # Resolve default model path if not specified
        if model_path is None:
            base_dir = Path(__file__).resolve().parent.parent
            model_path = str(base_dir / "models" / "best.pt")
            
        self.model_path = model_path
        
        # Proactively load weights if model file exists
        if os.path.exists(self.model_path):
            self.load_weights(self.model_path)
        else:
            logger.warning(f"Model weights file not found at {self.model_path}. Awaiting model load.")

    def load_weights(self, path: str):
        logger.info(f"Loading YOLO weights from {path} on device {self.device}...")
        try:
            self.model_path = path
            # Load Ultralytics YOLO model
            self.model = YOLO(path)
            self.model.to(self.device)
            self.loaded = True
            logger.info(f"YOLO weights successfully loaded from {path}.")
            
            # Model warm-up
            logger.info("Starting model warm-up...")
            warmup_img = np.zeros((self.imgsz, self.imgsz, 3), dtype=np.uint8)
            _ = self.model.predict(warmup_img, imgsz=self.imgsz, verbose=False)
            logger.info("Model warm-up completed successfully.")
        except Exception as e:
            self.loaded = False
            self.model = None
            logger.error(f"Failed to load YOLO model weights from {path}: {str(e)}")
            raise e

    def detect(self, image_data: Union[np.ndarray, str, Path], 
               conf_threshold: float = None, 
               iou_threshold: float = None, 
               imgsz: int = None) -> List[Dict[str, Any]]:
        """
        Execute object detection for solar panel anomalies using the loaded YOLO model.
        Accepts numpy.ndarray or image filepath.
        Returns bounding boxes, class names, confidence and class IDs.
        """
        logger.info("Running YOLO object detection inference...")
        if not self.loaded or self.model is None:
            # Attempt to reload from default path
            if os.path.exists(self.model_path):
                self.load_weights(self.model_path)
            else:
                logger.error("Inference aborted. No model weights loaded.")
                raise RuntimeError("No model weights loaded. Please load weights first.")

        # Determine parameters
        conf = conf_threshold if conf_threshold is not None else self.conf_threshold
        iou = iou_threshold if iou_threshold is not None else self.iou_threshold
        sz = imgsz if imgsz is not None else self.imgsz

        # If string/path, load image via OpenCV
        if isinstance(image_data, (str, Path)):
            image_path = str(image_data)
            logger.info(f"Loading image from filepath: {image_path}")
            img = cv2.imread(image_path)
            if img is None:
                raise ValueError(f"Failed to read image at path: {image_path}")
        else:
            img = image_data

        start_time = time.time()
        # Perform prediction
        results = self.model.predict(
            img, 
            conf=conf, 
            iou=iou, 
            imgsz=sz, 
            device=self.device, 
            verbose=False
        )
        # Store prediction object internally
        self.last_results = results
        
        inference_time = (time.time() - start_time) * 1000
        logger.info(f"YOLO inference completed in {inference_time:.2f} ms.")

        detections = []
        if len(results) > 0:
            result = results[0]
            boxes = result.boxes
            for box in boxes:
                # Get xyxy coordinates
                xyxy = box.xyxy[0].tolist()  # [x1, y1, x2, y2]
                confidence = float(box.conf[0])
                class_id = int(box.cls[0])
                class_name = self.model.names[class_id]
                
                detections.append({
                    "class_id": class_id,
                    "class_name": class_name,
                    "confidence": round(confidence, 4),
                    "bbox": [round(coord, 2) for coord in xyxy]
                })

        logger.info(f"Detected {len(detections)} anomalies.")
        return detections

