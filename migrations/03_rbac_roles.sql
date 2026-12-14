-- ============================================================================
-- Roles y permisos (RBAC) adaptados a obras_publicas (public + warehouse)
-- ============================================================================
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rol_operador_obras') THEN
        CREATE ROLE rol_operador_obras NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rol_auditor_dwh') THEN
        CREATE ROLE rol_auditor_dwh NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rol_analista_olap') THEN
        CREATE ROLE rol_analista_olap NOLOGIN;
    END IF;
END
$$;

-- Esquema public: revocar acceso público y otorgar USAGE a los roles
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO rol_operador_obras, rol_auditor_dwh, rol_analista_olap;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;

-- Operador de obras: lectura/escritura en tablas financieras de public y
-- seguimiento mensual en warehouse.fact_obra_mensual
GRANT SELECT, INSERT, UPDATE ON public.presupuesto_obra, public.costos TO rol_operador_obras;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO rol_operador_obras;

-- Esquema warehouse: acceso para auditoría y análisis OLAP
GRANT USAGE ON SCHEMA warehouse TO rol_operador_obras, rol_auditor_dwh, rol_analista_olap;
GRANT SELECT, INSERT, UPDATE ON warehouse.fact_obra_mensual TO rol_operador_obras;

GRANT SELECT ON warehouse.bitacora_movimientos_financieros, warehouse.alertas_variacion_costo TO rol_auditor_dwh;
GRANT SELECT ON ALL TABLES IN SCHEMA warehouse TO rol_analista_olap;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO rol_analista_olap;

-- Proteger bitácora y alertas: sin modificación/borrado para roles operativos o analíticos
REVOKE INSERT, UPDATE, DELETE ON warehouse.bitacora_movimientos_financieros, warehouse.alertas_variacion_costo
FROM rol_operador_obras, rol_analista_olap;
REVOKE UPDATE, DELETE ON warehouse.bitacora_movimientos_financieros, warehouse.alertas_variacion_costo
FROM rol_auditor_dwh;