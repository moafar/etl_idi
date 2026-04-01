-- /home/rom/etl_idi/sql/ddl/create_dim_paciente.sql
CREATE TABLE IF NOT EXISTS dw.dim_paciente (
    PacienteKey BIGINT PRIMARY KEY,
    PacientNHC VARCHAR NOT NULL UNIQUE
);