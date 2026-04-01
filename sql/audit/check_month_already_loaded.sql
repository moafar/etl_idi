SELECT COUNT(*) AS existing_rows
FROM dw.fact_demanda fd
JOIN dw.dim_fecha df ON fd.FechaKey = df.FechaKey
WHERE df.AnioMes = ?;
