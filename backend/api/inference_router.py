import os
import json
import cv2
import numpy as np
import torch
import ultralytics
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from backend.inference.pipeline import InspectionPipeline
from backend.utils.logger import setup_logger

logger = setup_logger("inference_router")

router = APIRouter(prefix="/api", tags=["inference"])
pipeline = InspectionPipeline()

class InferenceResponse(BaseModel):
    image_id: str
    detections: List[Dict[str, Any]]
    masks: List[Dict[str, Any]]
    classifications: Dict[str, Any]
    severity_scores: Dict[str, Any]
    processing_time_ms: float
    status: str

@router.get("/health")
def health_check():
    try:
        model_loaded = pipeline.detector.loaded
        model_name = os.path.basename(pipeline.detector.model_path) if pipeline.detector.model_path else "None"
        device = pipeline.detector.device
        
        return {
            "status": "healthy",
            "model_loaded": model_loaded,
            "model_name": model_name,
            "device": device,
            "ultralytics_version": ultralytics.__version__,
            "torch_version": torch.__version__
        }
    except Exception as e:
        logger.error(f"Health check diagnostics error: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }

@router.post("/infer", response_model=InferenceResponse)
async def run_inference(
    file: UploadFile = File(...),
    preprocessing_config: Optional[str] = Form(None)
):
    logger.info(f"Received inference request for file: {file.filename}")
    
    # 1. Validate file extension
    if not file.filename.lower().endswith(('.jpg', '.jpeg', '.png', '.tiff', '.tif')):
        logger.error(f"Unsupported file format rejected: {file.filename}")
        raise HTTPException(
            status_code=400, 
            detail="Unsupported file format. Only JPG, PNG, and TIFF are supported."
        )

    # 2. Parse preprocessing config JSON
    config = {}
    if preprocessing_config:
        try:
            config = json.loads(preprocessing_config)
        except Exception as e:
            logger.error(f"Failed to parse preprocessing_config JSON: {str(e)}")
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid preprocessing_config JSON format: {str(e)}"
            )

    try:
        # 3. Read raw image bytes
        image_bytes = await file.read()
        
        # 4. Decode to OpenCV BGR image
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            logger.error(f"Failed to decode image: {file.filename}")
            raise HTTPException(
                status_code=400, 
                detail="Failed to decode uploaded image. The file may be corrupted or invalid."
            )

        # 5. Run end-to-end inspection pipeline
        result = pipeline.run(img, image_id=file.filename, preprocessing_config=config)
        return result
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Pipeline execution encountered error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Internal inference engine execution failure: {str(e)}"
        )
