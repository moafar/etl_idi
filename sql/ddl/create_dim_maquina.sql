-- /home/rom/etl_idi/sql/ddl/create_dim_maquina.sql
CREATE TABLE IF NOT EXISTS dw.dim_maquina (
    MaquinaKey BIGINT PRIMARY KEY,
    MaquinaPrestacioCodi VARCHAR NOT NULL UNIQUE,
    MaquinaDescripcio VARCHAR NOT NULL
);