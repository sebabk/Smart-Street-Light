from dataclasses import dataclass

@dataclass
class TimingConfig:
    min_green: int = 8
    max_green: int = 30
    total_green: int = 36
    max_vehicles: int = 100

class AdaptiveTiming:
    """Distribuye el presupuesto total de verde según los conteos A y B."""

    def __init__(self, config=None):
        self.config = config or TimingConfig()
        c = self.config
        if c.total_green < 2 * c.min_green:
            raise ValueError("total_green debe ser al menos 2 * min_green")
        if c.total_green > 2 * c.max_green:
            raise ValueError("total_green no puede superar 2 * max_green")

    def calculate(self, vehicles_a, vehicles_b):
        c = self.config
        a = max(0, min(int(vehicles_a), c.max_vehicles))
        b = max(0, min(int(vehicles_b), c.max_vehicles))

        if a + b == 0:
            green_a = c.total_green // 2
        else:
            green_a = round(c.total_green * a / (a + b))

        green_a = max(c.min_green, min(c.max_green, green_a))
        green_b = c.total_green - green_a

        # Ajuste de límites conservando el presupuesto total cuando sea posible.
        if green_b < c.min_green:
            green_b = c.min_green
            green_a = c.total_green - green_b
        elif green_b > c.max_green:
            green_b = c.max_green
            green_a = c.total_green - green_b

        return {
            "green_a": int(green_a),
            "green_b": int(green_b),
            "yellow_a": 3,
            "yellow_b": 3,
            "all_red": 1
        }

    @staticmethod
    def seconds_to_plc_units(seconds, unit_ms=100):
        """Convierte segundos a unidades del temporizador; verificar base real del PLC."""
        return int(round(seconds * 1000 / unit_ms))
