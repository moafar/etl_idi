-- /home/rom/etl_idi/sql/ddl/create_fact_actividad.sql
CREATE TABLE IF NOT EXISTS dw.fact_actividad (
    FechaKey BIGINT NOT NULL,
    HoraPrestacio VARCHAR NOT NULL,
    CentroKey BIGINT NOT NULL,
    SolicitantKey BIGINT NOT NULL,
    PrestacionKey BIGINT NOT NULL,
    MaquinaKey BIGINT NOT NULL,
    PacienteKey BIGINT NOT NULL,
    NumeroPrestacions BIGINT NOT NULL,
    PRIMARY KEY (
        FechaKey,
        HoraPrestacio,
        CentroKey,
        SolicitantKey,
        PrestacionKey,
        MaquinaKey,
        PacienteKey
    )
);