-- /home/rom/etl_idi/sql/ddl/create_dim_fecha.sql
CREATE TABLE IF NOT EXISTS dw.dim_fecha (
    FechaKey BIGINT PRIMARY KEY,
    Fecha DATE NOT NULL,
    FechaNatural VARCHAR NOT NULL UNIQUE,
    Anio BIGINT NOT NULL,
    Mes BIGINT NOT NULL,
    Dia BIGINT NOT NULL,
    AnioMes VARCHAR NOT NULL
);