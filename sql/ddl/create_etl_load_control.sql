-- /home/rom/etl_idi/sql/ddl/create_etl_load_control.sql
CREATE TABLE IF NOT EXISTS dw.etl_load_control (
    ProcessName VARCHAR NOT NULL,
    AnioMes VARCHAR NOT NULL,
    SourceFileHash VARCHAR NOT NULL,
    InputFile VARCHAR NOT NULL,
    SheetName VARCHAR NOT NULL,
    RunId VARCHAR NOT NULL,
    LoadTimestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    LoadStatus VARCHAR NOT NULL
);