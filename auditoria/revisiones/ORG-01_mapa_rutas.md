# ORG-01 · Mapa de rutas anteriores al traslado de las auditorías

*2026-12-21. Las auditorías que estaban en la raíz pasaron a `auditoria/` sin borrar ningún archivo. Los registros históricos (reportes, manifiestos, `docs/gestion/TABLERO.md`, `CHANGELOG.md`, `DECISIONS.md` y las filas antiguas de `REGISTRO_CAMBIOS_ESPEC.md`) conservan las rutas antiguas; esta tabla las traduce. El mapa de la reorganización anterior es [`T-54_mapa_rutas.md`](T-54_mapa_rutas.md).*

| Ruta anterior | Ruta actual |
|---|---|
| `AUDITORIA_CIERRE_ANTIGRAVITY/` | `auditoria/cierre_antigravity/` |
| `DUET_AUDITORIA_INTEGRAL/` | `auditoria/integral_duet/` |
| `AUDITORIA_EXTERNA_CLAUDE.md` | `auditoria/AUDITORIA_EXTERNA_CLAUDE.md` |

Sin cambios de lugar: `sim_core/`, `web/`, `tests/`, `scripts/`, `docs/`, `material/` y el resto de `auditoria/`. `AUDITORIA_ANTIGRAVITY/`, citada en algunos documentos, siempre fue externa al repositorio.

## Archivos trasladados con un cambio de contenido

Solo cinco, y solo por la ruta. Su huella ya no coincide con la de `cierre_antigravity/manifiestos/manifiesto_cierre_sha256.json`; la versión original está en la etiqueta `v1.0.0-ag1`.

- `cierre_antigravity/pruebas_independientes/test_ind_*.py` (4): la raíz del repositorio pasa de `parents[2]` a `parents[3]`.
- `AUDITORIA_EXTERNA_CLAUDE.md`: destino de dos enlaces.

Ocho JSON y TXT de `cierre_antigravity/` ya diferían de ese manifiesto antes del traslado.
