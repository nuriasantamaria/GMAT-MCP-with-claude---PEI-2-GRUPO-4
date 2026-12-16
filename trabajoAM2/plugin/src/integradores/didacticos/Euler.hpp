//------------------------------------------------------------------------------
//                                  Euler
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
//
// Integrador de Euler explicito de paso fijo para GMAT:
//
//    X(t + h) = X(t) + h * F(X(t), t)
//
// GMAT (el "master") pone la fisica: el ODEModel calcula F, la derivada del
// estado, con el modelo de fuerzas que diga el script. Esta clase solo pone
// el esquema numerico. Es la prueba de que nuestro codigo manda en la
// integracion: con Euler una orbita circular deja de ser circular.
//------------------------------------------------------------------------------

#ifndef Euler_hpp
#define Euler_hpp

#include "GBSDefs.hpp"
#include "Integrator.hpp"
#include "ContadorEvaluaciones.hpp"

class PROPAGATOR_API Euler : public Integrator
{
public:
   Euler(const std::string &nomme = "");
   virtual ~Euler();
   Euler(const Euler &e);
   Euler& operator=(const Euler &e);

   virtual GmatBase* Clone() const;

   // Lo que GMAT pide a todo integrador
   virtual bool    Initialize();
   virtual bool    Step(Real dt);   // avanzar exactamente dt segundos
   virtual bool    Step();          // avanzar un paso de tamano stepSize
   virtual bool    RawStep();       // el esquema numerico en si
   virtual Integer GetPropagatorOrder() const;

protected:
   // Euler no estima el error: paso fijo
   virtual Real EstimateError();
   virtual bool AdaptStep(Real maxerror);

private:
   ContadorEvaluaciones contador;   // PEI2: evaluaciones, pasos y tiempos
   Real *candidateState;   // X(t + h) antes de copiarlo al estado de GMAT
   void  FreeArrays();
};

#endif // Euler_hpp
