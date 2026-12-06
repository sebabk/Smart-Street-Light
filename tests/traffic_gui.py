import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

import cv2
from PIL import Image, ImageTk, ImageOps

from config import AppConfig
from vehicle_detection import VehicleDetector
from image_processor import ImageProcessor
from adaptive_timing import AdaptiveTiming, TimingConfig


class TrafficGUI:
    # Viewport fijo para que las imágenes no agranden los paneles ni desplacen
    # los controles. La imagen se ajusta conservando su relación de aspecto.
    VIEW_W = 600
    VIEW_H = 420

    def __init__(self, root, plc):
        self.root = root
        self.plc = plc
        self.config = AppConfig()
        self.detector = None
        self.processor = None

        self.images = {"A": None, "B": None}
        self.processed_images = {"A": None, "B": None}
        self.image_paths = {"A": None, "B": None}
        self.current_counts = {"A": 0, "B": 0}
        self.current_times = None
        self.heartbeat = 0

        # ROI normalizado: (x1, y1, x2, y2), coordenadas entre 0 y 1.
        # Por defecto se analiza toda la imagen.
        self.rois = {"A": (0.0, 0.0, 1.0, 1.0), "B": (0.0, 0.0, 1.0, 1.0)}
        self.roi_mode = None
        self.drag_start = None
        self.canvas_images = {"A": None, "B": None}
        self.canvas_photo = {"A": None, "B": None}
        self.image_bounds = {"A": None, "B": None}
        self.roi_rect_ids = {"A": None, "B": None}

        timing_config = TimingConfig(
            min_green=self.config.min_green,
            max_green=self.config.max_green,
            total_green=self.config.total_green,
            max_vehicles=self.config.max_vehicles
        )
        self.adaptive = AdaptiveTiming(timing_config)

        self.root.title("Sistema de semáforo inteligente - Prototipo")
        self.root.geometry("1380x820")
        self.root.minsize(1050, 680)
        self._build_ui()
        self._set_status("Listo. Carga una imagen para cada acceso. PLC: MOCK")

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=8)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        ttk.Label(
            main, text="SISTEMA DE SEMÁFORO INTELIGENTE",
            font=("Segoe UI", 16, "bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        content = ttk.Frame(main)
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)

        images_frame = ttk.Frame(content)
        images_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        images_frame.columnconfigure(0, weight=1)
        images_frame.columnconfigure(1, weight=1)
        images_frame.rowconfigure(0, weight=1)

        self.canvases = {}
        for col, street in enumerate(("A", "B")):
            frame = ttk.LabelFrame(images_frame, text=f"ACCESO {street}", padding=5)
            frame.grid(row=0, column=col, sticky="nsew", padx=3)
            frame.columnconfigure(0, weight=1)
            frame.rowconfigure(0, weight=1)
            canvas = tk.Canvas(
                frame, width=self.VIEW_W, height=self.VIEW_H,
                background="#e8e8e8", highlightthickness=0
            )
            canvas.grid(row=0, column=0, sticky="nsew")
            canvas.create_text(
                self.VIEW_W // 2, self.VIEW_H // 2,
                text=f"Carga la imagen del acceso {street}",
                fill="#555555", font=("Segoe UI", 12), tags="placeholder"
            )
            canvas.bind("<Configure>", lambda event, s=street: self._render_canvas(s))
            canvas.bind("<ButtonPress-1>", lambda event, s=street: self._roi_start(event, s))
            canvas.bind("<B1-Motion>", lambda event, s=street: self._roi_drag(event, s))
            canvas.bind("<ButtonRelease-1>", lambda event, s=street: self._roi_finish(event, s))
            self.canvases[street] = canvas

        side = ttk.Frame(content, width=245)
        side.grid(row=0, column=1, sticky="ns")
        side.grid_propagate(False)

        count_frame = ttk.LabelFrame(side, text="Conteo de vehículos", padding=8)
        count_frame.pack(fill="x", pady=(0, 7))
        self.count_a = tk.StringVar(value="Acceso A: 0 vehículos")
        self.count_b = tk.StringVar(value="Acceso B: 0 vehículos")
        ttk.Label(count_frame, textvariable=self.count_a, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=3)
        ttk.Label(count_frame, textvariable=self.count_b, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=3)
        self.type_a = tk.StringVar(value="A: sin análisis")
        self.type_b = tk.StringVar(value="B: sin análisis")
        ttk.Label(count_frame, textvariable=self.type_a, wraplength=220).pack(anchor="w", pady=2)
        ttk.Label(count_frame, textvariable=self.type_b, wraplength=220).pack(anchor="w", pady=2)

        timing_frame = ttk.LabelFrame(side, text="Tiempos adaptativos", padding=8)
        timing_frame.pack(fill="x", pady=(0, 7))
        self.green_a = tk.StringVar(value="Verde A: -- s")
        self.green_b = tk.StringVar(value="Verde B: -- s")
        self.red_a = tk.StringVar(value="Rojo A: -- s")
        self.red_b = tk.StringVar(value="Rojo B: -- s")
        for var in (self.green_a, self.green_b, self.red_a, self.red_b):
            ttk.Label(timing_frame, textvariable=var).pack(anchor="w", pady=2)

        plc_frame = ttk.LabelFrame(side, text="PLC / registros MOCK", padding=8)
        plc_frame.pack(fill="x", pady=(0, 7))
        self.plc_state = tk.StringVar(value="Estado D102: --")
        self.plc_registers = tk.StringVar(value="D100-D105: --")
        ttk.Label(plc_frame, textvariable=self.plc_state).pack(anchor="w")
        ttk.Label(plc_frame, textvariable=self.plc_registers, wraplength=220).pack(anchor="w", pady=4)

        roi_info = ttk.LabelFrame(side, text="ROI por acceso", padding=8)
        roi_info.pack(fill="x")
        ttk.Label(roi_info, text="Arrastra sobre la imagen para delimitar la zona de conteo.", wraplength=220).pack(anchor="w")
        self.roi_status = tk.StringVar(value="A y B: imagen completa")
        ttk.Label(roi_info, textvariable=self.roi_status, wraplength=220).pack(anchor="w", pady=(5, 0))

        controls = ttk.LabelFrame(main, text="Controles", padding=7)
        controls.grid(row=2, column=0, sticky="ew", pady=(7, 5))
        # Dos filas para evitar que los botones queden cortados en ventanas pequeñas.
        row1 = ttk.Frame(controls)
        row1.pack(fill="x", pady=2)
        row2 = ttk.Frame(controls)
        row2.pack(fill="x", pady=2)
        ttk.Button(row1, text="Cargar imagen A", command=lambda: self.load_image("A")).pack(side="left", padx=3)
        ttk.Button(row1, text="Cargar imagen B", command=lambda: self.load_image("B")).pack(side="left", padx=3)
        ttk.Button(row1, text="Analizar ambas imágenes", command=self.analyze_images).pack(side="left", padx=3)
        ttk.Button(row2, text="Dibujar ROI A", command=lambda: self.enable_roi("A")).pack(side="left", padx=3)
        ttk.Button(row2, text="Dibujar ROI B", command=lambda: self.enable_roi("B")).pack(side="left", padx=3)
        ttk.Button(row2, text="ROI completo A", command=lambda: self.reset_roi("A")).pack(side="left", padx=3)
        ttk.Button(row2, text="ROI completo B", command=lambda: self.reset_roi("B")).pack(side="left", padx=3)
        ttk.Button(row2, text="Enviar al PLC MOCK", command=self.send_to_plc).pack(side="left", padx=3)
        ttk.Button(row2, text="Leer registros", command=self.read_plc).pack(side="left", padx=3)

        self.status = tk.StringVar(value="")
        ttk.Label(main, textvariable=self.status, relief="sunken", anchor="w").grid(row=3, column=0, sticky="ew")

    def _set_status(self, text):
        self.status.set(text)

    def _ensure_detector(self):
        if self.processor is None:
            self._set_status("Cargando modelo YOLO...")
            self.root.update_idletasks()
            self.detector = VehicleDetector(self.config.model_path, self.config.confidence)
            self.processor = ImageProcessor(self.detector, counter=None)

    def load_image(self, street):
        path = filedialog.askopenfilename(
            title=f"Seleccionar imagen del acceso {street}",
            filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.bmp"), ("Todos los archivos", "*.*")]
        )
        if not path:
            return
        image = cv2.imread(path)
        if image is None:
            messagebox.showerror("Error", f"No se pudo abrir la imagen del acceso {street}.")
            return
        self.images[street] = image
        self.processed_images[street] = None
        self.image_paths[street] = path
        self.rois[street] = (0.0, 0.0, 1.0, 1.0)
        self._render_canvas(street)
        self.current_times = None
        self._update_roi_status()
        self._set_status(f"Imagen cargada para acceso {street}: {Path(path).name}. ROI reiniciado.")

    def enable_roi(self, street):
        if self.images[street] is None:
            messagebox.showwarning("Sin imagen", f"Primero carga la imagen del acceso {street}.")
            return
        self.roi_mode = street
        self._set_status(f"Dibuja el ROI del acceso {street}: mantén clic izquierdo y arrastra sobre la imagen.")

    def reset_roi(self, street):
        self.rois[street] = (0.0, 0.0, 1.0, 1.0)
        self._render_canvas(street)
        self.current_times = None
        self._update_roi_status()
        self._set_status(f"ROI del acceso {street} restablecido a imagen completa.")

    def _roi_start(self, event, street):
        if self.roi_mode != street or self.image_bounds[street] is None:
            return
        self.drag_start = (event.x, event.y)
        canvas = self.canvases[street]
        if self.roi_rect_ids[street] is not None:
            canvas.delete(self.roi_rect_ids[street])
        self.roi_rect_ids[street] = canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="#00a000", width=2, dash=(5, 3)
        )

    def _roi_drag(self, event, street):
        if self.roi_mode != street or self.drag_start is None:
            return
        x0, y0 = self.drag_start
        self.canvases[street].coords(self.roi_rect_ids[street], x0, y0, event.x, event.y)

    def _roi_finish(self, event, street):
        if self.roi_mode != street or self.drag_start is None:
            return
        bounds = self.image_bounds[street]
        x0, y0 = self.drag_start
        self.drag_start = None
        self.roi_mode = None
        if bounds is None:
            return
        left, top, right, bottom = bounds
        xa, xb = sorted((max(left, min(right, x0)), max(left, min(right, event.x))))
        ya, yb = sorted((max(top, min(bottom, y0)), max(top, min(bottom, event.y))))
        if xb - xa < 5 or yb - ya < 5:
            self._render_canvas(street)
            self._set_status("ROI demasiado pequeño; vuelve a dibujarlo.")
            return
        self.rois[street] = (
            (xa - left) / (right - left), (ya - top) / (bottom - top),
            (xb - left) / (right - left), (yb - top) / (bottom - top)
        )
        self._render_canvas(street)
        self.current_times = None
        self._update_roi_status()
        self._set_status(f"ROI del acceso {street} definido. Ejecuta nuevamente el análisis.")

    def _update_roi_status(self):
        def label(roi):
            return "completa" if roi == (0.0, 0.0, 1.0, 1.0) else "personalizada"
        self.roi_status.set(f"A: {label(self.rois['A'])} | B: {label(self.rois['B'])}")

    def _render_canvas(self, street):
        canvas = self.canvases[street]
        canvas.delete("all")
        image = self.processed_images[street] if self.processed_images[street] is not None else self.images[street]
        if image is None:
            canvas.create_text(canvas.winfo_width() // 2, canvas.winfo_height() // 2,
                               text=f"Carga la imagen del acceso {street}", fill="#555555")
            self.image_bounds[street] = None
            return
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb)
        cw = max(1, canvas.winfo_width())
        ch = max(1, canvas.winfo_height())
        fitted = ImageOps.contain(pil, (cw - 12, ch - 12), method=Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(fitted)
        x = (cw - fitted.width) // 2
        y = (ch - fitted.height) // 2
        self.canvas_photo[street] = photo
        canvas.create_image(x, y, image=photo, anchor="nw")
        self.image_bounds[street] = (x, y, x + fitted.width, y + fitted.height)
        rx1, ry1, rx2, ry2 = self.rois[street]
        bounds = self.image_bounds[street]
        px1 = bounds[0] + rx1 * fitted.width
        py1 = bounds[1] + ry1 * fitted.height
        px2 = bounds[0] + rx2 * fitted.width
        py2 = bounds[1] + ry2 * fitted.height
        if self.rois[street] != (0.0, 0.0, 1.0, 1.0):
            canvas.create_rectangle(px1, py1, px2, py2, outline="#00b000", width=3)
            canvas.create_text(px1 + 5, py1 + 5, text=f"ROI {street}", anchor="nw",
                               fill="#00b000", font=("Segoe UI", 10, "bold"))

    def analyze_images(self):
        missing = [s for s in ("A", "B") if self.images[s] is None]
        if missing:
            messagebox.showwarning("Faltan imágenes", "Debes cargar una imagen para cada acceso. Falta: " + " y ".join(missing))
            return
        try:
            self._ensure_detector()
            results = {}
            total = 0
            for street in ("A", "B"):
                processed, detections, count, by_type = self.processor.process_independent(
                    self.images[street], street, roi=self.rois[street]
                )
                results[street] = (processed, detections, count, by_type)
                total += len(detections)
                self.processed_images[street] = processed
                self.current_counts[street] = count
                self._render_canvas(street)
            self.count_a.set(f"Acceso A: {results['A'][2]} vehículos")
            self.count_b.set(f"Acceso B: {results['B'][2]} vehículos")
            self.type_a.set("A: " + self._format_types(results['A'][3]))
            self.type_b.set("B: " + self._format_types(results['B'][3]))
            self.current_times = self.adaptive.calculate(results['A'][2], results['B'][2])
            self._update_timing_labels()
            self._set_status(f"Análisis completado. Detecciones dentro de los ROI: {total}.")
        except Exception as exc:
            messagebox.showerror("Error de análisis", str(exc))
            self._set_status("Error durante el análisis.")

    @staticmethod
    def _format_types(by_type):
        if not by_type:
            return "sin vehículos detectados"
        return ", ".join(f"{name}: {count}" for name, count in sorted(by_type.items()))

    def _update_timing_labels(self):
        t = self.current_times
        self.green_a.set(f"Verde A: {t['green_a']} s")
        self.green_b.set(f"Verde B: {t['green_b']} s")
        red_a = t["green_b"] + t["yellow_b"] + 2 * t["all_red"]
        red_b = t["green_a"] + t["yellow_a"] + 2 * t["all_red"]
        self.red_a.set(f"Rojo A aproximado: {red_a} s")
        self.red_b.set(f"Rojo B aproximado: {red_b} s")

    def send_to_plc(self):
        if self.current_times is None:
            messagebox.showwarning("Sin cálculo", "Primero analiza ambas imágenes.")
            return
        try:
            self.plc.send_vehicle_counts(self.current_counts["A"], self.current_counts["B"])
            time_a = self.adaptive.seconds_to_plc_units(self.current_times["green_a"], 100)
            time_b = self.adaptive.seconds_to_plc_units(self.current_times["green_b"], 100)
            self.plc.send_green_times(time_a, time_b)
            self.heartbeat = (self.heartbeat + 1) % 65536
            self.plc.send_heartbeat(self.heartbeat)
            self.read_plc()
            self._set_status("Datos enviados al MOCK interno de Python. No se han escrito en ISPSoft.")
        except Exception as exc:
            messagebox.showerror("Error PLC", str(exc))

    def read_plc(self):
        try:
            data = self.plc.read_all_registers()
            self.plc_state.set(f"Estado D102: {data['D102']}")
            self.plc_registers.set(" | ".join(f"{k}: {v}" for k, v in data.items()))
        except Exception as exc:
            messagebox.showerror("Error de lectura", str(exc))

    def close(self):
        self.plc.close()
        self.root.destroy()
