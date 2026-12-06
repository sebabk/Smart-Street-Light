from config import ROI_A, ROI_B

class VehicleCounter:
    """Cuenta detecciones cuyo centro cae dentro de cada ROI."""

    def __init__(self, roi_a=ROI_A, roi_b=ROI_B):
        self.rois = {"A": roi_a, "B": roi_b}

    @staticmethod
    def _inside(center, roi, width, height):
        x, y = center
        x1, y1, x2, y2 = roi
        return (
            x1 * width <= x <= x2 * width
            and y1 * height <= y <= y2 * height
        )

    def count(self, detections, image_shape):
        height, width = image_shape[:2]
        counts = {"A": 0, "B": 0}
        by_type = {"A": {}, "B": {}}

        for item in detections:
            x1, y1, x2, y2 = item["bbox"]
            center = ((x1 + x2) / 2, (y1 + y2) / 2)
            vehicle_type = item.get("class_name", "vehiculo")

            for street, roi in self.rois.items():
                if self._inside(center, roi, width, height):
                    counts[street] += 1
                    by_type[street][vehicle_type] = (
                        by_type[street].get(vehicle_type, 0) + 1
                    )
                    break

        return counts, by_type
