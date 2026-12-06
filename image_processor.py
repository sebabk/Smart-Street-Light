import cv2


class ImageProcessor:
    def __init__(self, detector, counter):
        self.detector = detector
        self.counter = counter

    def process(self, image):
        """Procesamiento heredado: divide una imagen mediante ROI_A y ROI_B."""
        if image is None:
            raise ValueError("La imagen está vacía o no pudo abrirse.")

        detections = self.detector.detect(image)
        counts, by_type = self.counter.count(detections, image.shape)
        output = image.copy()
        height, width = output.shape[:2]

        for street, roi in self.counter.rois.items():
            x1, y1, x2, y2 = roi
            p1 = (int(x1 * width), int(y1 * height))
            p2 = (int(x2 * width), int(y2 * height))
            cv2.rectangle(output, p1, p2, (255, 180, 0), 2)
            cv2.putText(
                output, f"ROI {street}", (p1[0] + 8, p1[1] + 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 180, 0), 2
            )

        self._draw_detections(output, detections)
        return output, detections, counts, by_type

    def process_independent(self, image, street_label, roi=None):
        """Analiza una imagen independiente y cuenta solo detecciones cuyo
        centro cae dentro del ROI normalizado (x1, y1, x2, y2).
        Si roi es None, utiliza la imagen completa.
        """
        if image is None:
            raise ValueError(f"La imagen del acceso {street_label} está vacía.")

        if roi is None:
            roi = (0.0, 0.0, 1.0, 1.0)
        x1r, y1r, x2r, y2r = roi
        if not (0 <= x1r < x2r <= 1 and 0 <= y1r < y2r <= 1):
            raise ValueError(f"El ROI del acceso {street_label} no es válido.")

        detections = self.detector.detect(image)
        height, width = image.shape[:2]
        x1p, y1p = int(x1r * width), int(y1r * height)
        x2p, y2p = int(x2r * width), int(y2r * height)
        filtered = []
        for item in detections:
            bx1, by1, bx2, by2 = item["bbox"]
            cx, cy = (bx1 + bx2) / 2, (by1 + by2) / 2
            if x1p <= cx <= x2p and y1p <= cy <= y2p:
                filtered.append(item)

        output = image.copy()
        if roi != (0.0, 0.0, 1.0, 1.0):
            cv2.rectangle(output, (x1p, y1p), (x2p, y2p), (0, 220, 0), 3)
            cv2.putText(output, f"ROI {street_label}", (x1p + 6, max(22, y1p + 22)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 220, 0), 2)
        self._draw_detections(output, filtered)

        counts_by_type = {}
        for item in filtered:
            name = item.get("class_name", "vehiculo")
            counts_by_type[name] = counts_by_type.get(name, 0) + 1

        return output, filtered, len(filtered), counts_by_type

    @staticmethod
    def _draw_detections(output, detections):
        for item in detections:
            x1, y1, x2, y2 = item["bbox"]
            label = f'{item["class_name"]} {item["confidence"]:.2f}'
            cv2.rectangle(output, (x1, y1), (x2, y2), (0, 220, 0), 2)
            cv2.putText(
                output, label, (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 0), 2
            )
