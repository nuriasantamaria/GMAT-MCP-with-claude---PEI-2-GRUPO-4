//------------------------------------------------------------------------------
//                                 Contado
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
//
// Contado<Base>: un integrador Runge-Kutta de GMAT (RungeKutta89,
// PrinceDormand78...) que ademas cuenta lo que gasta y lo escribe en la
// linea CONTADOR_INTEGRADOR (ver ContadorEvaluaciones.hpp). La integracion
// es la de GMAT sin ningun cambio: solo se sobrescriben metodos para contar
// y despues se llama al de la clase base.
//
// Por que el recuento es exacto (fuente de GMAT R2025a, RungeKutta.cpp):
//   - RungeKutta::Step() llama a RawStep() (virtual, sin calificar) una vez
//     por intento, tambien en los rechazados.
//   - Cada RawStep() llama a GetDerivatives exactamente 'stages' veces.
// Asi que evals = stages * intentos, rechazos incluidos.
//
// Lo que no se puede medir: el tiempo dentro de GetDerivatives, porque lo
// llama el RawStep() de GMAT. t_campo_s sale como "nd".
//
// RungeKutta::Step() se llama a si mismo cuando un paso queda limitado por
// el modelo de fuerzas; solo se cronometra la llamada de fuera, y cada Step()
// que termina bien es un paso aceptado.
//------------------------------------------------------------------------------

#ifndef Contado_hpp
#define Contado_hpp

#include "GBSDefs.hpp"
#include "ContadorEvaluaciones.hpp"
#include "RungeKutta89.hpp"
#include "PrinceDormand78.hpp"

template <class Base>
class Contado : public Base
{
public:
   Contado(const std::string &tipo, const std::string &nombre) :
      Base(nombre), profundidad(0)
   {
      this->typeName = tipo;
      contador.campoMedido = false;
   }

   Contado(const Contado &c) : Base(c), profundidad(0)
   {
      contador.campoMedido = false;     // cada copia cuenta lo suyo
   }

   virtual ~Contado()
   {
      contador.Informar(this->typeName);
   }

   virtual GmatBase* Clone() const
   {
      return new Contado(*this);
   }

   virtual bool Initialize()
   {
      contador.Informar(this->typeName);   // cierra el tramo anterior
      return Base::Initialize();
   }

   virtual bool RawStep()
   {
      ++contador.intentos;
      contador.evals += this->stages;
      return Base::RawStep();
   }

   using Base::Step;                       // conserva Step(Real dt)
   virtual bool Step()
   {
      Nivel nivel(profundidad);
      bool ok;
      if (profundidad == 1)
      {
         Cronometro crono(contador.tIntegrador);
         ok = Base::Step();
      }
      else
         ok = Base::Step();
      if (ok)
         ++contador.aceptados;
      return ok;
   }

private:
   ContadorEvaluaciones contador;
   int profundidad;                        // llamadas anidadas a Step()

   struct Nivel                            // ++ al entrar, -- al salir
   {
      int &n;
      explicit Nivel(int &p) : n(p) { ++n; }
      ~Nivel() { --n; }
   };
};

#endif // Contado_hpp
