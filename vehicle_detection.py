from pathlib import Path

class VehicleDetector:
    """
    Detector YOLOv8. La primera ejecución puede descargar yolov8n.pt
    si no está disponible localmente. Requiere conexión a Internet
    solamente para esa descarga inicial.
    """

    def __init__(self, model_path="yolov8n.pt", confidence=0.35):
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "Falta instalar ultralytics. Ejecuta: pip install ultralytics"
            ) from exc

        self.model_path = model_path
        self.confidence = confidence
        self.model = YOLO(model_path)

        self.vehicle_classes = {
            2: "auto",
            3: "motocicleta",
            5: "bus",
            7: "camion"
        }

    def detect(self, image):
        results = self.model.predict(
            source=image,
            conf=self.confidence,
            verbose=False
        )

        detections = []
        if not results:
            return detections

        result = results[0]
        if result.boxes is None:
            return detections

        for box in result.boxes:
            class_id = int(box.cls[0].item())
            if class_id not in self.vehicle_classes:
                continue

            x1, y1, x2, y2 = box.xyxy[0].tolist()
            detections.append({
                "bbox": (int(x1), int(y1), int(x2), int(y2)),
                "class_id": class_id,
                "class_name": self.vehicle_classes[class_id],
                "confidence": float(box.conf[0].item())
            })

        return detections
