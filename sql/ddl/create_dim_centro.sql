-- /home/rom/etl_idi/sql/ddl/create_dim_centro.sql
CREATE TABLE IF NOT EXISTS dw.dim_centro (
    CentroKey BIGINT PRIMARY KEY,
    CentroTerritorial VARCHAR NOT NULL UNIQUE
);