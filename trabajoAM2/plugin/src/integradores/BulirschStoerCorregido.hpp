//------------------------------------------------------------------------------
//                          BulirschStoerCorregido
//------------------------------------------------------------------------------
// PEI2 - Ampliacion de Matematicas I (MUSE, UPM) - Grupo 4
//
// El BulirschStoer de GMAT con UNA sola linea cambiada: en MidpointMethod el
// subpaso intermedio z_i se evalua en t + i*h, y no en t + (i-1)*h como hace
// el original. Sirve para demostrar que ese desfase es lo que hunde al BS de
// GMAT con fuerzas que dependen del tiempo (gravedad 20x20 girando con la
// Tierra, Sol, Luna). Todo lo demas (control del paso, filas) es el de GMAT.
//------------------------------------------------------------------------------

#ifndef BulirschStoerCorregido_hpp
#define BulirschStoerCorregido_hpp

#include "BulirschStoerGMAT.hpp"

class PROPAGATOR_API BulirschStoerCorregido : public BulirschStoerGMAT
{
public:
   BulirschStoerCorregido(const std::string &nomme = "");
   BulirschStoerCorregido(const BulirschStoerCorregido &bs);
   virtual GmatBase* Clone() const;

   virtual bool MidpointMethod(Integer substeps);
};

#endif // BulirschStoerCorregido_hpp
