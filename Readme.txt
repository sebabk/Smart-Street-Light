TRAFFIC LIGHT PROJECT - PRIMERA IMPLEMENTACION GUI + IMAGENES

1) Requisitos
   - Python 3.10 o superior recomendado.
   - PyCharm.
   - Windows con Tkinter (normalmente incluido en Python).

2) Instalacion
   Abrir la terminal de PyCharm en la carpeta del proyecto:

   python -m pip install -r requirements.txt

3) Ejecucion
   python main.py

4) Prueba de comunicacion interna MOCK
   python tests/test_communication.py

5) Prueba del algoritmo adaptativo
   python tests/test_adaptive_system.py

IMPORTANTE SOBRE EL PLC:
El modo MOCK guarda D100-D105 en memoria Python. NO escribe en ISPSoft,
COMMGR ni en el simulador DVP-SX2. La comunicacion directa con el simulador
debe verificarse por separado; no se debe asumir que el simulador expone
un puerto Modbus RTU/COM.

6) Modelo YOLO
   Se usa yolov8n.pt. Ultralytics puede descargar el modelo en el primer uso.
   También se puede colocar el archivo yolov8n.pt en la carpeta del proyecto
   y mantener model_path="yolov8n.pt".

7) ROI
   Editar ROI_A y ROI_B en config.py. Los valores son coordenadas relativas
   entre 0 y 1: (x_inicio, y_inicio, x_fin, y_fin).
   Los ROI de ejemplo dividen la imagen en dos mitades. No son adecuados
   para todas las intersecciones; hay que ajustarlos a la geometría real.

8) Limitaciones
   - Una imagen estática permite contar objetos visibles, no seguir vehículos
     ni medir flujo temporal.
   - El conteo por centro de bounding box es una aproximación.
   - No es un controlador de tránsito certificado.
   - Antes de escribir en un PLC físico hay que verificar direccionamiento,
     puerto, protocolo, base de temporizadores, watchdog e interbloqueos.