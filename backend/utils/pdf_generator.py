import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from backend.utils.logger import setup_logger

logger = setup_logger("pdf_generator")

def generate_pdf_report(pdf_path: str, original_img_path: str, annotated_img_path: str, detections: list, stats: dict) -> bool:
    """
    Generate a certified engineering report in PDF format including:
    - Original image
    - Annotated image
    - Detection stats (Total detections, Class distribution, Average confidence, Model filename, Inference time, Device)
    - Full detection table
    """
    logger.info(f"Generating PDF report at {pdf_path}...")
    try:
        # Setup document
        doc = SimpleDocTemplate(
            pdf_path, 
            pagesize=letter, 
            rightMargin=36, 
            leftMargin=36, 
            topMargin=36, 
            bottomMargin=36
        )
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#0f172a'),
            spaceAfter=12
        )
        section_style = ParagraphStyle(
            'SectionStyle',
            parent=styles['Heading2'],
            fontSize=11,
            leading=15,
            textColor=colors.HexColor('#1e293b'),
            spaceBefore=12,
            spaceAfter=6
        )
        text_style = ParagraphStyle(
            'TextStyle',
            parent=styles['Normal'],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor('#334155')
        )
        
        # Header / Title
        story.append(Paragraph("SolarLens AI - Engineering Inspection Report", title_style))
        story.append(Spacer(1, 10))
        
        # Metadata and Stats Table (two-column layout)
        class_dist_str = ", ".join([f"{k} ({v})" for k, v in stats.get('class_distribution', {}).items()])
        if not class_dist_str:
            class_dist_str = "None"
            
        meta_data = [
            [Paragraph("<b>Inspection Metadata</b>", section_style), Paragraph("<b>Inference Statistics</b>", section_style)],
            [
                Paragraph(
                    f"<b>Model Filename:</b> {stats.get('model_filename', 'N/A')}<br/>"
                    f"<b>Device:</b> {stats.get('device', 'cpu')}<br/>"
                    f"<b>Input Resolution:</b> {stats.get('input_resolution', 'N/A')}<br/>"
                    f"<b>Inference Time:</b> {stats.get('inference_time_ms', 0.0)} ms", 
                    text_style
                ),
                Paragraph(
                    f"<b>Total Detections:</b> {stats.get('total_detections', 0)}<br/>"
                    f"<b>Average Confidence:</b> {round(stats.get('average_confidence', 0.0) * 100, 1)}%<br/>"
                    f"<b>Highest Confidence:</b> {round(stats.get('highest_confidence', 0.0) * 100, 1)}%<br/>"
                    f"<b>Class Distribution:</b> {class_dist_str}", 
                    text_style
                )
            ]
        ]
        
        meta_table = Table(meta_data, colWidths=[270, 270])
        meta_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 12))
        
        # Side-by-side Images
        story.append(Paragraph("<b>Visual Analytics (Original vs. Annotated)</b>", section_style))
        try:
            # Check if image files exist
            if os.path.exists(original_img_path) and os.path.exists(annotated_img_path):
                img1 = Image(original_img_path, width=260, height=195)
                img2 = Image(annotated_img_path, width=260, height=195)
                img_table = Table([[img1, img2]], colWidths=[270, 270])
                img_table.setStyle(TableStyle([
                    ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                ]))
                story.append(img_table)
            else:
                story.append(Paragraph("[Error: Image files missing for rendering]", text_style))
        except Exception as e:
            logger.error(f"Error adding images to PDF: {str(e)}")
            story.append(Paragraph(f"[Error rendering inspection images: {str(e)}]", text_style))
            
        story.append(Spacer(1, 12))
        
        # Detection Table
        story.append(Paragraph("<b>Anomalies Detection Table</b>", section_style))
        
        print(f"PDF uses detections object id: {id(detections)}")
        print(f"PDF rows: {len(detections)}")
        
        table_data = [["ID", "Class", "Confidence", "Bounding Box (Xmin, Ymin, Xmax, Ymax)"]]
        for det in detections:
            bbox = det.get("bbox", [0.0, 0.0, 0.0, 0.0])
            bbox_str = f"[{bbox[0]}, {bbox[1]}, {bbox[2]}, {bbox[3]}]"
            table_data.append([
                str(det.get("detection_id", "")),
                det.get("class_name", "Unknown"),
                f"{round(det.get('confidence', 0.0) * 100, 1)}%",
                bbox_str
            ])
            
        if not detections:
            table_data.append(["-", "No anomalies detected", "-", "-"])
            
        det_table = Table(table_data, colWidths=[40, 130, 80, 290])
        det_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#0f172a')),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,0), 5),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')])
        ]))
        story.append(det_table)
        
        # Build Document
        doc.build(story)
        logger.info(f"PDF report successfully created at {pdf_path}")
        return True
    except Exception as e:
        logger.error(f"Failed to generate PDF report: {str(e)}")
        return False
