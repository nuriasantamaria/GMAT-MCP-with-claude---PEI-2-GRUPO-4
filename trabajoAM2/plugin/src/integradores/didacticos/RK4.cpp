//------------------------------------------------------------------------------
//                                   RK4
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
// Runge-Kutta clasico de orden 4, paso fijo. Ver RK4.hpp. Misma estructura
// que Euler.cpp.
//------------------------------------------------------------------------------

#include "RK4.hpp"
#include "PhysicalModel.hpp"
#include "MessageInterface.hpp"
#include <cmath>
#include <cstring>

RK4::RK4(const std::string &nomme) :
   Integrator     ("RK4", nomme),
   candidateState (NULL),
   k1 (NULL), k2 (NULL), k3 (NULL), k4 (NULL),
   tmpState       (NULL)
{
   hasErrorControl = false;   // GMAT avisara de que ignora Accuracy
   derivativeOrder = 1;
}

RK4::~RK4()
{
   contador.Informar(typeName);
   FreeArrays();
}

RK4::RK4(const RK4 &r) :
   Integrator     (r),
   candidateState (NULL),
   k1 (NULL), k2 (NULL), k3 (NULL), k4 (NULL),
   tmpState       (NULL)
{
   isInitialized = false;     // los vectores se crean en Initialize()
}

RK4& RK4::operator=(const RK4 &r)
{
   if (this != &r)
   {
      Integrator::operator=(r);
      FreeArrays();
      isInitialized = false;
   }
   return *this;
}

GmatBase* RK4::Clone() const
{
   return new RK4(*this);
}

void RK4::FreeArrays()
{
   delete [] candidateState;  candidateState = NULL;
   delete [] k1;  k1 = NULL;
   delete [] k2;  k2 = NULL;
   delete [] k3;  k3 = NULL;
   delete [] k4;  k4 = NULL;
   delete [] tmpState;  tmpState = NULL;
}

//------------------------------------------------------------------------------
// Initialize: GMAT lo llama antes de propagar, ya con el modelo de fuerzas
//------------------------------------------------------------------------------
bool RK4::Initialize()
{
   contador.Informar(typeName);   // cierra el tramo anterior, si lo hubo
   Propagator::Initialize();
   isInitialized = false;

   if (physicalModel == NULL)
      return false;

   dimension = physicalModel->GetDimension();
   FreeArrays();
   candidateState = new Real[dimension];
   k1 = new Real[dimension];
   k2 = new Real[dimension];
   k3 = new Real[dimension];
   k4 = new Real[dimension];
   tmpState = new Real[dimension];
   ddt = physicalModel->GetDerivativeArray();   // donde GMAT deja F(X, t)

   isInitialized = true;
   return true;
}

//------------------------------------------------------------------------------
// F(estado, t + dt) copiada a destino. GMAT escribe siempre en el mismo vector
// ddt, asi que hay que copiarla antes de pedir la siguiente.
//------------------------------------------------------------------------------
bool RK4::Derivadas(Real *estado, Real dt, Real *destino)
{
   bool ok;
   {
      Cronometro reloj(contador.tCampo);
      ++contador.evals;
      ok = physicalModel->GetDerivatives(estado, dt);
   }
   if (ok)
      std::memcpy(destino, ddt, dimension * sizeof(Real));
   return ok;
}

//------------------------------------------------------------------------------
// RawStep: las cuatro etapas y la combinacion final
//------------------------------------------------------------------------------
bool RK4::RawStep()
{
   if (inState != physicalModel->GetState())
      std::memcpy(inState, physicalModel->GetState(), dimension * sizeof(Real));

   const Real h = stepSize;
   physicalModel->SetDirection(h >= 0.0 ? 1.0 : -1.0);

   if (!Derivadas(inState, 0.0, k1))
      return false;

   for (Integer i = 0; i < dimension; ++i)
      tmpState[i] = inState[i] + 0.5 * h * k1[i];
   if (!Derivadas(tmpState, 0.5 * h, k2))
      return false;

   for (Integer i = 0; i < dimension; ++i)
      tmpState[i] = inState[i] + 0.5 * h * k2[i];
   if (!Derivadas(tmpState, 0.5 * h, k3))
      return false;

   for (Integer i = 0; i < dimension; ++i)
      tmpState[i] = inState[i] + h * k3[i];
   if (!Derivadas(tmpState, h, k4))
      return false;

   for (Integer i = 0; i < dimension; ++i)
      candidateState[i] = inState[i]
                        + h / 6.0 * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]);
   return true;
}

//------------------------------------------------------------------------------
// Step(): un paso de tamano stepSize (InitialStepSize del script)
//------------------------------------------------------------------------------
bool RK4::Step()
{
   if (!isInitialized)
      return false;

   Cronometro reloj(contador.tIntegrador);
   ++contador.intentos;
   if (std::fabs(stepSize) > maximumStep)
      stepSize = (stepSize > 0.0 ? maximumStep : -maximumStep);

   if (!RawStep())
      return false;

   std::memcpy(outState, candidateState, dimension * sizeof(Real));
   stepTaken = stepSize;
   physicalModel->IncrementTime(stepTaken);
   ++contador.aceptados;
   return true;
}

//------------------------------------------------------------------------------
// Step(dt): avanza exactamente dt (ultimo trozo hasta la condicion de
// parada); si dt es mayor que el paso, se trocea. Igual que en Euler.
//------------------------------------------------------------------------------
bool RK4::Step(Real dt)
{
   if (!isInitialized)
      return false;

   const Real pasoNominal = std::fabs(stepSize);
   const Real signo = (dt >= 0.0 ? 1.0 : -1.0);
   Real restante = dt;

   while (std::fabs(restante) > 1.0e-12 * (1.0 + std::fabs(dt)))
   {
      stepSize = (std::fabs(restante) < pasoNominal ? restante
                                                    : signo * pasoNominal);
      if (!Step())
      {
         stepSize = signo * pasoNominal;
         return false;
      }
      restante -= stepTaken;
   }

   stepSize = signo * pasoNominal;   // el siguiente paso vuelve a ser el fijo
   return true;
}

Integer RK4::GetPropagatorOrder() const
{
   return 1;
}

Real RK4::EstimateError()
{
   return 0.0;
}

bool RK4::AdaptStep(Real)
{
   return true;
}
