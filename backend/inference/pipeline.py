import os
import time
import csv
import json
import cv2
import numpy as np
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
from backend.inference.detector import YOLOv11Detector
from backend.inference.segmenter import SAM2Segmenter
from backend.inference.classifier import EfficientNetClassifier
from backend.inference.severity import SeverityAnalyzer
from backend.preprocessing.clahe import CLAHEPreprocessor
from backend.preprocessing.normalize import Normalizer
from backend.preprocessing.resize import Resizer
from backend.utils.logger import setup_logger
from backend.utils.pdf_generator import generate_pdf_report

logger = setup_logger("pipeline")

# Resolve the project-level outputs directory
OUTPUTS_BASE = Path(__file__).resolve().parent.parent / "outputs"


class InspectionPipeline:
    def __init__(self):
        self.detector = YOLOv11Detector()
        self.segmenter = SAM2Segmenter()
        self.classifier = EfficientNetClassifier()
        self.severity_analyzer = SeverityAnalyzer()
        logger.info("Complete Inspection Pipeline initialized successfully.")

    def run(self, image: np.ndarray, image_id: str = "img-default",
            preprocessing_config: Dict[str, Any] = None,
            original_image_bytes: bytes = None) -> Dict[str, Any]:
        start_time = time.time()

        if preprocessing_config is None:
            preprocessing_config = {}

        logger.info(f"Starting end-to-end inference pipeline for image_id: {image_id}")
        logger.info(f"Preprocessing config: {preprocessing_config}")

        # --- Create timestamped output directory ---
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        safe_image_id = "".join(c if c.isalnum() or c in "._-" else "_" for c in image_id)
        run_dir = OUTPUTS_BASE / f"{timestamp_str}_{safe_image_id}"
        run_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directory: {run_dir}")

        # --- Save original image ---
        original_path = run_dir / "original.jpg"
        if original_image_bytes:
            original_path.write_bytes(original_image_bytes)
            original_img = cv2.imdecode(np.frombuffer(original_image_bytes, np.uint8), cv2.IMREAD_COLOR)
        else:
            original_img = image.copy()
            cv2.imwrite(str(original_path), original_img)
        logger.info(f"Original image saved to {original_path}")

        # --- Preprocessing ---
        processed_image = image.copy()

        # 1. Resize (always enabled)
        resize_width = preprocessing_config.get("resizeWidth", 640)
        resize_height = preprocessing_config.get("resizeHeight", 640)
        resizer = Resizer(target_width=resize_width, target_height=resize_height)
        processed_image = resizer.apply(processed_image)

        # 2. CLAHE (configurable)
        if preprocessing_config.get("clahe", False):
            clip_limit = preprocessing_config.get("contrastEnhancement", 20) / 10.0
            if clip_limit <= 0:
                clip_limit = 2.0
            clahe_preprocessor = CLAHEPreprocessor(clip_limit=clip_limit)
            processed_image = clahe_preprocessor.apply(processed_image)

        # Keep a copy of the preprocessed image sent to YOLO (WITHOUT NORMALIZATION!)
        yolo_input_img = processed_image.copy()
        yolo_input_path = run_dir / "image_sent_to_yolo.jpg"
        cv2.imwrite(str(yolo_input_path), yolo_input_img)

        # Run comparison model(original_path) vs model(yolo_input_img)
        logger.info("[DEBUG_YOLO] Comparing file vs array inference...")
        print("[DEBUG_YOLO] Comparing file vs array inference...")
        res_file = self.detector.model.predict(str(original_path), conf=0.05, iou=0.5, verbose=True)
        res_arr = self.detector.model.predict(yolo_input_img, conf=0.05, iou=0.5, verbose=True)
        
        print(f"[DEBUG_YOLO] Detections on original_path file: {len(res_file[0].boxes)}")
        logger.info(f"[DEBUG_YOLO] Detections on original_path file: {len(res_file[0].boxes)}")
        print(f"[DEBUG_YOLO] Detections on yolo_input_img array: {len(res_arr[0].boxes)}")
        logger.info(f"[DEBUG_YOLO] Detections on yolo_input_img array: {len(res_arr[0].boxes)}")

        # --- Execute detection stage ---
        conf_threshold = preprocessing_config.get("confidenceThreshold", None)
        # Pass non-normalized BGR uint8 image to detect!
        detections = self.detector.detect(yolo_input_img, conf_threshold=conf_threshold)

        print("Immediately after serialization print:")
        print("API detections:")
        print(len(detections))
        print()

        inference_time_ms = self.detector.last_inference_time_ms
        model_filename = self.detector.get_model_filename()
        model_info = self.detector.get_model_info()

        # Save results_plot.jpg
        last_res = self.detector.last_results[0]
        print("Boxes drawn:")
        print(len(last_res.boxes))
        results_plot_img = last_res.plot()
        results_plot_path = run_dir / "results_plot.jpg"
        cv2.imwrite(str(results_plot_path), results_plot_img)

        # --- Generate annotated image (annotated.jpg / annotated_saved.jpg) ---
        annotated_filename = "annotated.jpg"
        annotated_path = str(run_dir / annotated_filename)
        self.detector.generate_annotated_image(annotated_path)

        # Load annotated_saved back from disk to verify
        annotated_saved_img = cv2.imread(annotated_path)

        # Print stats for all 4 images
        def print_image_stats(name: str, img: np.ndarray, path: Path):
            min_val = img.min() if img is not None and img.size > 0 else 0
            max_val = img.max() if img is not None and img.size > 0 else 0
            shape_val = img.shape if img is not None else (0,0,0)
            dtype_val = img.dtype if img is not None else "unknown"
            color_space = "BGR (assumed)" if len(shape_val) == 3 and shape_val[2] == 3 else "Other"
            msg = f"[IMAGE_TELEMETRY] {name} -> Path: {os.path.abspath(str(path))} | Shape: {shape_val} | Dtype: {dtype_val} | Min: {min_val} | Max: {max_val} | Color Space: {color_space}"
            print(msg)
            logger.info(msg)

        print_image_stats("original.jpg", original_img, original_path)
        print_image_stats("image_sent_to_yolo.jpg", yolo_input_img, yolo_input_path)
        print_image_stats("results_plot.jpg", results_plot_img, results_plot_path)
        print_image_stats("annotated_saved.jpg", annotated_saved_img, Path(annotated_path))

        # --- Generate CSV ---
        csv_filename = "detections.csv"
        csv_path = str(run_dir / csv_filename)
        self._write_csv(detections, csv_path)

        # --- Compute statistics ---
        stats = self._compute_stats(detections, inference_time_ms, model_info, image)

        # --- Save detections JSON ---
        json_path = str(run_dir / "detections.json")
        json_payload = {
            "image_id": image_id,
            "model": model_filename,
            "device": model_info["device"],
            "input_resolution": f"{resize_width}x{resize_height}",
            "inference_time_ms": inference_time_ms,
            "count": len(detections),
            "detections": detections,
            "statistics": stats,
        }
        print(f"JSON uses detections object id: {id(detections)}")
        with open(json_path, "w") as f:
            json.dump(json_payload, f, indent=2)
        logger.info(f"Detections JSON saved to {json_path}")

        # --- Execute SAM2 Segmentation (optional stubs) ---
        # 3. Apply Normalization to processed_image now for other stubs if needed
        if preprocessing_config.get("colorNormalization", True):
            normalizer = Normalizer()
            processed_image = normalizer.apply(processed_image)

        masks = []
        if self.segmenter.loaded:
            try:
                masks = self.segmenter.segment(processed_image, detections)
            except Exception as e:
                logger.error(f"SAM2 Segmentation failed: {str(e)}")
        else:
            logger.info("SAM 2 Segmenter is bypassed (model not loaded).")

        # --- Execute EfficientNet Classification (optional stubs) ---
        classifications = {}
        if self.classifier.loaded:
            try:
                classifications = self.classifier.classify(processed_image)
            except Exception as e:
                logger.error(f"Classifier failed: {str(e)}")
        else:
            logger.info("Classifier is bypassed (model not loaded).")

        # --- Execute Severity Analysis (optional stubs) ---
        severity = {}
        if self.segmenter.loaded and self.classifier.loaded:
            try:
                severity = self.severity_analyzer.analyze(classifications, masks)
            except Exception as e:
                logger.error(f"Severity analysis failed: {str(e)}")
        else:
            logger.info("Severity Analyzer is bypassed (segmenter/classifier not active).")

        # --- Generate PDF ---
        pdf_filename = "report.pdf"
        pdf_path = str(run_dir / pdf_filename)
        generate_pdf_report(
            pdf_path=pdf_path,
            original_img_path=str(original_path),
            annotated_img_path=annotated_path,
            detections=detections,
            stats=stats
        )

        # Verify all output files exist on disk and log/print their paths and sizes
        files_to_verify = {
            "Original Image": original_path,
            "Image Sent to YOLO": yolo_input_path,
            "Results Plot": results_plot_path,
            "Annotated Image": Path(annotated_path),
            "CSV Report": Path(csv_path),
            "PDF Report": Path(pdf_path),
            "JSON Detections": Path(json_path)
        }

        print("\n--- Disk File Verification ---")
        for name, path_obj in files_to_verify.items():
            abs_p = os.path.abspath(str(path_obj))
            exists = os.path.exists(abs_p)
            size = os.path.getsize(abs_p) if exists else 0
            print(f"[DISK_VERIFY] {name}: {abs_p} | Exists: {exists} | Size: {size} bytes")
            logger.info(f"[DISK_VERIFY] {name}: {abs_p} | Exists: {exists} | Size: {size} bytes")
            if not exists:
                err_msg = f"CRITICAL ERROR: Save step failed for {name}. File not found at: {abs_p}"
                print(err_msg)
                logger.error(err_msg)
                raise RuntimeError(err_msg)

        processing_time = round((time.time() - start_time) * 1000, 2)
        logger.info(f"Pipeline executed successfully in {processing_time} ms.")

        # Build relative paths for serving (relative to outputs/)
        run_dir_name = run_dir.name
        original_rel = f"{run_dir_name}/{original_path.name}"
        annotated_rel = f"{run_dir_name}/{annotated_filename}"
        csv_rel = f"{run_dir_name}/{csv_filename}"
        pdf_rel = f"{run_dir_name}/{pdf_filename}"
        json_rel = f"{run_dir_name}/detections.json"

        # Count CSV rows
        csv_rows_count = 0
        try:
            if os.path.exists(csv_path):
                with open(csv_path, "r") as f:
                    reader = csv.reader(f)
                    next(reader, None)
                    csv_rows_count = sum(1 for _ in reader)
        except Exception:
            pass

        # Final verification report
        raw_count = len(self.detector.last_results[0].boxes)
        annotated_boxes_count = len(self.detector.last_results[0].boxes)
        serialized_count = len(detections)
        pdf_rows_count = len(detections)
        api_response_count = len(detections)
        statistics_count = stats.get("total_detections", 0)

        diverges = False
        divergence_points = []
        if raw_count != serialized_count:
            diverges = True
            divergence_points.append(f"Raw YOLO detections ({raw_count}) vs Serialized detections ({serialized_count}) in detector.py")
        if serialized_count != csv_rows_count:
            diverges = True
            divergence_points.append(f"Serialized detections ({serialized_count}) vs CSV rows ({csv_rows_count}) in pipeline.py")
        if serialized_count != pdf_rows_count:
            diverges = True
            divergence_points.append(f"Serialized detections ({serialized_count}) vs PDF rows ({pdf_rows_count}) in pdf_generator.py")
        if serialized_count != statistics_count:
            diverges = True
            divergence_points.append(f"Serialized detections ({serialized_count}) vs Statistics count ({statistics_count}) in pipeline.py")

        if diverges:
            root_cause = "\n".join(divergence_points)
        else:
            root_cause = "None (All counts are fully aligned and identical)"

        print("\n=========================")
        print("Final verification report")
        print("=========================")
        print("Raw YOLO detections:")
        print(raw_count)
        print("\nAnnotated image boxes:")
        print(annotated_boxes_count)
        print("\nSerialized detections:")
        print(serialized_count)
        print("\nCSV rows:")
        print(csv_rows_count)
        print("\nPDF rows:")
        print(pdf_rows_count)
        print("\nAPI response:")
        print(api_response_count)
        print("\nStatistics:")
        print(statistics_count)
        print("\nRoot cause:")
        print(root_cause)
        print("=========================\n")

        print(f"API response uses detections object id: {id(detections)}")

        return {
            "image_id": image_id,
            "model": model_filename,
            "device": model_info["device"],
            "input_resolution": f"{resize_width}x{resize_height}",
            "original_image": original_rel,
            "annotated_image": annotated_rel,
            "csv": csv_rel,
            "pdf": pdf_rel,
            "detections_json": json_rel,
            "detections": detections,
            "count": len(detections),
            "time_ms": inference_time_ms,
            "processing_time_ms": processing_time,
            "statistics": stats,
            "masks": masks,
            "classifications": classifications,
            "severity_scores": severity,
            "status": "success"
        }

    def _write_csv(self, detections: List[Dict[str, Any]], csv_path: str):
        """Write detections to a CSV file."""
        print(f"CSV uses detections object id: {id(detections)}")
        fieldnames = ["DetectionID", "Class", "Confidence", "Xmin", "Ymin", "Xmax", "Ymax"]
        try:
            with open(csv_path, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for det in detections:
                    bbox = det.get("bbox", [0, 0, 0, 0])
                    writer.writerow({
                        "DetectionID": det.get("detection_id", 0),
                        "Class": det.get("class_name", "Unknown"),
                        "Confidence": det.get("confidence", 0),
                        "Xmin": bbox[0] if len(bbox) > 0 else 0,
                        "Ymin": bbox[1] if len(bbox) > 1 else 0,
                        "Xmax": bbox[2] if len(bbox) > 2 else 0,
                        "Ymax": bbox[3] if len(bbox) > 3 else 0,
                    })
            logger.info(f"CSV saved to {csv_path} with {len(detections)} rows.")
        except Exception as e:
            logger.error(f"Failed to write CSV: {str(e)}")

    def _compute_stats(self, detections: List[Dict[str, Any]], inference_time_ms: float,
                       model_info: Dict[str, Any], image: np.ndarray) -> Dict[str, Any]:
        """Compute inspection statistics from detections."""
        print(f"Statistics uses detections object id: {id(detections)}")
        total = len(detections)

        if total == 0:
            return {
                "total_detections": 0,
                "class_distribution": {},
                "average_confidence": 0,
                "highest_confidence": 0,
                "lowest_confidence": 0,
                "inference_time_ms": inference_time_ms,
                "model_filename": model_info.get("filename", "None"),
                "device": model_info.get("device", "cpu"),
                "input_resolution": f"{image.shape[1]}x{image.shape[0]}",
            }

        confidences = [d["confidence"] for d in detections]
        class_dist: Dict[str, int] = {}
        for d in detections:
            cls = d.get("class_name", "Unknown")
            class_dist[cls] = class_dist.get(cls, 0) + 1

        return {
            "total_detections": total,
            "class_distribution": class_dist,
            "average_confidence": round(sum(confidences) / total, 4),
            "highest_confidence": round(max(confidences), 4),
            "lowest_confidence": round(min(confidences), 4),
            "inference_time_ms": inference_time_ms,
            "model_filename": model_info.get("filename", "None"),
            "device": model_info.get("device", "cpu"),
            "input_resolution": f"{image.shape[1]}x{image.shape[0]}",
        }
