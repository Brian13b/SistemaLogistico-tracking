import asyncio
import logging
import struct
from datetime import datetime, timezone
from app.config import settings
from app.protocol import GT06ProtocolParser
from app.handlers import send_to_backend

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger("TrackerServer")

class GT06Server:
    def __init__(self):
        self.parser = GT06ProtocolParser()
        self.sessions = {}

    async def handle_client(self, reader, writer):
        peername = writer.get_extra_info('peername')
        logger.info(f"🟢 NUEVA CONEXIÓN: {peername}")
        buffer = bytearray()

        try:
            while True:
                try:
                    data = await asyncio.wait_for(reader.read(settings.BUFFER_SIZE), timeout=300.0)
                except asyncio.TimeoutError:
                    logger.warning(f"⏰ Timeout con {peername}")
                    break

                if not data:
                    logger.info(f"🔴 Desconectado: {peername}")
                    break

                buffer.extend(data)
                for trama in self.parser.extract_frames(buffer):
                    try:
                        if not await self.procesar(trama, writer):
                            return
                    except Exception as e:
                        logger.error(f"💥 Error procesando paquete: {str(e)}")

        except Exception as e:
            logger.error(f"Error general: {str(e)}")
        finally:
            self.sessions.pop(writer, None)
            writer.close()

    async def procesar(self, trama: bytes, writer) -> bool:
        """Procesa una trama válida. Devuelve False si hay que cerrar la conexión."""
        largo = trama[:2] == b'\x79\x79'
        protocol = trama[4] if largo else trama[3]
        serial = struct.unpack('>H', trama[-6:-4])[0]
        device_id = self.sessions.get(writer)

        if protocol == 0x01:
            device_id = self.parser.parse_login(trama)['device_id']
            permitidos = settings.allowed_devices
            if permitidos and device_id not in permitidos:
                logger.warning(f"⛔ Equipo no permitido: {device_id}")
                return False
            self.sessions[writer] = device_id
            logger.info(f"✅ Login OK | ID: {device_id}")
            await self.responder(writer, serial, protocol)
            return True

        if not device_id:
            logger.warning("⚠️ Datos recibidos sin login previo")
            return True

        if protocol in (0x12, 0x22):
            packet = self.parser.parse_gps(trama)
            if packet is None:
                logger.info(f"📡 Sin posición GPS todavía | ID: {device_id}")
                return True
            packet['device_id'] = device_id
            logger.info(f"📍 GPS | ID: {device_id} | Lat: {packet['lat']}, Lng: {packet['lng']}")
            await send_to_backend(packet)
        elif protocol == 0x13:
            logger.info(f"💓 Heartbeat | ID: {device_id}")
            await self.responder(writer, serial, protocol)
        elif protocol in (0x16, 0x26):
            logger.warning(f"🔔 ALARMA Recibida | ID: {device_id}")
            await self.responder(writer, serial, protocol)
        else:
            logger.info(f"Protocolo {protocol:#04x} sin tratamiento | ID: {device_id}")
        return True

    async def responder(self, writer, serial: int, protocol: int):
        writer.write(self.parser.create_ack(serial, protocol))
        await writer.drain()

    async def run(self):
        logger.info(f"🚀 Iniciando servidor TCP en {settings.TCP_HOST}:{settings.TCP_PORT}")
        server = await asyncio.start_server(
            self.handle_client,
            settings.TCP_HOST,
            settings.TCP_PORT
        )
        async with server:
            await server.serve_forever()

if __name__ == "__main__":
    server = GT06Server()
    try:
        asyncio.run(server.run())
    except KeyboardInterrupt:
        logger.info("🛑 Servidor detenido por usuario")
    except Exception as e:
        logger.error(f"💥 Fallo fatal del servidor: {str(e)}")