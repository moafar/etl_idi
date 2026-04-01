-- /home/rom/etl_idi/sql/ddl/create_dim_solicitant.sql
CREATE TABLE IF NOT EXISTS dw.dim_solicitant (
    SolicitantKey BIGINT PRIMARY KEY,
    UPSolicitantCorregida VARCHAR NOT NULL UNIQUE,
    UPSolicitantEntitatCorregida VARCHAR NOT NULL,
    ResumSolicitant VARCHAR NOT NULL
);