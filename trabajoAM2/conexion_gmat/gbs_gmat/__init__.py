"""gbs_gmat: interfaz de Python con GMAT y el plugin libGBS.dll.

Capas (las dependencias van de arriba abajo, nunca al reves):
  estudio       bucle comun de un estudio
  generador     Caso -> script de GMAT (plantillas/)
  ejecutor      lanza GmatConsole, una carpeta por caso
  lectura       ReportFile y consola -> estructuras de Python, sin calculo
  metricas      reducciones sin fisica
  graficas      figuras con estilo comun
  catalogo      datos de entrada (orbitas, modelos, integradores, misiones)
  configuracion configuracion.json

Regla del proyecto: GMAT es la unica fuente de resultados. Nada de este
paquete evalua formulas de mecanica orbital.
"""
