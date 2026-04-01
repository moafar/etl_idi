sequenceDiagram
    autonumber

    actor Usuario
    participant CLI as CLI (`etl_idi.cli.main`)
    participant Pipeline as `run_actividad_mensual`
    participant Settings as `config.settings`
    participant XLSX as `io.xlsx_reader`
    participant Transform as `transforms.actividad_work`
    participant Period as `validation.period_checks`
    participant Fingerprint as `io.file_fingerprint`
    participant Guards as `monthly_load_guard_service`
    participant DuckDB as DuckDB
    participant DimFecha as `dimensions.dim_fecha`
    participant UpsertDim as `repositories.dimension_repository`
    participant SharedLoad as `_load_shared_dimension`
    participant DimMaquina as `dimensions.dim_maquina`
    participant DimPaciente as `dimensions.dim_paciente`
    participant Fact as `facts.fact_actividad`
    participant Persist as `services.persistence_service`
    participant FactRepo as `repositories.fact_repository`
    participant LoadCtrl as `repositories.load_control_repository`

    Usuario->>CLI: Ejecuta `actividad-mensual <input_file> --sheet-name ...`
    CLI->>Settings: `load_settings()`
    Settings-->>CLI: Configuración del proyecto y del flujo
    CLI->>CLI: `setup_logging(process_name)`
    CLI->>Pipeline: `run_actividad_mensual(input_file, sheet_name, run_id)`

    Pipeline->>Settings: `load_settings()`
    Settings-->>Pipeline: Settings resueltos
    Pipeline->>Pipeline: Validación de argumentos y ruta de entrada

    Pipeline->>XLSX: `read_xlsx(input_file, sheet_name, header=1)`
    XLSX-->>Pipeline: `df_raw`
    Pipeline->>Pipeline: Elimina `Unnamed: 0` si existe

    Pipeline->>Transform: `build_df_work(df_raw, mapping_path)`
    Transform-->>Pipeline: `df_work`

    Pipeline->>Period: `derive_single_anio_mes_from_df_work(df_work)`
    Period-->>Pipeline: `anio_mes`
    Pipeline->>Fingerprint: `sha256_file(input_path)`
    Fingerprint-->>Pipeline: `source_hash`

    Pipeline->>DuckDB: Abre conexión
    Pipeline->>DuckDB: Comprobar mes en `fact_actividad`
    DuckDB-->>Pipeline: `month_already_loaded`
    Pipeline->>DuckDB: Comprobar hash en `etl_load_control`
    DuckDB-->>Pipeline: `file_already_loaded`
    Pipeline->>Guards: `assert_month_not_loaded(...)`
    Pipeline->>Guards: `assert_file_not_loaded(...)`
    Guards-->>Pipeline: Guardas superadas
    Pipeline->>DuckDB: Cierra conexión

    Pipeline->>DimFecha: `build_dim_fecha(df_work)`
    DimFecha-->>Pipeline: `dim_fecha_incoming`
    Pipeline->>DuckDB: Abre conexión
    Pipeline->>UpsertDim: Upsert `dim_fecha`
    UpsertDim->>DuckDB: Inserta nuevos miembros por clave natural
    DuckDB-->>UpsertDim: Upsert aplicado
    UpsertDim-->>Pipeline: OK
    Pipeline->>DuckDB: Cierra conexión

    Pipeline->>Pipeline: Construye payload de `dim_prestacion`
    Pipeline->>DuckDB: Abre conexión
    Pipeline->>UpsertDim: Upsert `dim_prestacion`
    UpsertDim->>DuckDB: Inserta nuevas prestaciones
    DuckDB-->>UpsertDim: Upsert aplicado
    UpsertDim-->>Pipeline: OK
    Pipeline->>DuckDB: Cierra conexión

    Pipeline->>Pipeline: Construye payload de `dim_solicitant`
    Pipeline->>DuckDB: Abre conexión
    Pipeline->>UpsertDim: Upsert `dim_solicitant`
    UpsertDim->>DuckDB: Inserta nuevos solicitantes
    DuckDB-->>UpsertDim: Upsert aplicado
    UpsertDim-->>Pipeline: OK
    Pipeline->>DuckDB: Cierra conexión

    Pipeline->>DuckDB: Abre conexión
    Pipeline->>SharedLoad: Carga `dim_fecha`
    SharedLoad->>DuckDB: `SELECT * FROM dw.dim_fecha`
    DuckDB-->>SharedLoad: DataFrame persistido
    SharedLoad-->>Pipeline: `dim_fecha`

    Pipeline->>SharedLoad: Carga `dim_centro`
    SharedLoad->>DuckDB: `SELECT * FROM dw.dim_centro`
    DuckDB-->>SharedLoad: DataFrame persistido
    SharedLoad-->>Pipeline: `dim_centro`

    Pipeline->>SharedLoad: Carga `dim_prestacion`
    SharedLoad->>DuckDB: `SELECT * FROM dw.dim_prestacion`
    DuckDB-->>SharedLoad: DataFrame persistido
    SharedLoad-->>Pipeline: `dim_prestacion`

    Pipeline->>SharedLoad: Carga `dim_solicitant`
    SharedLoad->>DuckDB: `SELECT * FROM dw.dim_solicitant`
    DuckDB-->>SharedLoad: DataFrame persistido
    SharedLoad-->>Pipeline: `dim_solicitant`
    Pipeline->>DuckDB: Cierra conexión

    Pipeline->>DimMaquina: `build_dim_maquina(df_work)`
    DimMaquina-->>Pipeline: `dim_maquina`
    Note over DimMaquina,Pipeline: Si falta máquina, se usa el miembro técnico `__SIN_MAQUINA__`

    Pipeline->>DimPaciente: `build_dim_paciente(df_work)`
    DimPaciente-->>Pipeline: `dim_paciente`

    Pipeline->>Fact: `build_fact_actividad(...)`
    Fact->>Fact: Normaliza máquina faltante a `__SIN_MAQUINA__`
    Fact->>Fact: Merge con `dim_fecha`
    Fact->>Fact: Merge con `dim_centro`
    Fact->>Fact: Merge con `dim_prestacion`
    Fact->>Fact: Merge con `dim_solicitant`
    Fact->>Fact: Merge con `dim_maquina`
    Fact->>Fact: Merge con `dim_paciente`
    Fact-->>Pipeline: `fact_actividad` pre-resuelta

    Pipeline->>DuckDB: Abre conexión
    Pipeline->>Persist: `persist_dataset_transactional(...)`
    Persist->>DuckDB: BEGIN TRANSACTION

    Persist->>UpsertDim: Upsert `dim_maquina`
    UpsertDim->>DuckDB: Inserta nuevas máquinas
    DuckDB-->>UpsertDim: OK

    Persist->>UpsertDim: Upsert `dim_paciente`
    UpsertDim->>DuckDB: Inserta nuevos pacientes
    DuckDB-->>UpsertDim: OK

    Persist->>FactRepo: `append_fact_rows_pre_resolved(...)`
    FactRepo->>DuckDB: INSERT en `fact_actividad`
    DuckDB-->>FactRepo: Filas insertadas

    Persist->>LoadCtrl: `insert_load_control_success(...)`
    LoadCtrl->>DuckDB: INSERT en `etl_load_control`
    DuckDB-->>LoadCtrl: Registro insertado

    Persist->>DuckDB: COMMIT
    Persist-->>Pipeline: Persistencia completada
    Pipeline->>DuckDB: Cierra conexión

    Pipeline-->>CLI: Fin del pipeline
    CLI-->>Usuario: Carga mensual completada