# Prototipo: los ROI se expresan como fracciones de la imagen:
# (x1, y1, x2, y2), con valores entre 0.0 y 1.0.
# Deben ajustarse a la perspectiva de la imagen que se utilice.
from dataclasses import dataclass

ROI_A = (0.00, 0.60, 0.50, 1.00)
ROI_B = (0.50, 0.00, 1.00, 1.00)

# Clases COCO de vehículos reconocidas por YOLO.
VEHICLE_CLASS_IDS = {2: "auto", 3: "motocicleta", 5: "bus", 7: "camion"}

@dataclass
class AppConfig:
    plc_mode: str = "MOCK"
    model_path: str = "models/yolov8n.pt"
    confidence: float = 0.35
    image_width: int = 1100
    image_height: int = 650
    min_green: int = 8
    max_green: int = 30
    total_green: int = 36
    max_vehicles: int = 100
    yellow_seconds: int = 3
    all_red_seconds: int = 1
