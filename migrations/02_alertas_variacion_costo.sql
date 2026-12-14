-- ============================================================================
-- Alertas y bloqueo por variación de costo (> 15%) en obras_publicas
-- ============================================================================
CREATE TABLE IF NOT EXISTS warehouse.alertas_variacion_costo (
    id_alerta BIGSERIAL PRIMARY KEY,
    esquema_origen TEXT NOT NULL,
    tabla_origen TEXT NOT NULL,
    referencia_registro TEXT,
    monto_base NUMERIC(14,2) NOT NULL,
    monto_propuesto NUMERIC(14,2) NOT NULL,
    variacion_pct NUMERIC(8,2) NOT NULL,
    estado_pago TEXT NOT NULL DEFAULT 'BLOQUEADO',
    motivo TEXT NOT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Función adaptada a warehouse.fact_obra_mensual:
--   monto base      -> NEW.presupuesto_total
--   monto propuesto -> NEW.costo_acumulado
CREATE OR REPLACE FUNCTION warehouse.fn_validar_variacion_costo_fact_mensual()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_umbral_pct NUMERIC := 15.00;
    v_variacion_pct NUMERIC;
    v_variacion_redondeada NUMERIC;
    v_ref TEXT;
BEGIN
    IF NEW.presupuesto_total IS NOT NULL AND NEW.presupuesto_total > 0 AND NEW.costo_acumulado IS NOT NULL THEN
        v_variacion_pct := ((NEW.costo_acumulado - NEW.presupuesto_total) / NEW.presupuesto_total) * 100.0;
        v_variacion_redondeada := round(v_variacion_pct, 2);

        IF abs(v_variacion_pct) > v_umbral_pct THEN
            v_ref := format('tiempo_key=%s, obra_key=%s', NEW.tiempo_key, NEW.obra_key);

            INSERT INTO warehouse.alertas_variacion_costo (
                esquema_origen,
                tabla_origen,
                referencia_registro,
                monto_base,
                monto_propuesto,
                variacion_pct,
                estado_pago,
                motivo
            ) VALUES (
                TG_TABLE_SCHEMA,
                TG_TABLE_NAME,
                v_ref,
                NEW.presupuesto_total,
                NEW.costo_acumulado,
                v_variacion_redondeada,
                'BLOQUEADO',
                format('Variacion de %s%% supera el umbral de %s%%', v_variacion_redondeada, v_umbral_pct)
            );

            RAISE EXCEPTION 'Pago bloqueado: la variacion de costo (%s%%) excede el limite permitido (%s%%).',
                v_variacion_redondeada, v_umbral_pct;
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validar_variacion_costo ON warehouse.fact_obra_mensual;
CREATE TRIGGER trg_validar_variacion_costo
BEFORE INSERT OR UPDATE ON warehouse.fact_obra_mensual
FOR EACH ROW
EXECUTE FUNCTION warehouse.fn_validar_variacion_costo_fact_mensual();