-- /home/rom/etl_idi/sql/ddl/create_fact_demanda.sql
CREATE TABLE IF NOT EXISTS dw.fact_demanda (
    FechaKey BIGINT NOT NULL,
    CentroKey BIGINT NOT NULL,
    PrestacionKey BIGINT NOT NULL,
    SolicitantKey BIGINT NOT NULL,
    EstadoPrestacionKey BIGINT NOT NULL,
    NumeroPrestacions BIGINT NOT NULL,
    PRIMARY KEY (
        FechaKey,
        CentroKey,
        PrestacionKey,
        SolicitantKey,
        EstadoPrestacionKey
    )
);