import time
import numpy as np
from typing import Dict, Any, List
from backend.inference.detector import YOLOv11Detector
from backend.inference.segmenter import SAM2Segmenter
from backend.inference.classifier import EfficientNetClassifier
from backend.inference.severity import SeverityAnalyzer
from backend.preprocessing.clahe import CLAHEPreprocessor
from backend.preprocessing.normalize import Normalizer
from backend.preprocessing.resize import Resizer
from backend.utils.logger import setup_logger

logger = setup_logger("pipeline")

class InspectionPipeline:
    def __init__(self):
        self.detector = YOLOv11Detector()
        self.segmenter = SAM2Segmenter()
        self.classifier = EfficientNetClassifier()
        self.severity_analyzer = SeverityAnalyzer()
        logger.info("Complete Inspection Pipeline initialized successfully.")

    def run(self, image: np.ndarray, image_id: str = "img-default", preprocessing_config: Dict[str, Any] = None) -> Dict[str, Any]:
        start_time = time.time()
        
        if preprocessing_config is None:
            preprocessing_config = {}
            
        logger.info(f"Starting end-to-end inference pipeline for image_id: {image_id}")
        logger.info(f"Preprocessing config: {preprocessing_config}")

        processed_image = image.copy()

        # 1. Resize (always enabled)
        # Default to 640 to match standard YOLO input resolution
        resize_width = preprocessing_config.get("resizeWidth", 640)
        resize_height = preprocessing_config.get("resizeHeight", 640)
        resizer = Resizer(target_width=resize_width, target_height=resize_height)
        processed_image = resizer.apply(processed_image)

        # 2. CLAHE (configurable)
        if preprocessing_config.get("clahe", False):
            # If contrastEnhancement value is provided (e.g. 15), map it to clip_limit
            clip_limit = preprocessing_config.get("contrastEnhancement", 20) / 10.0
            if clip_limit <= 0:
                clip_limit = 2.0
            clahe_preprocessor = CLAHEPreprocessor(clip_limit=clip_limit)
            processed_image = clahe_preprocessor.apply(processed_image)

        # 3. Normalization (enabled by default, runs unless explicitly disabled)
        if preprocessing_config.get("colorNormalization", True):
            normalizer = Normalizer()
            # Normalization outputs a float32 array, which YOLO handles natively.
            processed_image = normalizer.apply(processed_image)

        # Execute detection stage
        conf_threshold = preprocessing_config.get("confidenceThreshold", None)
        detections = self.detector.detect(processed_image, conf_threshold=conf_threshold)

        # Execute SAM2 Segmentation (optional stubs)
        masks = []
        if self.segmenter.loaded:
            try:
                masks = self.segmenter.segment(processed_image, detections)
            except Exception as e:
                logger.error(f"SAM2 Segmentation failed: {str(e)}")
        else:
            logger.info("SAM 2 Segmenter is bypassed (model not loaded).")

        # Execute EfficientNet Classification (optional stubs)
        classifications = {}
        if self.classifier.loaded:
            try:
                classifications = self.classifier.classify(processed_image)
            except Exception as e:
                logger.error(f"Classifier failed: {str(e)}")
        else:
            logger.info("Classifier is bypassed (model not loaded).")

        # Execute Severity Analysis (optional stubs)
        severity = {}
        if self.segmenter.loaded and self.classifier.loaded:
            try:
                severity = self.severity_analyzer.analyze(classifications, masks)
            except Exception as e:
                logger.error(f"Severity analysis failed: {str(e)}")
        else:
            logger.info("Severity Analyzer is bypassed (segmenter/classifier not active).")

        processing_time = round((time.time() - start_time) * 1000, 2)
        logger.info(f"Pipeline executed successfully in {processing_time} ms.")

        return {
            "image_id": image_id,
            "detections": detections,
            "masks": masks,
            "classifications": classifications,
            "severity_scores": severity,
            "processing_time_ms": processing_time,
            "status": "success"
        }
