Para hacer una carga:

ACTIVIDAD
```bash
PYTHONPATH=src python -m etl_idi.cli.main actividad-mensual "/home/rom/etl_idi/data/raw/actividad/2025/activitat_actual_202501.xlsx" --sheet-name Activitat
PYTHONPATH=src python -m etl_idi.cli.main actividad-mensual "/home/rom/etl_idi/data/raw/actividad/2025/activitat_actual_202502.xlsx" --sheet-name Activitat
PYTHONPATH=src python -m etl_idi.cli.main actividad-mensual "/home/rom/etl_idi/data/raw/actividad/2026/activitat_actual_202601.xlsx" --sheet-name Activitat
PYTHONPATH=src python -m etl_idi.cli.main actividad-mensual "/home/rom/etl_idi/data/raw/actividad/2026/activitat_actual_202602.xlsx" --sheet-name Activitat
```

DEMANDA
```bash
PYTHONPATH=src python -m etl_idi.cli.main demanda-mensual /home/rom/etl_idi/data/raw/demanda/2026/demanda_detallada_202601.xlsx --sheet-name Demanda
PYTHONPATH=src python -m etl_idi.cli.main demanda-mensual /home/rom/etl_idi/data/raw/demanda/2026/demanda_detallada_202602.xlsx --sheet-name Demanda
```


Para inicializar la base de datos:

1. Backup de la base 
```bash
mkdir -p data/duckdb/backup
cp data/duckdb/*.duckdb data/duckdb/backup/
```

2. Borrar la base
```bash
rm -f data/duckdb/*.duckdb
```
y luego, para comprobar borrado:

```bash
ls -l data/duckdb
```
La respuesta debe ser: ```total 0```

3. Crear la base nuevamente:
```bash
PYTHONPATH=src python scripts/init_duckdb.py
```

y luego, para ver el tamaño de la base nueva

```bash
ls -l data/duckdb
```

La respuesta debe ser: ```total 268``` (o parecido, lo importante es que ya no es 0)

4. Comprobar
```bash
ls -lh data/duckdb
```
Respuesta esperada:

```bash
(.venv) rom@SCPCPO01:~/etl_idi$ ls -lh data/duckdb
total 268K
-rw-r--r-- 1 rom rom 268K Apr  2 11:57 etl_idi_dw.duckdb
```