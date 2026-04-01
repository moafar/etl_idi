SELECT COUNT(*) AS existing_loads
FROM dw.etl_load_control
WHERE SourceFileHash = ?
  AND LoadStatus = 'SUCCESS';
