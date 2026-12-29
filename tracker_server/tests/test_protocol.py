import struct

from app.protocol import GT06ProtocolParser as P


def posicion(lat, lng, serial=2, valido=True):
    estado = 90
    estado |= 0x1000 if valido else 0
    estado |= 0x0400 if lat > 0 else 0
    estado |= 0x0800 if lng < 0 else 0
    contenido = bytes([26, 12, 29, 14, 30, 0, 0xC8])
    contenido += struct.pack(">II", round(abs(lat) * 1_800_000), round(abs(lng) * 1_800_000))
    contenido += bytes([60]) + struct.pack(">H", estado) + bytes(8)
    return P.build_frame(0x22, contenido, serial)


def test_ack_de_login_coincide_con_el_ejemplo_del_protocolo():
    assert P.create_ack(1).hex() == "787805010001d9dc0d0a"


def test_hemisferio_sur_y_oeste():
    dato = P.parse_gps(posicion(-32.716774, -60.727609))
    assert (dato["lat"], dato["lng"]) == (-32.716774, -60.727609)
    assert dato["course"] == 90 and dato["speed"] == 60
    assert dato["timestamp"].endswith("+00:00")


def test_sin_posicion_valida():
    assert P.parse_gps(posicion(-32.7, -60.7, valido=False)) is None


def test_tramas_partidas_juntas_y_con_basura():
    a, b = posicion(-31, -61, 3), posicion(-30, -62, 4)
    buffer = bytearray(b"basura" + a[:10])
    assert P.extract_frames(buffer) == []
    buffer.extend(a[10:] + b)
    assert P.extract_frames(buffer) == [a, b]
    assert not buffer or len(buffer) <= 1


def test_crc_invalido_se_descarta():
    mala = bytearray(posicion(-31, -61))
    mala[12] ^= 0xFF
    assert P.extract_frames(mala) == []


def test_imei_de_15_digitos():
    trama = P.build_frame(0x01, bytes.fromhex("0358000000000002"), 1)
    assert P.parse_login(trama)["device_id"] == "358000000000002"
