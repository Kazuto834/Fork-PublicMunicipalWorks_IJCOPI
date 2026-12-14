-- ============================================================================
-- Bitácora de movimientos financieros / presupuestales en obras_publicas
-- ============================================================================
CREATE TABLE IF NOT EXISTS warehouse.bitacora_movimientos_financieros (
    id_bitacora BIGSERIAL PRIMARY KEY,
    esquema_afectado TEXT NOT NULL,
    tabla_afectada TEXT NOT NULL,
    operacion TEXT NOT NULL CHECK (operacion IN ('INSERT', 'UPDATE', 'DELETE')),
    registro_id TEXT,
    datos_anteriores JSONB,
    datos_nuevos JSONB,
    usuario_db TEXT NOT NULL DEFAULT current_user,
    fecha_evento TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION warehouse.fn_auditar_movimiento_financiero()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_registro_id TEXT;
BEGIN
    IF (TG_OP = 'INSERT') THEN
        v_registro_id := COALESCE(
            to_jsonb(NEW)->>'id_presupuesto',
            to_jsonb(NEW)->>'id_obra',
            to_jsonb(NEW)->>'obra_key',
            NEW.ctid::text
        );

        INSERT INTO warehouse.bitacora_movimientos_financieros (
            esquema_afectado, tabla_afectada, operacion, registro_id, datos_nuevos
        ) VALUES (
            TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP, v_registro_id, to_jsonb(NEW)
        );
        RETURN NEW;

    ELSIF (TG_OP = 'UPDATE') THEN
        v_registro_id := COALESCE(
            to_jsonb(NEW)->>'id_presupuesto',
            to_jsonb(NEW)->>'id_obra',
            to_jsonb(NEW)->>'obra_key',
            NEW.ctid::text
        );

        INSERT INTO warehouse.bitacora_movimientos_financieros (
            esquema_afectado, tabla_afectada, operacion, registro_id, datos_anteriores, datos_nuevos
        ) VALUES (
            TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP, v_registro_id, to_jsonb(OLD), to_jsonb(NEW)
        );
        RETURN NEW;

    ELSIF (TG_OP = 'DELETE') THEN
        v_registro_id := COALESCE(
            to_jsonb(OLD)->>'id_presupuesto',
            to_jsonb(OLD)->>'id_obra',
            to_jsonb(OLD)->>'obra_key',
            OLD.ctid::text
        );

        INSERT INTO warehouse.bitacora_movimientos_financieros (
            esquema_afectado, tabla_afectada, operacion, registro_id, datos_anteriores
        ) VALUES (
            TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP, v_registro_id, to_jsonb(OLD)
        );
        RETURN OLD;
    END IF;

    RETURN NULL;
END;
$$;

-- 1. Tabla transaccional de presupuesto en public
DROP TRIGGER IF EXISTS trg_auditar_movimiento_financiero ON public.presupuesto_obra;
CREATE TRIGGER trg_auditar_movimiento_financiero
AFTER INSERT OR UPDATE OR DELETE ON public.presupuesto_obra
FOR EACH ROW
EXECUTE FUNCTION warehouse.fn_auditar_movimiento_financiero();

-- 2. Tabla transaccional de costos en public
DROP TRIGGER IF EXISTS trg_auditar_movimiento_financiero ON public.costos;
CREATE TRIGGER trg_auditar_movimiento_financiero
AFTER INSERT OR UPDATE OR DELETE ON public.costos
FOR EACH ROW
EXECUTE FUNCTION warehouse.fn_auditar_movimiento_financiero();

-- 3. Tabla de hechos mensual en warehouse
DROP TRIGGER IF EXISTS trg_auditar_movimiento_financiero ON warehouse.fact_obra_mensual;
CREATE TRIGGER trg_auditar_movimiento_financiero
AFTER INSERT OR UPDATE OR DELETE ON warehouse.fact_obra_mensual
FOR EACH ROW
EXECUTE FUNCTION warehouse.fn_auditar_movimiento_financiero();