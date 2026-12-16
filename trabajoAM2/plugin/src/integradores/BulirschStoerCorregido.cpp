//------------------------------------------------------------------------------
//                          BulirschStoerCorregido
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
// Ver BulirschStoerCorregido.hpp. MidpointMethod es copia literal de
// BulirschStoerGMAT::MidpointMethod (copia del de GMAT R2025a) salvo la linea
// marcada; las evaluaciones se cuentan con Derivadas, como en BulirschStoerGMAT.
//------------------------------------------------------------------------------

#include "BulirschStoerCorregido.hpp"
#include "PhysicalModel.hpp"
#include <cstring>

BulirschStoerCorregido::BulirschStoerCorregido(const std::string &nomme) :
   BulirschStoerGMAT(nomme)
{
   typeName = "BulirschStoerCorregido";
}

BulirschStoerCorregido::BulirschStoerCorregido(const BulirschStoerCorregido &bs) :
   BulirschStoerGMAT(bs)
{
}

GmatBase* BulirschStoerCorregido::Clone() const
{
   return new BulirschStoerCorregido(*this);
}

bool BulirschStoerCorregido::MidpointMethod(Integer substeps)
{
   if (substeps < 2)
      return false;

   Integer i, j;
   Real substepsize = stepSize / substeps, swap, h2 = 2.0 * substepsize;

   memcpy(mstate, inState, dimension * sizeof(Real));
   if (!Derivadas(mstate))
      return false;

   for (j = 0; j < dimension; ++j)
      nstate[j] = mstate[j] + substepsize * ddt[j];

   for (i = 1; i < substeps; ++i)
   {
      // UNICO CAMBIO: original "substepsize * (i-1)"; nstate es z_i, en t + i*h
      if (!Derivadas(nstate, substepsize * i))
         return false;
      for (j = 0; j < dimension; ++j)
      {
         swap = mstate[j] + h2 * ddt[j];
         mstate[j] = nstate[j];
         nstate[j] = swap;
      }
   }

   if (!Derivadas(nstate, stepSize))
      return false;

   for (j = 0; j < dimension; ++j)
      estimates[level][j] = 0.5*(mstate[j] + nstate[j] + substepsize*ddt[j]);

   return true;
}
