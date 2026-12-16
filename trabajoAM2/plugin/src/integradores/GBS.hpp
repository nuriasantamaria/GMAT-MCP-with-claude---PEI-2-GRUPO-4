//------------------------------------------------------------------------------
//                                   GBS
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
//
// Integrador Gragg-Bulirsch-Stoer para GMAT: unipaso, explicito y multimalla.
// Es la traduccion de prototipo_python/gbs.py, con los mismos nombres; alli
// esta explicado el metodo con la notacion de clase. En resumen, para avanzar
// U^n en t_n a U^{n+1} en t_n + Dt:
//
//   1. Malla l: 2 N_l subintervalos de tamano h = Dt / (2 N_l), N_l = 1, 2, 3...
//   2. Leap-Frog en cada malla y filtrado -> v*_l
//   3. Extrapolacion a x = h^2 = 0 (polinomio de Lagrange por las q+1 mallas,
//      evaluado con la recurrencia de Neville) -> U^{n+1}, orden 2q + 2
//   4. Control: con el error estimado (q+1 mallas frente a q) se elige el
//      siguiente Dt y el numero de mallas. El error lo mide GMAT
//      (ErrorControl del ForceModel).
//
// Campos de script propios (para el estudio de orden E2; por defecto no
// cambian nada):
//   FixedRow  = q    usa siempre q+1 mallas (orden 2q+2); -1 = desactivado
//   FixedStep = true Dt fijo (InitialStepSize), sin control de error
//
// Las mallas se calculan una detras de otra, pero se cuenta lo que costaria
// calcularlas a la vez (una por procesador): campos evals_trabajo_paralelo y
// evals_camino_critico de la linea CONTADOR_INTEGRADOR. No se paraleliza de
// verdad porque el modelo de fuerzas de GMAT es uno solo y CSPICE (Sol y
// Luna) no es seguro con varios hilos.
//------------------------------------------------------------------------------

#ifndef GBS_hpp
#define GBS_hpp

#include "GBSDefs.hpp"
#include "Integrator.hpp"
#include "ContadorEvaluaciones.hpp"

class PROPAGATOR_API GBS : public Integrator
{
public:
   GBS(const std::string &nomme = "");
   virtual ~GBS();
   GBS(const GBS &g);
   GBS& operator=(const GBS &g);

   virtual GmatBase* Clone() const;

   virtual bool    Initialize();
   virtual bool    Step(Real dt);
   virtual bool    Step();
   virtual bool    RawStep();
   virtual Integer GetPropagatorOrder() const;

   // Campos de script FixedRow y FixedStep
   virtual std::string         GetParameterText(const Integer id) const;
   virtual Integer             GetParameterID(const std::string &str) const;
   virtual Gmat::ParameterType GetParameterType(const Integer id) const;
   virtual std::string         GetParameterTypeString(const Integer id) const;

   using Integrator::GetIntegerParameter;
   using Integrator::SetIntegerParameter;
   using Integrator::GetBooleanParameter;
   using Integrator::SetBooleanParameter;
   virtual Integer GetIntegerParameter(const Integer id) const;
   virtual Integer GetIntegerParameter(const std::string &label) const;
   virtual Integer SetIntegerParameter(const Integer id, const Integer value);
   virtual Integer SetIntegerParameter(const std::string &label, const Integer value);
   virtual bool    GetBooleanParameter(const Integer id) const;
   virtual bool    GetBooleanParameter(const std::string &label) const;
   virtual bool    SetBooleanParameter(const Integer id, const bool value);
   virtual bool    SetBooleanParameter(const std::string &label, const bool value);

protected:
   virtual Real EstimateError();
   virtual bool AdaptStep(Real maxerror);

   enum
   {
      FIXED_ROW = IntegratorParamCount,
      FIXED_STEP,
      GBSParamCount
   };
   static const std::string PARAMETER_TEXT[GBSParamCount - IntegratorParamCount];
   static const Gmat::ParameterType PARAMETER_TYPE[GBSParamCount - IntegratorParamCount];

private:
   static const Integer Q_MAX = 7;          // grado maximo: 8 mallas
   static const Integer N[Q_MAX + 1];       // N_l de cada malla
   static const Real    SEGURIDAD;          // 0.94
   static const Real    FRACCION_TOL;       // 0.65
   static const Real    FACTOR_MIN;         // 0.2
   static const Real    FACTOR_MAX;         // 4.0

   // Tabla de extrapolacion: T[j] = valor en x = 0 con las mallas q-j..q
   Real  **T_ant;       // fila de la malla anterior (q-1)
   Real  **T;           // fila de la malla actual (q)
   Real   *vAnt;        // Leap-Frog: v_{j-1}
   Real   *v;           // Leap-Frog: v_j
   Real   *dif;         // T[q] - T[q-1]: estimacion del error

   Integer qObj;        // grado objetivo (q_obj + 1 mallas)
   Real    ultimoError; // ultimo error estimado (para EstimateError)
   Real    dtSig;       // Dt propuesto tras el ultimo intento
   Integer qSig;        // q propuesto tras el ultimo intento
   bool    aceptado;    // si el ultimo intento se acepta
   Real   *Un1;         // U^{n+1} del ultimo intento

   Integer qFijo;       // FixedRow: -1 = desactivado
   bool    dtFijo;      // FixedStep

   ContadorEvaluaciones contador;

   // El metodo (mismos nombres que en gbs.py)
   bool LeapFrogFiltrado(Integer N_l, Real Dt, Real *vEstrella);
   void FilaExtrapolacion(Integer q);
   bool AnadirMalla(Integer q, Real Dt);
   Real ErrorEstimado(Integer q);
   Real FactorPaso(Real err, Integer q) const;
   Integer GradoInicial() const;
   bool RawStepMallasFijas();
   void IntercambiarFilas();
   void ContarIntento(Integer qMax);

   // Infraestructura
   bool EvaluarF(Real *U, Real dt);         // GetDerivatives, contado
   void AllocateArrays();
   void FreeArrays();
};

#endif // GBS_hpp
