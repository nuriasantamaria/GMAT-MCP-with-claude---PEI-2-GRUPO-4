//------------------------------------------------------------------------------
//                                  Euler
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
// Integrador de Euler explicito de paso fijo. Ver Euler.hpp.
//------------------------------------------------------------------------------

#include "Euler.hpp"
#include "PhysicalModel.hpp"
#include "MessageInterface.hpp"
#include <cmath>
#include <cstring>

Euler::Euler(const std::string &nomme) :
   Integrator     ("Euler", nomme),
   candidateState (NULL)
{
   hasErrorControl = false;   // GMAT avisara de que ignora Accuracy
   derivativeOrder = 1;
}

Euler::~Euler()
{
   contador.Informar(typeName);
   FreeArrays();
}

Euler::Euler(const Euler &e) :
   Integrator     (e),
   candidateState (NULL)
{
   isInitialized = false;     // los vectores se crean en Initialize()
}

Euler& Euler::operator=(const Euler &e)
{
   if (this != &e)
   {
      Integrator::operator=(e);
      FreeArrays();
      isInitialized = false;
   }
   return *this;
}

GmatBase* Euler::Clone() const
{
   return new Euler(*this);
}

void Euler::FreeArrays()
{
   delete [] candidateState;
   candidateState = NULL;
}

//------------------------------------------------------------------------------
// Initialize: GMAT lo llama antes de propagar, ya con el modelo de fuerzas
//------------------------------------------------------------------------------
bool Euler::Initialize()
{
   contador.Informar(typeName);   // cierra el tramo anterior, si lo hubo
   Propagator::Initialize();   // enlaza inState/outState con el estado de GMAT
   isInitialized = false;

   if (physicalModel == NULL)
      return false;

   dimension = physicalModel->GetDimension();   // 6 por nave (r y v)
   FreeArrays();
   candidateState = new Real[dimension];
   ddt = physicalModel->GetDerivativeArray();   // donde GMAT deja F(X, t)

   isInitialized = true;
   return true;
}

//------------------------------------------------------------------------------
// RawStep: X(t + h) = X(t) + h * F(X(t), t)
//------------------------------------------------------------------------------
bool Euler::RawStep()
{
   if (inState != physicalModel->GetState())
      std::memcpy(inState, physicalModel->GetState(), dimension * sizeof(Real));

   physicalModel->SetDirection(stepSize >= 0.0 ? 1.0 : -1.0);

   // Pedimos a GMAT la derivada en el instante actual (desfase 0)
   bool ok;
   {
      Cronometro reloj(contador.tCampo);
      ++contador.evals;
      ok = physicalModel->GetDerivatives(inState, 0.0);
   }
   if (!ok)
      return false;

   for (Integer i = 0; i < dimension; ++i)
      candidateState[i] = inState[i] + stepSize * ddt[i];

   return true;
}

//------------------------------------------------------------------------------
// Step(): un paso de tamano stepSize (InitialStepSize del script)
//------------------------------------------------------------------------------
bool Euler::Step()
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
// Step(dt): avanza exactamente dt. GMAT lo usa para el ultimo trozo hasta la
// condicion de parada; si dt es mayor que el paso, se trocea.
//------------------------------------------------------------------------------
bool Euler::Step(Real dt)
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

Integer Euler::GetPropagatorOrder() const
{
   return 1;
}

Real Euler::EstimateError()
{
   return 0.0;
}

bool Euler::AdaptStep(Real)
{
   return true;
}
