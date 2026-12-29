"""Protocolo GT06 (binario): armado de tramas, CRC y decodificación."""
import struct
import logging
from datetime import datetime, timezone

logger = logging.getLogger("ProtocolParser")

INICIO_CORTO = b"\x78\x78"   # longitud de 1 byte
INICIO_LARGO = b"\x79\x79"   # longitud de 2 bytes
FIN = b"\r\n"
MAXIMO_TRAMA = 4096


class GT06ProtocolParser:

    @staticmethod
    def calculate_crc(data: bytes) -> bytes:
        """CRC-ITU (X.25): polinomio reflejado 0x8408, inicial y XOR final 0xFFFF."""
        crc = 0xFFFF
        for byte in data:
            crc ^= byte
            for _ in range(8):
                crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
        return struct.pack(">H", crc ^ 0xFFFF)

    @staticmethod
    def extract_frames(buffer: bytearray) -> list:
        """Saca del buffer las tramas completas; TCP puede partirlas o juntarlas."""
        tramas = []
        while True:
            posiciones = [p for p in (buffer.find(INICIO_CORTO), buffer.find(INICIO_LARGO)) if p >= 0]
            if not posiciones:
                # Conserva el último byte por si es la mitad de un inicio
                del buffer[:-1]
                return tramas
            del buffer[:min(posiciones)]

            largo = bytes(buffer[:2]) == INICIO_LARGO
            cabecera = 4 if largo else 3
            if len(buffer) < cabecera:
                return tramas
            longitud = struct.unpack(">H", buffer[2:4])[0] if largo else buffer[2]
            total = cabecera + longitud + 2
            if total > MAXIMO_TRAMA or longitud < 5:
                del buffer[:2]
                continue
            if len(buffer) < total:
                return tramas

            trama = bytes(buffer[:total])
            if trama[-2:] != FIN or GT06ProtocolParser.calculate_crc(trama[2:-4]) != trama[-4:-2]:
                logger.warning(f"Trama descartada (CRC o fin inválido): {trama.hex()}")
                del buffer[:2]
                continue
            tramas.append(trama)
            del buffer[:total]

    @staticmethod
    def parse_login(data: bytes) -> dict:
        if len(data) < 18:
            raise ValueError("Paquete login muy corto")
        # 8 bytes en BCD: el IMEI de 15 dígitos llega con un 0 delante
        device_id = data[4:12].hex()
        if len(device_id) == 16 and device_id.startswith("0"):
            device_id = device_id[1:]
        return {"type": "login", "device_id": device_id}

    @staticmethod
    def parse_gps(data: bytes) -> dict:
        """Posición (protocolos 0x12 y 0x22). Devuelve None si el equipo aún no fijó posición."""
        if len(data) < 28:
            raise ValueError(f"Paquete GPS muy corto ({len(data)} bytes)")
        momento = datetime(2000 + data[4], data[5], data[6], data[7], data[8], data[9], tzinfo=timezone.utc)
        raw_lat, raw_lng = struct.unpack(">II", data[11:19])
        speed = data[19]
        estado = struct.unpack(">H", data[20:22])[0]

        if not estado & 0x1000:           # bit 12: posición GPS válida
            return None
        lat = raw_lat / 1_800_000         # 1/500 de segundo de arco
        lng = raw_lng / 1_800_000
        if not estado & 0x0400:           # bit 10: 1 = norte
            lat = -lat
        if estado & 0x0800:               # bit 11: 1 = oeste
            lng = -lng
        if abs(lat) > 90 or abs(lng) > 180:
            raise ValueError(f"Coordenadas fuera de rango: {lat}, {lng}")

        return {
            "lat": round(lat, 6),
            "lng": round(lng, 6),
            "speed": speed,
            "course": estado & 0x03FF,
            "timestamp": momento.isoformat(),
        }

    @staticmethod
    def build_frame(protocol: int, content: bytes, serial: int) -> bytes:
        cuerpo = bytes([len(content) + 5, protocol]) + content + struct.pack(">H", serial)
        return INICIO_CORTO + cuerpo + GT06ProtocolParser.calculate_crc(cuerpo) + FIN

    @staticmethod
    def create_ack(serial_number: int, protocol: int = 0x01) -> bytes:
        """Confirmación: repite el número de protocolo y de serie recibidos."""
        return GT06ProtocolParser.build_frame(protocol, b"", serial_number)
