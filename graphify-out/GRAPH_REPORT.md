# Graph Report - fichas-lumos  (2026-12-21)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 533 nodes · 1143 edges · 18 communities
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 28 edges (avg confidence: 0.84)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5a20fc67`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 12
- Community 13
- Community 14
- Community 15
- Community 16
- Community 17

## God Nodes (most connected - your core abstractions)
1. `resumen_estudio()` - 26 edges
2. `main()` - 25 edges
3. `normalizar_estudio()` - 23 edges
4. `Handler` - 21 edges
5. `_post()` - 14 edges
6. `leer_datos()` - 13 edges
7. `with` - 13 edges
8. `guardar_drive_config()` - 12 edges
9. `leer_drive_config()` - 11 edges
10. `guardar_datos()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `entorno()` --indirect_call--> `main()`  [INFERRED]
  python/tests/test_v19_concurrencia.py → python/main.py
- `entorno()` --indirect_call--> `main()`  [INFERRED]
  python/tests/test_editar_cliente.py → python/main.py
- `entorno()` --indirect_call--> `main()`  [INFERRED]
  python/tests/test_v19_actualizar_app.py → python/main.py
- `entorno()` --indirect_call--> `main()`  [INFERRED]
  python/tests/test_v19_pendiente.py → python/main.py
- `entorno()` --indirect_call--> `main()`  [INFERRED]
  python/tests/test_v19_version_remota.py → python/main.py

## Import Cycles
- None detected.

## Communities (18 total, 0 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.05
Nodes (42): synthetic_seed_for_tests(), post(), test_error_de_foto_devuelve_400_y_limpia_archivos(), test_error_de_plano_devuelve_400_y_limpia_archivos(), test_quitar_plano_conserva_los_otros_y_acepta_metadata_legacy(), _cabeceras(), _servidor(), test_api_version_lleva_cache_control_no_store() (+34 more)

### Community 1 - "Community 1"
Cohesion: 0.09
Nodes (42): aplicar_meta(), archivo_valido(), crear_respaldo(), datos_activos_path(), estado(), extraer_drive_id(), guardar_datos(), guardar_drive_id() (+34 more)

### Community 2 - "Community 2"
Cohesion: 0.08
Nodes (31): _extraer_apk_del_zip(), main(), Servidor, entorno(), servidor(), entorno(), entorno(), _get() (+23 more)

### Community 3 - "Community 3"
Cohesion: 0.06
Nodes (34): default, description, required, android_run_id, recovery_run_id, jobs, preparar, name (+26 more)

### Community 4 - "Community 4"
Cohesion: 0.06
Nodes (31): runs-on, steps, timeout-minutes, DRIVE_FILE_ID, publish_analysis, jobs, analizar-apk, name (+23 more)

### Community 5 - "Community 5"
Cohesion: 0.06
Nodes (31): jobs, sync-and-build, name, on, push, workflow_dispatch, permissions, actions (+23 more)

### Community 6 - "Community 6"
Cohesion: 0.07
Nodes (29): publish_results, jobs, recuperar, name, on, push, workflow_dispatch, permissions (+21 more)

### Community 7 - "Community 7"
Cohesion: 0.15
Nodes (23): _contexto_ssl(), _descargar(), descargar_archivo(), _descargar_bloques(), descargar_json(), _opener_con_respuesta(), _opener_que_falla(), test_contexto_ssl_carga_bundle() (+15 more)

### Community 8 - "Community 8"
Cohesion: 0.08
Nodes (7): _get(), _post(), test_editar_estudio_invalido_400(), test_editar_estudio_ok_y_persiste(), test_editar_estudio_sin_romper_otros_campos(), test_editar_estudio_vacio_lo_guarda_vacio(), test_validar_datos_rechaza_estudio_invalido()

### Community 9 - "Community 9"
Cohesion: 0.16
Nodes (7): test_javascript_extraido_pasa_node_check(), iniciar_servidor(), request(), test_import_export_roundtrip_and_confirmation(), test_invalid_and_duplicate_import_do_not_mutate(), test_pending_sync_blocks_import(), main()

### Community 10 - "Community 10"
Cohesion: 0.16
Nodes (17): entorno(), _get(), _post(), _ScriptFalso, _servidor_script(), test_drive_config_no_devuelve_la_clave(), test_editar_campo_desconocido(), test_editar_estado_invalido() (+9 more)

### Community 11 - "Community 11"
Cohesion: 0.10
Nodes (21): resumen_estudio(), test_resumen_caso_ideal_sin_respaldo_en_ninguno(), test_resumen_dos_escenarios_energia_y_bateria(), test_resumen_energia_por_equipo(), test_resumen_equipo_con_respaldo_no_simultaneo_suma_energia_no_potencia(), test_resumen_equipo_simultaneo_sin_respaldo_no_suma_nada(), test_resumen_equipo_sin_respaldo_no_suma(), test_resumen_kwh_recibo() (+13 more)

### Community 12 - "Community 12"
Cohesion: 0.25
Nodes (15): entorno(), _get(), _hacer_servidor(), _post(), _servir_manifiesto(), _servir_zip(), test_con_nueva_prepara_apk(), test_con_pendiente_409_sin_descargar() (+7 more)

### Community 13 - "Community 13"
Cohesion: 0.23
Nodes (15): _configurar_relay(), entorno(), _get(), _marcar_pendiente_con_relay_caido(), _post(), RelayFalso, test_actualizar_limpia_pendiente(), test_editar_con_relay_ok_limpia_pendiente() (+7 more)

### Community 14 - "Community 14"
Cohesion: 0.12
Nodes (17): normalizar_estudio(), test_normalizar_estudio_convierte_numeros_como_texto(), test_normalizar_estudio_descarta_claves_desconocidas(), test_normalizar_estudio_paneles_personalizados(), test_normalizar_estudio_paneles_por_defecto(), test_normalizar_estudio_paneles_rechaza_fuera_de_rango(), test_normalizar_estudio_rechaza_equipo_sin_nombre(), test_normalizar_estudio_rechaza_equipos_no_lista() (+9 more)

### Community 15 - "Community 15"
Cohesion: 0.24
Nodes (9): entorno(), _get(), ManifiestoFalso, _servir_manifiesto(), test_hay_nueva_cuando_remota_mayor(), test_manifiesto_inaccesible(), test_manifiesto_sin_version(), test_misma_version_no_hay_nueva() (+1 more)

### Community 16 - "Community 16"
Cohesion: 0.39
Nodes (10): guardar_drive_config(), entorno(), _get(), _post(), test_get_drive_config_devuelve_file_id(), test_post_drive_config_extrae_file_id_de_enlace(), test_post_drive_config_file_id_basura_rechaza(), test_post_drive_config_guarda_file_id_pelado() (+2 more)

### Community 17 - "Community 17"
Cohesion: 0.24
Nodes (9): _booleano(), cantidad_paneles(), dinero_a_kwh(), energia_equipo(), energia_panel_dia(), _numero(), validar_estudio(), test_dinero_negativo_rechazado() (+1 more)

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Are the 22 inferred relationships involving `main()` (e.g. with `entorno()` and `servidor()`) actually correct?**
  _`main()` has 22 INFERRED edges - model-reasoned connections that need verification._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.05405405405405406 - nodes in this community are weakly interconnected._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.0937766410912191 - nodes in this community are weakly interconnected._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.08084163898117387 - nodes in this community are weakly interconnected._
- **Should `Community 3` be split into smaller, more focused modules?**
  _Cohesion score 0.05714285714285714 - nodes in this community are weakly interconnected._
- **Should `Community 4` be split into smaller, more focused modules?**
  _Cohesion score 0.0625 - nodes in this community are weakly interconnected._
- **Should `Community 5` be split into smaller, more focused modules?**
  _Cohesion score 0.0625 - nodes in this community are weakly interconnected._