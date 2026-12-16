//------------------------------------------------------------------------------
//                                   RK4
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
//
// Runge-Kutta clasico de orden 4 y paso fijo para GMAT:
//
//    k1 = F(X, t)
//    k2 = F(X + h/2 k1, t + h/2)
//    k3 = F(X + h/2 k2, t + h/2)
//    k4 = F(X + h k3,   t + h)
//    X(t + h) = X + h/6 (k1 + 2 k2 + 2 k3 + k4)
//
// Didactico, como Euler: 4 evaluaciones de F por paso, orden 4 y sin control
// del error (el paso es InitialStepSize, acotado por MaxStep). Sirve de
// referencia de un metodo de orden fijo y paso fijo frente al GBS. Cada
// derivada se pide en su instante (desfases 0, h/2, h/2, h), que es justo lo
// que el BulirschStoer de GMAT hace mal.
//------------------------------------------------------------------------------

#ifndef RK4_hpp
#define RK4_hpp

#include "GBSDefs.hpp"
#include "Integrator.hpp"
#include "ContadorEvaluaciones.hpp"

class PROPAGATOR_API RK4 : public Integrator
{
public:
   RK4(const std::string &nomme = "");
   virtual ~RK4();
   RK4(const RK4 &r);
   RK4& operator=(const RK4 &r);

   virtual GmatBase* Clone() const;

   virtual bool    Initialize();
   virtual bool    Step(Real dt);   // avanzar exactamente dt segundos
   virtual bool    Step();          // avanzar un paso de tamano stepSize
   virtual bool    RawStep();       // el esquema numerico en si
   virtual Integer GetPropagatorOrder() const;

protected:
   virtual Real EstimateError();    // paso fijo: no estima el error
   virtual bool AdaptStep(Real maxerror);

private:
   ContadorEvaluaciones contador;   // PEI2: evaluaciones, pasos y tiempos
   Real *candidateState;            // X(t + h) antes de copiarlo a GMAT
   Real *k1, *k2, *k3, *k4;         // las cuatro pendientes
   Real *tmpState;                  // X + c h k para pedir la siguiente
   void  FreeArrays();
   bool  Derivadas(Real *estado, Real dt, Real *destino);
};

#endif // RK4_hpp
