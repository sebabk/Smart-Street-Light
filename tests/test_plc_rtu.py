from plc_communication import PLCCommunication


def main():

    plc = None

    try:

        plc = PLCCommunication(
            mode="MODBUS_RTU",
            port="COM3",
            baudrate=9600,
            slave_id=1
        )

        print("\nLeyendo registros del PLC...\n")

        registers = plc.read_all_registers()

        for device, value in registers.items():
            print(f"{device}: {value}")

        print("\nLectura completada correctamente.")

    except Exception as error:

        print("\nERROR DE COMUNICACION:")
        print(error)

    finally:

        if plc is not None:
            plc.close()


if __name__ == "__main__":
    main()
