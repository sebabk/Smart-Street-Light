import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from plc_communication import PLCCommunication

def main():
    plc = PLCCommunication(mode="MOCK")

    plc.send_vehicle_counts(18, 6)
    plc.send_green_times(270, 90)
    plc.send_heartbeat(1)

    data = plc.read_all_registers()

    print("Resultado de comunicación MOCK:")
    for name, value in data.items():
        print(f"{name} = {value}")

    assert data["D100"] == 18
    assert data["D101"] == 6
    assert data["D103"] == 270
    assert data["D104"] == 90
    assert data["D105"] == 1

    print("TEST CORRECTO")

if __name__ == "__main__":
    main()
