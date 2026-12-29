"""Simulador de rastreadores GT06 (datos SIMULADOS, no reemplaza una prueba con hardware).

    python tracker_sim.py                      # un equipo contra localhost:5023
    python tracker_sim.py --imei 358000000000002 --imei 358000000000010
    python tracker_sim.py --host mi-app.fly.dev --port 5023

Cada IMEI debe estar registrado en la API de tracking; si no, las posiciones se rechazan.
"""
import argparse
import math
import socket
import struct
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tracker_server"))
from app.protocol import GT06ProtocolParser as P  # noqa: E402

RUTA = [(-32.716774, -60.727609), (-31.466840, -64.101087)]   # Santa Fe -> Córdoba


def trama_login(imei, serial):
    return P.build_frame(0x01, bytes.fromhex(imei.zfill(16)), serial)


def trama_posicion(lat, lng, velocidad, rumbo, serial):
    ahora = datetime.now(timezone.utc)
    estado = (rumbo & 0x03FF) | 0x1000 | (0x0400 if lat > 0 else 0) | (0x0800 if lng < 0 else 0)
    contenido = bytes([ahora.year - 2000, ahora.month, ahora.day, ahora.hour, ahora.minute, ahora.second, 0xC8])
    contenido += struct.pack(">II", round(abs(lat) * 1_800_000), round(abs(lng) * 1_800_000))
    contenido += bytes([velocidad]) + struct.pack(">H", estado) + bytes(8)
    return P.build_frame(0x22, contenido, serial)


def simular(imei, desfase, args):
    (lat0, lng0), (lat1, lng1) = RUTA
    rumbo = int(math.degrees(math.atan2(lng1 - lng0, lat1 - lat0))) % 360
    with socket.create_connection((args.host, args.port), timeout=10) as s:
        s.sendall(trama_login(imei, 1))
        if not s.recv(64):
            print(f"{imei}: el servidor rechazó el login")
            return
        print(f"{imei}: conectado")
        for paso in range(args.pasos):
            avance = (desfase + paso / max(args.pasos, 1)) % 1
            lat, lng = lat0 + (lat1 - lat0) * avance, lng0 + (lng1 - lng0) * avance
            s.sendall(trama_posicion(lat, lng, 80, rumbo, paso + 2))
            print(f"{imei}: {lat:.5f}, {lng:.5f}")
            time.sleep(args.intervalo)


def main():
    a = argparse.ArgumentParser(description="Simulador GT06")
    a.add_argument("--host", default="127.0.0.1")
    a.add_argument("--port", type=int, default=5023)
    a.add_argument("--imei", action="append")
    a.add_argument("--pasos", type=int, default=60)
    a.add_argument("--intervalo", type=float, default=10)
    args = a.parse_args()
    imeis = args.imei or ["358000000000002"]
    hilos = [threading.Thread(target=simular, args=(i, n / len(imeis), args)) for n, i in enumerate(imeis)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()


if __name__ == "__main__":
    main()
