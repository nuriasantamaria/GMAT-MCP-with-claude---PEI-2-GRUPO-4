//------------------------------------------------------------------------------
//                                   GBS
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
// Integrador Gragg-Bulirsch-Stoer. El metodo y la notacion, en GBS.hpp y en
// prototipo_python/gbs.py (mismas funciones con los mismos nombres).
//
// Orden del fichero:
//   1. El metodo: Leap-Frog con filtrado, extrapolacion, error y paso
//   2. Un intento de paso (RawStep)
//   3. El bucle con GMAT (Initialize, Step)
//   4. Infraestructura de GMAT: memoria, copias y campos de script
//------------------------------------------------------------------------------

#include "GBS.hpp"
#include "PhysicalModel.hpp"
#include "PropagatorException.hpp"
#include "MessageInterface.hpp"
#include <cmath>
#include <cstring>

const Integer GBS::N[GBS::Q_MAX + 1] = {1, 2, 3, 4, 5, 6, 7, 8};
const Real    GBS::SEGURIDAD    = 0.94;   // factor de seguridad al cambiar Dt
const Real    GBS::FRACCION_TOL = 0.65;   // se apunta al 65 % de la tolerancia
const Real    GBS::FACTOR_MIN   = 0.2;    // Dt no baja mas de x5 de una vez
const Real    GBS::FACTOR_MAX   = 4.0;    // ni sube mas de x4

//==============================================================================
// 1. El metodo
//==============================================================================

//------------------------------------------------------------------------------
// v*_l: Leap-Frog con 2 N_l subintervalos sobre [t_n, t_n + Dt] y filtrado.
//   v_0 = U^n,  v_1 = U^n + h F^n,  v_{j+1} = v_{j-1} + 2h F_j
//   v* = 1/4 (v_{2N-1} + 2 v_{2N} + v_{2N+1}) = 1/2 (v_{2N-1} + v_{2N} + h F_{2N}),
//   porque v_{2N+1} = v_{2N-1} + 2h F_{2N}. Asi no hace falta calcular v_{2N+1}.
// U^n es inState; EvaluarF deja F en ddt, con el tiempo relativo a t_n.
//------------------------------------------------------------------------------
bool GBS::LeapFrogFiltrado(Integer N_l, Real Dt, Real *vEstrella)
{
   const Real h = Dt / (2 * N_l);

   std::memcpy(vAnt, inState, dimension * sizeof(Real));        // v_0
   if (!EvaluarF(vAnt, 0.0))
      return false;
   for (Integer i = 0; i < dimension; ++i)
      v[i] = vAnt[i] + h * ddt[i];                                // v_1

   for (Integer j = 1; j < 2 * N_l; ++j)                          // v_{j+1}
   {
      if (!EvaluarF(v, j * h))
         return false;
      for (Integer i = 0; i < dimension; ++i)
      {
         Real vSig = vAnt[i] + 2.0 * h * ddt[i];
         vAnt[i] = v[i];
         v[i] = vSig;
      }
   }

   if (!EvaluarF(v, Dt))                                          // F_{2N}
      return false;
   for (Integer i = 0; i < dimension; ++i)
      vEstrella[i] = 0.5 * (v[i] + vAnt[i] + h * ddt[i]);         // filtrado

   return true;
}

//------------------------------------------------------------------------------
// Fila q de la tabla de Neville al anadir la malla q (ya en T[0]).
// T[j] es el valor en x = h^2 = 0 del polinomio de Lagrange por las mallas
// q-j, ..., q: T[q] usa las q+1 mallas (orden 2q+2) y T[q-1], una menos.
// Con x_l = h_l^2, x_{q-j} / x_q = (N_q / N_{q-j})^2.
//------------------------------------------------------------------------------
void GBS::FilaExtrapolacion(Integer q)
{
   for (Integer j = 1; j <= q; ++j)
   {
      Real r = (Real)N[q] / (Real)N[q - j];
      Real den = r * r - 1.0;
      for (Integer i = 0; i < dimension; ++i)
         T[j][i] = T[j-1][i] + (T[j-1][i] - T_ant[j-1][i]) / den;
   }
}

// Anade la malla q: su v* en T[0] y la fila q de la tabla
bool GBS::AnadirMalla(Integer q, Real Dt)
{
   if (!LeapFrogFiltrado(N[q], Dt, T[0]))
      return false;
   FilaExtrapolacion(q);
   return true;
}

//------------------------------------------------------------------------------
// Error estimado: resultado con q+1 mallas menos resultado con q. Lo mide
// GMAT con el ErrorControl del ForceModel (RSSStep: relativo al cambio en el
// paso), igual que para sus propios integradores.
//------------------------------------------------------------------------------
Real GBS::ErrorEstimado(Integer q)
{
   for (Integer i = 0; i < dimension; ++i)
      dif[i] = T[q][i] - T[q-1][i];
   return physicalModel->EstimateError(dif, T[q]);
}

//------------------------------------------------------------------------------
// Factor por el que multiplicar Dt para que el error con q+1 mallas sea el
// 65 % de la tolerancia. El estimador es de orden 2q+1, de ahi la raiz.
//------------------------------------------------------------------------------
Real GBS::FactorPaso(Real err, Integer q) const
{
   Real e = (err > 1.0e-300 ? err : 1.0e-300);
   Real fac = SEGURIDAD * std::pow(FRACCION_TOL * tolerance / e, 1.0 / (2.0 * q + 1.0));
   if (fac < FACTOR_MIN) fac = FACTOR_MIN;
   if (fac > FACTOR_MAX) fac = FACTOR_MAX;
   return fac;
}

// q inicial: mas exigencia, mas mallas. floor(-0.6 log10(tol) + 2)
Integer GBS::GradoInicial() const
{
   Real q0 = (tolerance > 0.0 ? std::floor(-0.6 * std::log10(tolerance) + 2.0) : 3.0);
   Integer q = (Integer)q0;
   if (q < 1)          q = 1;
   if (q > Q_MAX - 1)  q = Q_MAX - 1;
   if (qFijo >= 0)     q = qFijo;
   return q;
}

//==============================================================================
// 2. Un intento de paso de t_n a t_n + Dt (Dt = stepSize)
//==============================================================================

//------------------------------------------------------------------------------
// Se anaden mallas una a una. Se acepta en cuanto el resultado con q+1 mallas
// (q >= qObj - 1) cumple la tolerancia; si con qObj + 2 mallas no la cumple,
// se rechaza. Al aceptar, el q del siguiente paso se elige por coste:
// evaluaciones por unidad de tiempo, evals / Dt optimo.
// Deja en aceptado si se acepta, en Un1 el resultado y en dtSig / qSig la
// propuesta para el siguiente intento o paso.
//------------------------------------------------------------------------------
bool GBS::RawStep()
{
   if (dtFijo || qFijo >= 0)
      return RawStepMallasFijas();

   if (inState != physicalModel->GetState())
      std::memcpy(inState, physicalModel->GetState(), dimension * sizeof(Real));

   const Real Dt = stepSize;
   const Real signo = (Dt >= 0.0 ? 1.0 : -1.0);
   physicalModel->SetDirection(signo);

   Real DtOpt[Q_MAX + 1], coste[Q_MAX + 1];
   Integer evals = 0;
   const Integer qMax = (qObj + 1 < Q_MAX ? qObj + 1 : Q_MAX);
   aceptado = false;
   ContarIntento(qMax);

   for (Integer q = 0; q <= qMax; ++q)
   {
      if (!AnadirMalla(q, Dt))
         return false;
      evals += 2 * N[q] + 1;

      if (q > 0)
      {
         Real err = ErrorEstimado(q);
         ultimoError = err;
         DtOpt[q] = std::fabs(Dt) * FactorPaso(err, q);
         coste[q] = evals / DtOpt[q];

         if (q >= qObj - 1 && err <= tolerance)
         {
            // Aceptado: el siguiente paso con una malla menos, mas o las mismas
            Un1 = T[q];
            aceptado = true;
            if (q >= 2 && coste[q-1] < 0.8 * coste[q])
            {
               qSig = q - 1;
               dtSig = DtOpt[q-1];
            }
            else if (q < Q_MAX - 1 && (q == 1 || coste[q] < 0.9 * coste[q-1]))
            {
               qSig = q + 1;
               dtSig = DtOpt[q] * (evals + 2 * N[q+1] + 1) / (Real)evals;
            }
            else
            {
               qSig = q;
               dtSig = DtOpt[q];
            }
            dtSig *= signo;
            return true;
         }
      }
      IntercambiarFilas();       // la fila q pasa a ser la anterior
   }

   // Rechazado: repetir con el Dt optimo para qObj
   Un1 = T_ant[qMax];            // mejor resultado disponible
   qSig = (qObj < qMax ? qObj : qMax);
   dtSig = signo * DtOpt[qSig];
   return true;
}

//------------------------------------------------------------------------------
// Siempre q+1 mallas, con q = FixedRow (o qObj si FixedRow = -1).
//   FixedStep = true:  se acepta siempre y Dt no cambia (orden 2q+2 puro)
//   FixedStep = false: se acepta si cumple la tolerancia; Dt se adapta
//------------------------------------------------------------------------------
bool GBS::RawStepMallasFijas()
{
   if (inState != physicalModel->GetState())
      std::memcpy(inState, physicalModel->GetState(), dimension * sizeof(Real));

   const Real Dt = stepSize;
   const Real signo = (Dt >= 0.0 ? 1.0 : -1.0);
   physicalModel->SetDirection(signo);
   const Integer q = (qFijo >= 0 ? qFijo : qObj);
   ContarIntento(q);

   for (Integer l = 0; l <= q; ++l)
   {
      if (!AnadirMalla(l, Dt))
         return false;
      if (l < q)
         IntercambiarFilas();
   }
   Un1 = T[q];
   qSig = q;

   Real err = (q > 0 ? ErrorEstimado(q) : 0.0);
   ultimoError = err;

   if (dtFijo)
   {
      aceptado = true;
      dtSig = Dt;
      return true;
   }
   aceptado = (err <= tolerance);
   dtSig = signo * std::fabs(Dt) * FactorPaso(err, q);
   return true;
}

void GBS::IntercambiarFilas()
{
   Real **tmp = T_ant;
   T_ant = T;
   T = tmp;
}

//------------------------------------------------------------------------------
// Lo que costaria el intento con las mallas 0..qMax a la vez, una por
// procesador: el trabajo es la suma y el camino critico, la malla mas fina.
//------------------------------------------------------------------------------
void GBS::ContarIntento(Integer qMax)
{
   ++contador.intentos;
   contador.evalsCamino += 2 * N[qMax] + 1;
   for (Integer l = 0; l <= qMax; ++l)
      contador.evalsTrabajo += 2 * N[l] + 1;
}

//==============================================================================
// 3. El bucle con GMAT
//==============================================================================

// GMAT lo llama al empezar cada Propagate
bool GBS::Initialize()
{
   Propagator::Initialize();
   isInitialized = false;

   if (physicalModel == NULL)
      return false;

   if (qFijo > Q_MAX || (qFijo == 0 && !dtFijo) || qFijo < -1)
   {
      MessageInterface::ShowMessage("**** ERROR **** GBS: FixedRow tiene que "
         "estar entre 1 y %d (0 solo con FixedStep = true), o valer -1\n", Q_MAX);
      return false;
   }

   dimension = physicalModel->GetDimension();
   AllocateArrays();
   ddt = physicalModel->GetDerivativeArray();

   qObj = GradoInicial();
   qSig = qObj;

   accuracyWarningTriggered = false;
   contador.Informar(typeName);    // cierra el tramo anterior, si lo hubo
   isInitialized = true;
   return true;
}

//------------------------------------------------------------------------------
// Un paso: repite intentos hasta aceptar uno y entrega U^{n+1} a GMAT
//------------------------------------------------------------------------------
bool GBS::Step()
{
   if (!isInitialized)
      return false;

   // Cronometra todo el paso (tambien si sale por error o excepcion)
   Cronometro crono(contador.tIntegrador);

   stepAttempts = 0;
   while (true)
   {
      const Real signo = (stepSize >= 0.0 ? 1.0 : -1.0);
      if (std::fabs(stepSize) > maximumStep)
         stepSize = signo * maximumStep;

      if (!RawStep())
         return false;
      qObj = qSig;

      if (aceptado)
         break;

      ++stepAttempts;
      if (std::fabs(stepSize) <= minimumStep)
      {
         // Ni con el paso minimo se cumple la tolerancia
         if (stopIfAccuracyViolated)
            throw PropagatorException("GBS: no se cumple Accuracy ni con "
                                      "MinStep; se detiene la propagacion");
         if (!accuracyWarningTriggered)
         {
            accuracyWarningTriggered = true;
            MessageInterface::ShowMessage("**** WARNING **** GBS: no se "
               "cumple Accuracy con MinStep; se acepta el paso igualmente\n");
         }
         break;
      }
      if (stepAttempts >= maxStepAttempts)
      {
         MessageInterface::ShowMessage("GBS: %d intentos sin cumplir la "
            "tolerancia (MaxStepAttempts)\n", stepAttempts);
         return false;
      }

      stepSize = dtSig;
      if (std::fabs(stepSize) < minimumStep)
         stepSize = signo * minimumStep;
   }

   std::memcpy(outState, Un1, dimension * sizeof(Real));
   stepTaken = stepSize;
   physicalModel->IncrementTime(stepTaken);
   ++contador.aceptados;

   // Dt propuesto para el siguiente paso, dentro de [MinStep, MaxStep]
   const Real signo = (dtSig >= 0.0 ? 1.0 : -1.0);
   stepSize = dtSig;
   if (std::fabs(stepSize) < minimumStep) stepSize = signo * minimumStep;
   if (std::fabs(stepSize) > maximumStep) stepSize = signo * maximumStep;
   stepAttempts = 0;
   return true;
}

//------------------------------------------------------------------------------
// Avanza exactamente dt (GMAT lo usa para llegar justo a la condicion de
// parada). Si dt es mayor que el paso propuesto, se trocea.
//------------------------------------------------------------------------------
bool GBS::Step(Real dt)
{
   if (!isInitialized)
      return false;

   Real nominal = std::fabs(stepSize);
   const Real signo = (dt >= 0.0 ? 1.0 : -1.0);
   Real resto = dt;

   while (std::fabs(resto) > 1.0e-12 * (1.0 + std::fabs(dt)))
   {
      bool completo = std::fabs(resto) > nominal;
      stepSize = (completo ? signo * nominal : resto);
      if (!Step())
         return false;
      resto -= stepTaken;
      if (completo)
         nominal = std::fabs(stepSize);   // el control propone el siguiente
   }

   stepSize = signo * nominal;
   return true;
}

//==============================================================================
// 4. Infraestructura de GMAT (sin matematicas)
//==============================================================================

const std::string GBS::PARAMETER_TEXT[GBSParamCount - IntegratorParamCount] =
{
   "FixedRow",
   "FixedStep",
};

const Gmat::ParameterType GBS::PARAMETER_TYPE[GBSParamCount - IntegratorParamCount] =
{
   Gmat::INTEGER_TYPE,
   Gmat::BOOLEAN_TYPE,
};

GBS::GBS(const std::string &nomme) :
   Integrator  ("GBS", nomme),
   T_ant       (NULL),
   T           (NULL),
   vAnt        (NULL),
   v           (NULL),
   dif         (NULL),
   qObj        (3),
   ultimoError (0.0),
   dtSig       (0.0),
   qSig        (3),
   aceptado    (false),
   Un1         (NULL),
   qFijo       (-1),
   dtFijo      (false)
{
   parameterCount = GBSParamCount;
   derivativeOrder = 1;
   contador.conParalelo = true;
}

GBS::~GBS()
{
   contador.Informar(typeName);
   FreeArrays();
}

GBS::GBS(const GBS &g) :
   Integrator  (g),
   T_ant       (NULL),
   T           (NULL),
   vAnt        (NULL),
   v           (NULL),
   dif         (NULL),
   qObj        (g.qObj),
   ultimoError (0.0),
   dtSig       (0.0),
   qSig        (g.qObj),
   aceptado    (false),
   Un1         (NULL),
   qFijo       (g.qFijo),
   dtFijo      (g.dtFijo)
{
   isInitialized = false;          // los vectores se crean en Initialize()
   contador.conParalelo = true;    // cada copia cuenta lo suyo
}

GBS& GBS::operator=(const GBS &g)
{
   if (this != &g)
   {
      Integrator::operator=(g);
      FreeArrays();
      qObj = qSig = g.qObj;
      qFijo = g.qFijo;
      dtFijo = g.dtFijo;
      isInitialized = false;
   }
   return *this;
}

GmatBase* GBS::Clone() const
{
   return new GBS(*this);
}

void GBS::AllocateArrays()
{
   FreeArrays();
   T_ant = new Real*[Q_MAX + 1];
   T     = new Real*[Q_MAX + 1];
   for (Integer j = 0; j <= Q_MAX; ++j)
   {
      T_ant[j] = new Real[dimension];
      T[j]     = new Real[dimension];
   }
   vAnt = new Real[dimension];
   v    = new Real[dimension];
   dif  = new Real[dimension];
}

void GBS::FreeArrays()
{
   if (T_ant)
   {
      for (Integer j = 0; j <= Q_MAX; ++j)
         delete [] T_ant[j];
      delete [] T_ant;
      T_ant = NULL;
   }
   if (T)
   {
      for (Integer j = 0; j <= Q_MAX; ++j)
         delete [] T[j];
      delete [] T;
      T = NULL;
   }
   delete [] vAnt;  vAnt = NULL;
   delete [] v;     v    = NULL;
   delete [] dif;   dif  = NULL;
   Un1 = NULL;
}

// F(U, t_n + dt) del modelo de fuerzas de GMAT, en ddt; contada y cronometrada
bool GBS::EvaluarF(Real *U, Real dt)
{
   Cronometro crono(contador.tCampo);
   ++contador.evals;
   return physicalModel->GetDerivatives(U, dt);
}

Integer GBS::GetPropagatorOrder() const
{
   return 1;   // orden de derivada que integra (r' y v'), como el resto
}

Real GBS::EstimateError()
{
   return ultimoError;
}

bool GBS::AdaptStep(Real)
{
   return true;   // el ajuste del paso esta dentro de RawStep/Step
}

//------------------------------------------------------------------------------
// Campos de script FixedRow y FixedStep
//------------------------------------------------------------------------------
std::string GBS::GetParameterText(const Integer id) const
{
   if (id >= FIXED_ROW && id < GBSParamCount)
      return PARAMETER_TEXT[id - IntegratorParamCount];
   return Integrator::GetParameterText(id);
}

Integer GBS::GetParameterID(const std::string &str) const
{
   for (Integer i = FIXED_ROW; i < GBSParamCount; ++i)
      if (str == PARAMETER_TEXT[i - IntegratorParamCount])
         return i;
   return Integrator::GetParameterID(str);
}

Gmat::ParameterType GBS::GetParameterType(const Integer id) const
{
   if (id >= FIXED_ROW && id < GBSParamCount)
      return PARAMETER_TYPE[id - IntegratorParamCount];
   return Integrator::GetParameterType(id);
}

std::string GBS::GetParameterTypeString(const Integer id) const
{
   if (id >= FIXED_ROW && id < GBSParamCount)
      return GmatBase::PARAM_TYPE_STRING[GetParameterType(id)];
   return Integrator::GetParameterTypeString(id);
}

Integer GBS::GetIntegerParameter(const Integer id) const
{
   if (id == FIXED_ROW)
      return qFijo;
   return Integrator::GetIntegerParameter(id);
}

Integer GBS::GetIntegerParameter(const std::string &label) const
{
   return GetIntegerParameter(GetParameterID(label));
}

Integer GBS::SetIntegerParameter(const Integer id, const Integer value)
{
   if (id == FIXED_ROW)
   {
      qFijo = value;
      return qFijo;
   }
   return Integrator::SetIntegerParameter(id, value);
}

Integer GBS::SetIntegerParameter(const std::string &label, const Integer value)
{
   return SetIntegerParameter(GetParameterID(label), value);
}

bool GBS::GetBooleanParameter(const Integer id) const
{
   if (id == FIXED_STEP)
      return dtFijo;
   return Integrator::GetBooleanParameter(id);
}

bool GBS::GetBooleanParameter(const std::string &label) const
{
   return GetBooleanParameter(GetParameterID(label));
}

bool GBS::SetBooleanParameter(const Integer id, const bool value)
{
   if (id == FIXED_STEP)
   {
      dtFijo = value;
      return dtFijo;
   }
   return Integrator::SetBooleanParameter(id, value);
}

bool GBS::SetBooleanParameter(const std::string &label, const bool value)
{
   return SetBooleanParameter(GetParameterID(label), value);
}
