# Saneamiento del historial local de la rama de consolidación (2026-12-08)

**Autorización.** El propietario autorizó por escrito reescribir **solo** el historial local de consolidación, que nunca se publicó. Quedaron fuera `main` y el historial remoto.

## Qué había

Tres archivos de salida de pruebas añadidos en DL-01 conservaban, en el historial, la ruta local completa del equipo, que incluye el nombre de usuario de Windows:

- `auditoria/final/linea_base/pytest.txt`;
- `auditoria/final/linea_base/npm_test.txt`;
- `auditoria/final/verificacion_final/vitest.txt`.

La punta ya estaba saneada, pero el historial de la rama los conservaba. Además, quedaban dos commits inalcanzables, pendientes de recolección, con rutas que se habían corregido antes de confirmar.

## Comprobaciones previas

| Comprobación | Resultado |
|---|---|
| ¿La rama está publicada? | No. El único ref remoto es `origin/main` (`5b66e52`), que es la base y no contiene la ruta. |
| `main`, `v1.0` y `baseline/pre-consolidacion-5b66e52` | Sin la ruta. No se reescribieron. |
| Otros refs | `refs/codex/turn-diffs/…` apunta a un árbol de Codex sin la ruta (0 apariciones) y se conserva. La rama fusionada `dl16-rediseno` y su worktree se eliminaron antes: su contenido está en la rama de consolidación (merge `--no-ff`). |
| Metadatos de autor | El nombre y el correo del autor son la identidad de git del propietario, la misma de los commits ya publicados en `main`. No se modificaron. |

## Procedimiento

1. **Respaldo recuperable**, antes de tocar nada: `git bundle --all`, verificado («The bundle records a complete history»), junto con la lista de refs anterior y posterior y el mapa de hashes.
   - Está en una carpeta local del perfil del usuario, fuera de OneDrive y del repositorio.
   - Sus permisos están restringidos al usuario, SYSTEM y Administradores.
   - **No se publica.** Contiene la ruta original a propósito, para poder recuperar el estado anterior.
2. **Prueba en seco** en un clon descartable con `git filter-repo --replace-text`, limitada a la rama y a `v1.0.0-rc.1`. La ruta se sustituye por `<raíz>` y el usuario por `<usuario-local>`.
3. **La misma reescritura en un clon de trabajo**, con estas verificaciones:
   - árbol de la punta idéntico (`git diff --quiet` = 0);
   - autores, fechas y asuntos idénticos;
   - la única diferencia es el commit `0c6d284`, que quedó vacío y se eliminó;
   - ningún objeto contiene el usuario.
4. **Traída al repositorio real** con `git fetch` y `git reset --soft`. El árbol de trabajo y el índice no cambiaron: `git status` fue igual antes y después.
5. **Limpieza:** `git reflog expire --expire=now --all` y `git gc --prune=now`.

## Resultado

| | Antes | Después |
|---|---|---|
| Punta de la rama | `b9356fc` | `974c8f1` (mismo árbol) |
| `v1.0.0-rc.1` | `7133654` | `b5ea9f0` |
| `main`, `v1.0`, `baseline/…` | sin cambios | sin cambios |
| Objetos con el nombre de usuario (todo el repositorio, incluidos los binarios) | 3 archivos en 14 commits, y 2 commits inalcanzables | **0** |
| `git log --all -G <usuario>` | — | 0 |

**Mapa de hashes:** `auditoria/final/mapa_hashes_saneamiento.txt`. Tiene 38 entradas: 37 commits reescritos y 1 eliminado. Está versionado porque solo contiene hashes.

- Los hashes citados en la documentación ya están traducidos (139 referencias en 11 archivos).
- Los `metadatos.json` de los resultados conservan el hash con que se generaron, porque solo `export.py` los escribe. El manifiesto los traduce con el mapa (`identidad.traducir_commit`, campo `commit_en_metadatos`).

## Fuera de alcance

Copias del proyecto sincronizadas por OneDrive fuera de este repositorio, como carpetas o ZIP de versiones anteriores y el respaldo de T-04. **El propietario debe revisarlas antes de compartirlas.**
