import React, { useState } from "react";
import { useApp } from "../store/AppContext";
import { AlertTriangle, CheckCircle2, Play, FileText, Download, Image as ImageIcon, Table, ArrowDown } from "lucide-react";

export function InspectionPipelineView() {
  const { activeImage, models, inferenceComplete, runPipelineInference, isProcessing, setActiveTab, inferenceResult } = useApp();

  const detectionLoaded = models.detection.loaded;

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Industrial Inspection Pipeline</h2>
          <p className="text-sm text-slate-400">Sequential AI inference workflow using live YOLO detection model.</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={async () => {
              const success = await runPipelineInference();
              if (success) {
                setActiveTab("reports");
              }
            }}
            disabled={!activeImage || isProcessing || !detectionLoaded}
            className="px-5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 font-semibold text-sm flex items-center gap-2 cursor-pointer transition-colors shadow-lg shadow-amber-500/20 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Play className={`w-4 h-4 ${isProcessing ? "animate-spin" : ""}`} />
            <span>{isProcessing ? "Running Pipeline..." : "Execute Full Pipeline"}</span>
          </button>
        </div>
      </div>

      {/* Model Status Warning Banner */}
      {!detectionLoaded && (
        <div className="bg-amber-950/30 border border-amber-600/50 rounded-2xl p-6 flex items-start gap-4">
          <div className="w-10 h-10 rounded-xl bg-amber-500/20 border border-amber-500/40 flex items-center justify-center text-amber-400 shrink-0">
            <AlertTriangle className="w-5 h-5" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-semibold text-amber-300">Detection model not loaded. Please load weights before running inference.</h3>
            <p className="text-xs text-amber-200/80 leading-relaxed">
              Upload your trained YOLO model weights (.pt) in the Model Management tab. Only the detection model is required for inference.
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

      {/* Results Area */}
      {inferenceComplete && inferenceResult ? (
        <div className="space-y-8">
          {/* Original → Annotated Flow */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Original Image */}
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
              <div className="flex items-center gap-2">
                <ImageIcon className="w-4 h-4 text-slate-400" />
                <h3 className="font-semibold text-white text-sm">Original Image</h3>
              </div>
              <div className="rounded-xl overflow-hidden border border-slate-700 bg-slate-950 flex items-center justify-center" style={{ minHeight: "320px" }}>
                {activeImage && (
                  <img src={activeImage.url} alt="Original" className="max-h-80 max-w-full object-contain" />
                )}
              </div>
              <p className="text-xs text-slate-400 font-mono">{inferenceResult.image_id}</p>
            </div>

            {/* Arrow down on mobile, arrow right on desktop */}
            {/* Annotated Image */}
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  <h3 className="font-semibold text-white text-sm">Annotated Image (YOLO Detections)</h3>
                </div>
                <a
                  href={`/outputs/${inferenceResult.annotated_image}`}
                  download
                  className="text-xs text-amber-400 hover:text-amber-300 flex items-center gap-1"
                >
                  <Download className="w-3 h-3" />
                  <span>Download</span>
                </a>
              </div>
              <div className="rounded-xl overflow-hidden border border-emerald-800/40 bg-slate-950 flex items-center justify-center" style={{ minHeight: "320px" }}>
                <img
                  src={`/outputs/${inferenceResult.annotated_image}`}
                  alt="Annotated"
                  className="max-h-80 max-w-full object-contain"
                />
              </div>
              <div className="flex items-center gap-4 text-xs text-slate-400 font-mono">
                <span>Model: {inferenceResult.model}</span>
                <span>•</span>
                <span>{inferenceResult.time_ms}ms</span>
                <span>•</span>
                <span>{inferenceResult.count} detections</span>
              </div>
            </div>
          </div>

          {/* Detection Table */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Table className="w-4 h-4 text-amber-400" />
                <h3 className="font-semibold text-white">Detection Results</h3>
                <span className="text-xs text-slate-400 font-mono ml-2">({inferenceResult.count} detections)</span>
              </div>
              <div className="flex items-center gap-3">
                <a
                  href={`/outputs/${inferenceResult.csv}`}
                  download
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-xs border border-slate-700 flex items-center gap-1.5 transition-colors"
                >
                  <Download className="w-3 h-3 text-amber-400" />
                  <span>CSV</span>
                </a>
              </div>
            </div>

            {inferenceResult.detections.length > 0 ? (
              <div className="overflow-x-auto rounded-xl border border-slate-800">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="bg-slate-800/80 text-slate-300">
                      <th className="px-4 py-3 text-left font-semibold">ID</th>
                      <th className="px-4 py-3 text-left font-semibold">Class</th>
                      <th className="px-4 py-3 text-left font-semibold">Confidence</th>
                      <th className="px-4 py-3 text-left font-semibold">Xmin</th>
                      <th className="px-4 py-3 text-left font-semibold">Ymin</th>
                      <th className="px-4 py-3 text-left font-semibold">Xmax</th>
                      <th className="px-4 py-3 text-left font-semibold">Ymax</th>
                    </tr>
                  </thead>
                  <tbody>
                    {inferenceResult.detections.map((det, idx) => (
                      <tr key={idx} className="border-t border-slate-800 hover:bg-slate-800/40 transition-colors">
                        <td className="px-4 py-2.5 font-mono text-slate-300">{det.detection_id}</td>
                        <td className="px-4 py-2.5">
                          <span className="px-2 py-0.5 rounded-md bg-amber-500/10 border border-amber-500/20 text-amber-300 font-medium">
                            {det.class_name}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 font-mono text-emerald-400">{(det.confidence * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5 font-mono text-slate-400">{det.bbox[0]}</td>
                        <td className="px-4 py-2.5 font-mono text-slate-400">{det.bbox[1]}</td>
                        <td className="px-4 py-2.5 font-mono text-slate-400">{det.bbox[2]}</td>
                        <td className="px-4 py-2.5 font-mono text-slate-400">{det.bbox[3]}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="py-12 text-center text-slate-500 text-sm">
                No defects detected in this image.
              </div>
            )}
          </div>

          {/* Quick Stats Bar */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
              <span className="text-xs text-slate-400">Total Detections</span>
              <p className="text-2xl font-bold font-mono text-white">{inferenceResult.statistics.total_detections}</p>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
              <span className="text-xs text-slate-400">Average Confidence</span>
              <p className="text-2xl font-bold font-mono text-amber-400">{(inferenceResult.statistics.average_confidence * 100).toFixed(1)}%</p>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
              <span className="text-xs text-slate-400">Inference Time</span>
              <p className="text-2xl font-bold font-mono text-emerald-400">{inferenceResult.statistics.inference_time_ms}ms</p>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
              <span className="text-xs text-slate-400">Model</span>
              <p className="text-lg font-bold font-mono text-white truncate">{inferenceResult.model}</p>
              <p className="text-[10px] text-slate-500 font-mono">{inferenceResult.device}</p>
            </div>
          </div>

          {/* View Report Button */}
          <div className="flex justify-center">
            <button
              onClick={() => setActiveTab("reports")}
              className="px-6 py-3 rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 font-semibold text-sm flex items-center gap-2 cursor-pointer transition-colors shadow-lg shadow-amber-500/20"
            >
              <FileText className="w-4 h-4" />
              <span>View Full Engineering Report</span>
            </button>
          </div>
        </div>
      ) : (
        /* Pre-inference view */
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-6 min-h-[480px] flex flex-col items-center justify-center">
          {activeImage ? (
            <div className="text-center space-y-4">
              <div className="rounded-xl overflow-hidden border border-slate-700 bg-slate-950 inline-block">
                <img src={activeImage.url} alt="Preview" className="max-h-72 max-w-full object-contain" />
              </div>
              <p className="text-sm text-slate-300 font-medium">{activeImage.filename}</p>
              <p className="text-xs text-slate-500">
                {detectionLoaded
                  ? "Ready to run inference. Click 'Execute Full Pipeline' above."
                  : "Load the detection model first, then run inference."
                }
              </p>
            </div>
          ) : (
            <div className="text-center text-slate-500 text-sm space-y-2">
              <AlertTriangle className="w-10 h-10 text-slate-600 mx-auto" />
              <p>No active image loaded. Please upload an inspection image first.</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
