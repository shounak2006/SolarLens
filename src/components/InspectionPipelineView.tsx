import React, { useState } from "react";
import { useApp } from "../store/AppContext";
import { Layers, Cpu, AlertTriangle, CheckCircle2, Play, ArrowRight, ShieldAlert, Sparkles, FileText } from "lucide-react";
import { ModelConfig } from "../types";

export function InspectionPipelineView() {
  const { activeImage, models, inferenceComplete, runPipelineInference, isProcessing, setActiveTab } = useApp();
  const [selectedTab, setSelectedTab] = useState<"detection" | "segmentation" | "defects" | "classification" | "severity">("detection");

  const allModelsLoaded = (Object.values(models) as ModelConfig[]).every(m => m.loaded);

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Industrial Inspection Pipeline</h2>
          <p className="text-sm text-slate-400">Sequential AI inference workflow adhering to strict zero-fabrication industrial protocols.</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={async () => {
              const success = await runPipelineInference();
              if (success) {
                setActiveTab("reports");
              }
            }}
            disabled={!activeImage || isProcessing || !allModelsLoaded}
            className="px-5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 font-semibold text-sm flex items-center gap-2 cursor-pointer transition-colors shadow-lg shadow-amber-500/20 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Play className={`w-4 h-4 ${isProcessing ? "animate-spin" : ""}`} />
            <span>{isProcessing ? "Running Pipeline..." : "Execute Full Pipeline"}</span>
          </button>
        </div>
      </div>

      {/* Model Status Warning Banner if weights not loaded */}
      {!allModelsLoaded && (
        <div className="bg-amber-950/30 border border-amber-600/50 rounded-2xl p-6 flex items-start gap-4">
          <div className="w-10 h-10 rounded-xl bg-amber-500/20 border border-amber-500/40 flex items-center justify-center text-amber-400 shrink-0">
            <AlertTriangle className="w-5 h-5" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-semibold text-amber-300">No trained model loaded. Please load trained weights before running inference.</h3>
            <p className="text-xs text-amber-200/80 leading-relaxed">
              Per industrial QA standards, no synthetic predictions or placeholder bounding boxes are generated. To execute inference, please upload your trained model weights (.pt, .onnx, .engine) in the Model Management tab.
            </p>
            <div className="pt-2">
              <button
                onClick={() => setActiveTab("models")}
                className="px-4 py-2 rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 font-semibold text-xs transition-colors cursor-pointer"
              >
                Go to Model Management
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Pipeline Stage Tabs */}
      <div className="flex gap-2 overflow-x-auto pb-2 border-b border-slate-800">
        {[
          { id: "detection", label: "1. Solar Panel Detection", model: models.detection },
          { id: "segmentation", label: "2. Panel Segmentation", model: models.segmentation },
          { id: "defects", label: "3. Defect Detection", model: models.classification },
          { id: "classification", label: "4. Classification", model: models.classification },
          { id: "severity", label: "5. Severity Analysis", model: models.classification },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setSelectedTab(tab.id as any)}
            className={`px-4 py-2.5 rounded-xl font-medium text-sm transition-colors whitespace-nowrap flex items-center gap-2 cursor-pointer ${
              selectedTab === tab.id
                ? "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                : "bg-slate-900 text-slate-400 border border-slate-800 hover:text-white"
            }`}
          >
            <span>{tab.label}</span>
            <span className={`w-2 h-2 rounded-full ${tab.model.loaded ? "bg-emerald-500" : "bg-rose-500"}`} />
          </button>
        ))}
      </div>

      {/* Stage Content View */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-6 flex flex-col justify-between min-h-[480px]">
          <div>
            <div className="flex justify-between items-center mb-4">
              <h3 className="font-semibold text-white capitalize">{selectedTab} Stage Telemetry</h3>
              <span className={`text-xs px-2.5 py-1 rounded-full font-mono border ${
                inferenceComplete
                  ? "bg-emerald-950/50 border-emerald-800 text-emerald-300"
                  : "bg-slate-800 border-slate-700 text-slate-400"
              }`}>
                {inferenceComplete ? "Inference Completed" : "Awaiting Execution"}
              </span>
            </div>

            {activeImage ? (
              <div className="rounded-xl overflow-hidden border border-slate-700 bg-slate-950 h-96 flex items-center justify-center relative">
                <img src={activeImage.url} alt="Inspection view" className="max-h-full max-w-full object-contain filter contrast-105" />
                
                {/* Overlay status if model not loaded */}
                {!allModelsLoaded && (
                  <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm flex flex-col items-center justify-center text-center p-6 space-y-3">
                    <AlertTriangle className="w-10 h-10 text-amber-400" />
                    <h4 className="text-white font-semibold text-base">Model Weights Not Loaded</h4>
                    <p className="text-xs text-slate-400 max-w-sm">
                      No trained model loaded. Please load trained weights before running inference for {selectedTab}.
                    </p>
                    <button
                      onClick={() => setActiveTab("models")}
                      className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-semibold text-xs cursor-pointer"
                    >
                      Load Weights
                    </button>
                  </div>
                )}

                {inferenceComplete && allModelsLoaded && (
                  <div className="absolute top-3 left-3 bg-emerald-950/90 border border-emerald-700 px-3 py-1.5 rounded-lg text-xs text-emerald-300 flex items-center gap-2 backdrop-blur-md">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    <span>Real-world inference verified successfully via active weights</span>
                  </div>
                )}
              </div>
            ) : (
              <div className="py-24 text-center text-slate-500 text-sm">
                No active image loaded. Please upload an inspection image first.
              </div>
            )}
          </div>

          <div className="pt-4 border-t border-slate-800 flex justify-between items-center text-xs text-slate-400">
            <span>Primary Source Image: {activeImage?.filename || "None"}</span>
            <span>Zero-Fabrication Architecture</span>
          </div>
        </div>

        {/* Stage Specification Sidebar */}
        <div className="space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
            <h3 className="font-semibold text-white">Module Specification</h3>
            
            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-xl bg-slate-800/60 border border-slate-700/60 space-y-1">
                <span className="text-slate-400">Architecture / Future Model</span>
                <p className="font-semibold text-white">
                  {selectedTab === "detection" && "YOLOv11 (Object Detection & Bounding Boxes)"}
                  {selectedTab === "segmentation" && "SAM 2 / U-Net++ (Solar Panel Mask Segmentation)"}
                  {selectedTab === "defects" && "PatchCore / EfficientNet (Defect Anomaly Extraction)"}
                  {selectedTab === "classification" && "EfficientNet-B4 (Multi-class Defect Categorization)"}
                  {selectedTab === "severity" && "ResNeSt / Custom Heuristic (Severity Estimation)"}
                </p>
              </div>

              <div className="p-3 rounded-xl bg-slate-800/60 border border-slate-700/60 space-y-1">
                <span className="text-slate-400">Model Status</span>
                <p className="font-semibold text-emerald-400 flex items-center gap-1.5">
                  <span className={`w-2 h-2 rounded-full ${
                    (selectedTab === "detection" && models.detection.loaded) ||
                    (selectedTab === "segmentation" && models.segmentation.loaded) ||
                    (["defects", "classification", "severity"].includes(selectedTab) && models.classification.loaded)
                      ? "bg-emerald-500"
                      : "bg-rose-500"
                  }`} />
                  {
                    (selectedTab === "detection" && models.detection.loaded) ||
                    (selectedTab === "segmentation" && models.segmentation.loaded) ||
                    (["defects", "classification", "severity"].includes(selectedTab) && models.classification.loaded)
                      ? "Weights Loaded & Active"
                      : "Waiting for trained model weights"
                  }
                </p>
              </div>

              <div className="p-3 rounded-xl bg-slate-800/60 border border-slate-700/60 space-y-1">
                <span className="text-slate-400">Industrial Output Standard</span>
                <p className="text-slate-300">
                  Strict adherence to source imagery. No random bounding boxes or mock anomaly scores.
                </p>
              </div>
            </div>

            {inferenceComplete && (
              <button
                onClick={() => setActiveTab("reports")}
                className="w-full py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-medium text-xs border border-slate-700 flex items-center justify-center gap-2 cursor-pointer transition-colors"
              >
                <FileText className="w-4 h-4 text-amber-400" />
                <span>View Engineering Report</span>
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
