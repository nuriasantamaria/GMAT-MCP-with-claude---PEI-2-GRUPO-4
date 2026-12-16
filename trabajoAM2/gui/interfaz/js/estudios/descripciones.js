// Presentacion de cada estudio de resultados/: titulo, que muestra (texto del
// LEEME del proyecto) y que columnas de su resumen.csv se ensenan. Solo
// presentacion: los numeros salen tal cual del resumen.csv de cada estudio.
// Un estudio que no este aqui se ensena igual, con columnas por defecto.

export const ESTUDIOS = {
  e1_kepler: { titulo: "E1 · Kepler", que: "Error real frente a la solución exacta en dos cuerpos, 30 días (LEO, Molniya, SJ31).",
    columnas: ["orbita", "integrador", "accuracy", "evals", "err_max_km", "err_final_km", "t_integrador_s"] },
  e2_orden: { titulo: "E2 · Orden", que: "Con paso y fila fijos, el GBS de la DLL alcanza el orden 2k+2 (pendientes de la figura).",
    columnas: ["orbita", "fila", "H_s", "err_km", "evals"] },
  e3_trabajo_precision: { titulo: "E3 · Trabajo-precisión", que: "Error frente a evaluaciones de F para 5 integradores y 3 modelos, 10 días. Mide tiempos.",
    columnas: ["modelo", "integrador", "accuracy", "evals", "err_kepler_km", "err_ida_vuelta_km", "t_integrador_s", "referencia"] },
  e4_inclinacion_critica: { titulo: "E4 · Inclinación crítica", que: "Con J2 el perigeo se congela en 63,4349°: tasa medida frente a la teoría, 180 días.",
    columnas: ["inc", "wdot_medida", "wdot_teo", "Wdot_medida", "Wdot_teo", "ecc_variacion"] },
  e5_lunisolar: { titulo: "E5 · Sol y Luna", que: "J2 + Sol + Luna, 2 años: el perigeo sube o baja según el RAAN. GBS frente a PD78.",
    columnas: ["raan0", "integrador", "h_perigeo_min_km", "h_perigeo_final_km", "evals", "t_integrador_s"] },
  e6_barrido_sj31: { titulo: "E6 · Deriva del apogeo", que: "Deriva del apogeo sobre el suelo con J2, 25 días: SJ31 frente a Molniya.",
    columnas: ["orbita", "deriva_por_vuelta_deg", "periodo_dias", "dias_para_360", "lat_apogeo_media_deg", "altura_apogeo_media_km"] },
  e7_historia_paso: { titulo: "E7 · Historia del paso", que: "Cómo adapta el paso cada integrador a lo largo de la órbita, 2 días.",
    columnas: ["modelo", "integrador", "pasos", "H_min_s", "H_max_s", "H_perigeo_s", "H_apogeo_s", "evals"] },
  serie_paralelo_gmat: { titulo: "Serie/paralelo · estimado", que: "Cuánto ganaría el GBS calculando las filas en paralelo dentro de GMAT (cota superior, no medida).",
    columnas: ["orbita", "modelo", "accuracy", "fraccion_F", "acel_ideal", "acel_amdahl", "desperdicio"] },
  serie_paralelo_procesos: { titulo: "Serie/paralelo · medido", que: "El mismo lote con 1, 2 y 4 procesos de GMAT a la vez." },
  comparativa_completa: { titulo: "Comparativa (fase 4)", que: "La batería antigua de 100 casos sobre el paquete nuevo: equivalencia.",
    columnas: ["orbita", "modelo", "integrador", "accuracy", "evals", "err_ida_vuelta_km", "err_kepler_km", "t_integrador_s"] },
  aplicacion: { titulo: "Aplicación · Madrid", que: "Un año de servicio de la Molniya diseñada: GBS frente a PD78 (ventanas del ContactLocator).",
    columnas: ["variante", "evals", "t_integrador_s", "horas_dia_media", "dif_ventanas_mediana_s", "dif_ventanas_s", "dif_perigeo_km"] },
  prueba_humo: { titulo: "Prueba de humo", que: "Todas las misiones, modelos e integradores corren y escriben lo esperado.",
    columnas: ["mision", "modelo", "integrador", "estado", "evals", "filas", "finita"] },
};

export const ORDEN = ["e1_kepler", "e2_orden", "e3_trabajo_precision", "e4_inclinacion_critica", "e5_lunisolar",
  "e6_barrido_sj31", "e7_historia_paso", "serie_paralelo_gmat", "serie_paralelo_procesos", "comparativa_completa", "aplicacion", "prueba_humo"];

export const POR_DEFECTO = ["orbita", "modelo", "integrador", "accuracy", "estado", "evals", "t_integrador_s"];
export const OCULTOS = new Set(["mcp", "scripts"]);              // no son estudios
export const FILTROS = ["orbita", "modelo", "integrador", "accuracy"];

export const ETIQUETAS = {
  orbita: "Órbita", modelo: "Modelo", integrador: "Integrador", accuracy: "Tol.", evals: "Evals F", estado: "Estado",
  err_max_km: "Err. máx [km]", err_final_km: "Err. final [km]", t_integrador_s: "t integr. [s]", fila: "Fila k", H_s: "H [s]",
  err_km: "Error [km]", err_kepler_km: "Err. Kepler [km]", err_ida_vuelta_km: "Ida-vuelta [km]", referencia: "Ref.",
  inc: "i [°]", wdot_medida: "ω̇ medida [°/d]", wdot_teo: "ω̇ teoría [°/d]", Wdot_medida: "Ω̇ medida [°/d]", Wdot_teo: "Ω̇ teoría [°/d]",
  ecc_variacion: "Δe", raan0: "RAAN₀ [°]", h_perigeo_min_km: "hp mín [km]", h_perigeo_final_km: "hp final [km]",
  deriva_por_vuelta_deg: "Deriva [°/vuelta]", periodo_dias: "Periodo [d]", dias_para_360: "Días para 360°",
  lat_apogeo_media_deg: "Lat. apogeo [°]", altura_apogeo_media_km: "Alt. apogeo [km]", pasos: "Pasos", H_min_s: "H mín [s]",
  H_max_s: "H máx [s]", H_perigeo_s: "H perigeo [s]", H_apogeo_s: "H apogeo [s]", fraccion_F: "Fracción en F",
  acel_ideal: "Acel. ideal", acel_amdahl: "Acel. Amdahl", desperdicio: "Desperdicio", variante: "Variante",
  horas_dia_media: "h/día", dif_ventanas_mediana_s: "Δ ventanas med. [s]", dif_ventanas_s: "Δ ventanas máx [s]",
  dif_perigeo_km: "Δ perigeo [km]", mision: "Misión", filas: "Filas", finita: "Finita",
};
