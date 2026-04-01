-- /home/rom/etl_idi/sql/ddl/create_dim_prestacion.sql
CREATE TABLE IF NOT EXISTS dw.dim_prestacion (
    PrestacionKey BIGINT PRIMARY KEY,
    PrestacioDescripcio VARCHAR NOT NULL,
    PrestacioNivell9Desc VARCHAR NOT NULL UNIQUE,
    PrestacioNivell1Desc VARCHAR
);