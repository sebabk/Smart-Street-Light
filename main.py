""" plc = PLCCommunication(
    mode="MODBUS_RTU",
    port="COM3",
    baudrate=9600,
    parity="E",
    stopbits=1,
    bytesize=8,
    slave_id=1
)"""

import tkinter as tk
from tkinter import messagebox

from plc_communication import PLCCommunication
from tests.traffic_gui import TrafficGUI


def main():
    # En esta etapa se utiliza MOCK.
    # Este modo NO comunica con el simulador ISPSoft.
    plc = PLCCommunication(mode="MOCK")

    root = tk.Tk()
    app = TrafficGUI(root, plc)
    root.protocol("WM_DELETE_WINDOW", app.close)

    try:
        root.mainloop()
    except Exception as exc:
        messagebox.showerror("Error general", str(exc))
        plc.close()


if __name__ == "__main__":
    main()
