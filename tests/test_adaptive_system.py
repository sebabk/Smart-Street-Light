import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_timing import AdaptiveTiming, TimingConfig
from plc_communication import PLCCommunication

def main():
    timing = AdaptiveTiming(TimingConfig())
    plc = PLCCommunication(mode="MOCK")

    vehicles_a, vehicles_b = 18, 6
    result = timing.calculate(vehicles_a, vehicles_b)

    plc.send_vehicle_counts(vehicles_a, vehicles_b)
    plc.send_green_times(
        timing.seconds_to_plc_units(result["green_a"]),
        timing.seconds_to_plc_units(result["green_b"])
    )

    print("Tiempos calculados:", result)
    print("Registros:", plc.read_all_registers())

if __name__ == "__main__":
    main()
