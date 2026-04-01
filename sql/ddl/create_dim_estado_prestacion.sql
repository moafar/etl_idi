-- /home/rom/etl_idi/sql/ddl/create_dim_estado_prestacion.sql
CREATE TABLE IF NOT EXISTS dw.dim_estado_prestacion (
    EstadoPrestacionKey BIGINT PRIMARY KEY,
    PrestacioEstatCodi VARCHAR NOT NULL UNIQUE
);