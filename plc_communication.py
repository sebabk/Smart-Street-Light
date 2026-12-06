
from pymodbus.client import ModbusSerialClient
from pymodbus.framer import FramerType


class PLCCommunication:

    # Direcciones Modbus de los registros D100-D105
    REGISTERS = {
        "D100": 0x1064,
        "D101": 0x1065,
        "D102": 0x1066,
        "D103": 0x1067,
        "D104": 0x1068,
        "D105": 0x1069
    }

    def __init__(
        self,
        mode="MOCK",
        port="COM3",
        baudrate=9600,
        slave_id=1,
        timeout=2
    ):

        self.mode = mode.upper()
        self.slave_id = slave_id
        self.client = None

        self.mock_registers = {
            "D100": 0,
            "D101": 0,
            "D102": 0,
            "D103": 150,
            "D104": 150,
            "D105": 0
        }

        if self.mode == "MOCK":
            print("PLC iniciado en modo MOCK.")

        elif self.mode == "MODBUS_RTU":

            self.client = ModbusSerialClient(
                port=port,
                framer=FramerType.RTU,
                baudrate=baudrate,
                bytesize=8,
                parity="E",
                stopbits=1,
                timeout=timeout
            )

            if not self.client.connect():
                raise ConnectionError(
                    f"No fue posible conectar con el PLC en {port}"
                )

            print(f"Conectado al PLC mediante {port}.")

        else:
            raise ValueError(
                "Modo inválido. Utiliza MOCK o MODBUS_RTU."
            )

    def _validate_device(self, device):

        if device not in self.REGISTERS:
            raise ValueError(
                f"Dispositivo desconocido: {device}"
            )

    def write_register(self, device, value):

        self._validate_device(device)

        if not isinstance(value, int) or not 0 <= value <= 65535:
            raise ValueError(
                "El valor debe ser un entero entre 0 y 65535."
            )

        if self.mode == "MOCK":
            self.mock_registers[device] = value
            return True

        address = self.REGISTERS[device]

        response = self.client.write_register(
            address=address,
            value=value,
            slave=self.slave_id
        )

        if response is None or response.isError():
            raise IOError(
                f"Error escribiendo {device}: {response}"
            )

        return True

    def read_register(self, device):

        self._validate_device(device)

        if self.mode == "MOCK":
            return self.mock_registers[device]

        address = self.REGISTERS[device]

        response = self.client.read_holding_registers(
            address=address,
            count=1,
            slave=self.slave_id
        )

        if response is None or response.isError():
            raise IOError(
                f"Error leyendo {device}: {response}"
            )

        return response.registers[0]

    def send_vehicle_counts(self, vehicles_a, vehicles_b):

        self.write_register("D100", vehicles_a)
        self.write_register("D101", vehicles_b)

    def send_green_times(self, time_a, time_b):

        self.write_register("D103", time_a)
        self.write_register("D104", time_b)

    def read_traffic_state(self):

        return self.read_register("D102")

    def send_heartbeat(self, value):

        self.write_register("D105", value)

    def read_all_registers(self):

        if self.mode == "MOCK":
            return self.mock_registers.copy()

        response = self.client.read_holding_registers(
            address=self.REGISTERS["D100"],
            count=6,
            slave=self.slave_id
        )

        if response is None or response.isError():
            raise IOError(
                f"Error leyendo registros: {response}"
            )

        names = ["D100", "D101", "D102",
                 "D103", "D104", "D105"]

        return dict(zip(names, response.registers))

    def close(self):

        if self.client is not None:
            self.client.close()
            self.client = None

        print("Comunicación PLC cerrada.")
