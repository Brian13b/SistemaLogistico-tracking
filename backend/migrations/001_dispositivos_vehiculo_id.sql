-- Cambio aditivo en la base de TRACKING. No borra ni modifica datos.
-- Aplicar una sola vez, antes de desplegar esta versión.
ALTER TABLE dispositivos ADD COLUMN IF NOT EXISTS vehiculo_id INTEGER;
CREATE INDEX IF NOT EXISTS ix_dispositivos_vehiculo_id ON dispositivos (vehiculo_id);
CREATE INDEX IF NOT EXISTS ix_ubicaciones_dispositivo_tiempo ON ubicaciones (dispositivo_id, marca_tiempo DESC);
ALTER TABLE vehiculos ALTER COLUMN dispositivo_id DROP NOT NULL;
