//------------------------------------------------------------------------------
//                           ContadorEvaluaciones
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
//
// Contadores comunes a todos los integradores de la DLL. Cada integrador
// acumula aqui lo que gasta en un tramo de propagacion (un Propagate) y, al
// empezar el siguiente tramo (Initialize) o al destruirse, escribe en la
// consola UNA linea con formato fijo, que lee gbs_gmat/lectura.py:
//
//   CONTADOR_INTEGRADOR tipo=<Type> tramo=<n> evals=... intentos=...
//      aceptados=... rechazados=... t_integrador_s=... t_campo_s=...
//      [evals_trabajo_paralelo=... evals_camino_critico=...]   (solo el GBS)
//
//   evals           evaluaciones del modelo de fuerzas (GetDerivatives)
//   intentos        intentos de paso, aceptados + rechazados
//   t_integrador_s  segundos dentro de Step()
//   t_campo_s       segundos dentro de GetDerivatives; "nd" si el integrador
//                   no puede medirlo (RK89 y PD78 de GMAT, ver Contado.hpp)
//------------------------------------------------------------------------------

#ifndef ContadorEvaluaciones_hpp
#define ContadorEvaluaciones_hpp

#include <chrono>
#include <string>

struct ContadorEvaluaciones
{
   long long evals      = 0;
   long long intentos   = 0;
   long long aceptados  = 0;
   double    tIntegrador = 0.0;
   double    tCampo      = 0.0;
   bool      campoMedido = true;    // false: t_campo_s se escribe como nd

   // Solo el GBS: lo que costaria calcular las filas en paralelo
   bool      conParalelo  = false;
   long long evalsTrabajo = 0;      // todas las filas de cada intento
   long long evalsCamino  = 0;      // la fila mas larga de cada intento

   int       tramo = 0;             // tramos ya informados

   /// Pone a cero lo acumulado (no el numero de tramo ni la configuracion).
   void Reiniciar();

   /// Si hubo algun intento, escribe la linea CONTADOR_INTEGRADOR del tramo
   /// y reinicia los contadores.
   void Informar(const std::string &tipo);
};

/// Suma a 'acumulado' el tiempo de vida del objeto (tambien si se sale por
/// una excepcion).
class Cronometro
{
public:
   explicit Cronometro(double &acumulado)
      : acum(acumulado), t0(std::chrono::steady_clock::now()) {}
   ~Cronometro()
   {
      acum += std::chrono::duration<double>(
                 std::chrono::steady_clock::now() - t0).count();
   }
   Cronometro(const Cronometro&) = delete;
   Cronometro& operator=(const Cronometro&) = delete;

private:
   double &acum;
   std::chrono::steady_clock::time_point t0;
};

#endif // ContadorEvaluaciones_hpp
