//------------------------------------------------------------------------------
//                           ContadorEvaluaciones
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
// Ver ContadorEvaluaciones.hpp.
//------------------------------------------------------------------------------

#include "ContadorEvaluaciones.hpp"
#include "MessageInterface.hpp"
#include <cstdio>

void ContadorEvaluaciones::Reiniciar()
{
   evals = intentos = aceptados = 0;
   evalsTrabajo = evalsCamino = 0;
   tIntegrador = tCampo = 0.0;
}

void ContadorEvaluaciones::Informar(const std::string &tipo)
{
   if (intentos == 0)
      return;
   ++tramo;

   char campo[32];
   if (campoMedido)
      std::snprintf(campo, sizeof(campo), "%.6f", tCampo);
   else
      std::snprintf(campo, sizeof(campo), "nd");

   char paralelo[96] = "";
   if (conParalelo)
      std::snprintf(paralelo, sizeof(paralelo),
                    " evals_trabajo_paralelo=%lld evals_camino_critico=%lld",
                    evalsTrabajo, evalsCamino);

   MessageInterface::ShowMessage("CONTADOR_INTEGRADOR tipo=%s tramo=%d "
      "evals=%lld intentos=%lld aceptados=%lld rechazados=%lld "
      "t_integrador_s=%.6f t_campo_s=%s%s\n",
      tipo.c_str(), tramo, evals, intentos, aceptados, intentos - aceptados,
      tIntegrador, campo, paralelo);

   Reiniciar();
}
