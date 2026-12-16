# GMAT-MCP-with-claude---PEI-2-GRUPO-4

Integrador Gragg-Bulirsch-Stoer (GBS) propio, metido en **GMAT R2026a** como plugin de C++ (`libGBS.dll`) y aplicado a órbitas Molniya. Incluye un servidor MCP para manejar GMAT desde Claude Code y una interfaz web 3D. PEI2 · Grupo 4.

Todo el trabajo está en [`trabajoAM2/`](trabajoAM2/). Empieza por [`trabajoAM2/LEEME.md`](trabajoAM2/LEEME.md), que explica la instalación, la organización de carpetas y cómo lanzar los estudios.

| Carpeta | Qué es |
|---|---|
| `trabajoAM2/integradores/` | El GBS en Python, la paralelización y los estudios que comparan integradores |
| `trabajoAM2/datos_orbitas/` | Estudios de la órbita Molniya y la aplicación sobre Madrid |
| `trabajoAM2/conexion_gmat/` | Paquete de Python que habla con GMAT |
| `trabajoAM2/servidor_mcp/` | Servidor MCP (se arranca con el `.mcp.json` de esta carpeta) |
| `trabajoAM2/plugin/` | El GBS en C++ y la DLL compilada |
| `trabajoAM2/gui/` | Escenas para la GUI de GMAT e interfaz web 3D |
| `trabajoAM2/docs/` | Memoria, guías, mapa del código y cambios |

Los casos completos de `resultados/` no se suben (se regeneran ejecutando cada estudio); sí se suben los resúmenes y los datos que lee la interfaz.
