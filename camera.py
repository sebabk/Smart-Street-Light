
"""
adaptive_timing.py

Calcula los tiempos adaptativos de verde para dos calles.

Entrada:
    Cantidad de vehículos en calle A y calle B.

Salida:
    Tiempo verde A y B en unidades de 100 ms.

El algoritmo es determinista: los mismos conteos y parámetros
siempre producen los mismos tiempos.
"""

from dataclasses import dataclass


@dataclass
class TimingConfig:

    min_green: int = 8
    max_green: int = 30
    total_green: int = 36
    max_vehicles: int = 100

    def validate(self):

        if self.min_green <= 0:
            raise ValueError("El verde mínimo debe ser positivo.")

        if self.max_green < self.min_green:
            raise ValueError("El verde máximo debe ser >= al mínimo.")

        if self.total_green < 2 * self.min_green:
            raise ValueError(
                "El presupuesto total no permite respetar "
                "el mínimo de ambas calles."
            )

        if self.total_green > 2 * self.max_green:
            raise ValueError(
                "El presupuesto total supera la capacidad máxima."
            )

        if self.max_vehicles <= 0:
            raise ValueError("max_vehicles debe ser positivo.")


class AdaptiveTiming:

    def __init__(self, config=None):

        self.config = config or TimingConfig()
        self.config.validate()

    def _validate_count(self, vehicles):

        if not isinstance(vehicles, int):
            raise TypeError("El conteo debe ser un número entero.")

        if vehicles < 0:
            raise ValueError("El conteo no puede ser negativo.")

        return min(
            vehicles,
            self.config.max_vehicles
        )

    def calculate(self, vehicles_a, vehicles_b):
        """
        Calcula los tiempos de verde para ambas calles.

        Retorna:
            {
                "time_a_seconds": ...,
                "time_b_seconds": ...,
                "time_a_register": ...,
                "time_b_register": ...
            }
        """

        cfg = self.config

        vehicles_a = self._validate_count(vehicles_a)
        vehicles_b = self._validate_count(vehicles_b)

        # Tiempo mínimo garantizado para ambas calles.
        remaining = cfg.total_green - 2 * cfg.min_green

        # Si no existen vehículos, repartimos equitativamente.
        total_vehicles = vehicles_a + vehicles_b

        if total_vehicles == 0:

            time_a = cfg.total_green // 2
            time_b = cfg.total_green - time_a

        else:

            # Reparto proporcional del tiempo restante.
            extra_a = round(
                remaining * vehicles_a / total_vehicles
            )

            extra_b = remaining - extra_a

            time_a = cfg.min_green + extra_a
            time_b = cfg.min_green + extra_b

        # Aplicar límites de seguridad del algoritmo.
        time_a = min(time_a, cfg.max_green)
        time_b = min(time_b, cfg.max_green)

        # Redistribuir cualquier tiempo que haya quedado
        # disponible por alcanzar los límites.
        difference = cfg.total_green - time_a - time_b

        if difference > 0:

            available_a = cfg.max_green - time_a
            add_a = min(difference, available_a)

            time_a += add_a
            difference -= add_a

            available_b = cfg.max_green - time_b
            add_b = min(difference, available_b)

            time_b += add_b
            difference -= add_b

        elif difference < 0:

            excess = -difference

            available_a = time_a - cfg.min_green
            subtract_a = min(excess, available_a)

            time_a -= subtract_a
            excess -= subtract_a

            available_b = time_b - cfg.min_green
            subtract_b = min(excess, available_b)

            time_b -= subtract_b

        # Conversión a unidades de 100 ms.
        register_a = time_a * 10
        register_b = time_b * 10

        return {
            "vehicles_a": vehicles_a,
            "vehicles_b": vehicles_b,
            "time_a_seconds": time_a,
            "time_b_seconds": time_b,
            "time_a_register": register_a,
            "time_b_register": register_b
        }


if __name__ == "__main__":

    algorithm = AdaptiveTiming()

    test_cases = [
        (18, 6),
        (6, 18),
        (10, 10),
        (0, 0),
        (30, 5),
        (5, 30)
    ]

    print("\n--- PRUEBAS DE TIEMPOS ADAPTATIVOS ---")

    for vehicles_a, vehicles_b in test_cases:

        result = algorithm.calculate(
            vehicles_a,
            vehicles_b
        )

        print(
            f"\nCalle A: {vehicles_a} vehículos"
            f"\nCalle B: {vehicles_b} vehículos"
            f"\nVerde A: {result['time_a_seconds']} s"
            f"\nVerde B: {result['time_b_seconds']} s"
            f"\nD103: {result['time_a_register']}"
            f"\nD104: {result['time_b_register']}"
        )
