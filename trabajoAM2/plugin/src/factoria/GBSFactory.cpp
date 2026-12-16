//------------------------------------------------------------------------------
//                            GBSFactory
//------------------------------------------------------------------------------
// GMAT: General Mission Analysis Tool
//
// Copyright (c) 2002-2025 United States Government as represented by the
// Administrator of the National Aeronautics and Space Administration.
// All Rights Reserved.
//
// Licensed under the Apache License, Version 2.0 (the "License"); 
// You may not use this file except in compliance with the License. 
// You may obtain a copy of the License at:
// http://www.apache.org/licenses/LICENSE-2.0 
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either 
// express or implied.   See the License for the specific language
// governing permissions and limitations under the License.
//
// Author: Darrel Conway
// Created: May 3 2010
//
/**
 * Implementation code for the GBSFactory class, which creates the
 * integrators of the PEI2 plugin (libGBS.dll) by their script name.
 *
 * PEI2 (Grupo 4): integradores que crea esta factoria, por su Prop.Type:
 *   GBS                     nuestro Gragg-Bulirsch-Stoer
 *   BulirschStoerGMAT       copia del BulirschStoer de GMAT, contada
 *   BulirschStoerCorregido  el anterior con el desfase de tiempo corregido
 *   RungeKutta89Contado     RungeKutta89 de GMAT, contado (Contado.hpp)
 *   PrinceDormand78Contado  PrinceDormand78 de GMAT, contado (Contado.hpp)
 *   Euler                   didactico, paso fijo
 *   RK4                     didactico, Runge-Kutta clasico de paso fijo
 */
//------------------------------------------------------------------------------

#include "gmatdefs.hpp"
#include "GBSFactory.hpp"
#include "BulirschStoerGMAT.hpp"
#include "Contado.hpp"
#include "Euler.hpp"
#include "RK4.hpp"
#include "GBS.hpp"
#include "BulirschStoerCorregido.hpp"

#include "MessageInterface.hpp"


//---------------------------------
//  public methods
//---------------------------------

//------------------------------------------------------------------------------
//  GmatBase* CreateObject(const std::string &ofType, const std::string &withName)
//------------------------------------------------------------------------------
/**
 * @see CreatePropagator()
 */
//------------------------------------------------------------------------------
GmatBase* GBSFactory::CreateObject(const std::string &ofType,
                                    const std::string &withName)
{
   return CreatePropagator(ofType, withName);
}

//------------------------------------------------------------------------------
// Propagator* CreatePropagator(const std::string &ofType,
//                               const std::string &withName)
//------------------------------------------------------------------------------
/**
 * This method creates and returns a PhysicalModel object.
 *
 * @param <ofType> type of PhysicalModel object to create and return.
 * @param <withName> the name for the newly-created PhysicalModel object.
 *
 * @return A pointer to the created object.
 */
//------------------------------------------------------------------------------
Propagator* GBSFactory::CreatePropagator(const std::string &ofType,
                                    const std::string &withName)
{
   if (ofType == "GBS")
      return new GBS(withName);
   if (ofType == "BulirschStoerGMAT")
      return new BulirschStoerGMAT(withName);
   if (ofType == "BulirschStoerCorregido")
      return new BulirschStoerCorregido(withName);
   if (ofType == "RungeKutta89Contado")
      return new Contado<RungeKutta89>(ofType, withName);
   if (ofType == "PrinceDormand78Contado")
      return new Contado<PrinceDormand78>(ofType, withName);
   if (ofType == "Euler")
      return new Euler(withName);
   if (ofType == "RK4")
      return new RK4(withName);
   return NULL;
}


//------------------------------------------------------------------------------
//  GBSFactory()
//------------------------------------------------------------------------------
/**
 * This method creates an object of the class GBSFactory.
 * (default constructor)
 */
//------------------------------------------------------------------------------
GBSFactory::GBSFactory() :
   Factory     (Gmat::PROPAGATOR)
{
   if (creatables.empty())
   {
      creatables.push_back("GBS");
      creatables.push_back("BulirschStoerGMAT");
      creatables.push_back("BulirschStoerCorregido");
      creatables.push_back("RungeKutta89Contado");
      creatables.push_back("PrinceDormand78Contado");
      creatables.push_back("Euler");
      creatables.push_back("RK4");
   }
}

//------------------------------------------------------------------------------
//  GBSFactory(StringArray createList)
//------------------------------------------------------------------------------
/**
 * This method creates an object of the class GBSFactory.
 *
 * @param <createList> list of creatable solver objects
 *
 */
//------------------------------------------------------------------------------
GBSFactory::GBSFactory(StringArray createList) :
   Factory(createList, Gmat::PROPAGATOR)
{
}


//------------------------------------------------------------------------------
//  GBSFactory(const GBSFactory& fact)
//------------------------------------------------------------------------------
/**
 * This method creates an object of the class GBSFactory.  (copy constructor)
 *
 * @param <fact> the factory object to copy to "this" factory.
 */
//------------------------------------------------------------------------------
GBSFactory::GBSFactory(const GBSFactory& fact) :
    Factory     (fact)
{
   if (creatables.empty())
   {
      creatables.push_back("GBS");
      creatables.push_back("BulirschStoerGMAT");
      creatables.push_back("BulirschStoerCorregido");
      creatables.push_back("RungeKutta89Contado");
      creatables.push_back("PrinceDormand78Contado");
      creatables.push_back("Euler");
      creatables.push_back("RK4");
   }
}


//------------------------------------------------------------------------------
//  CommandFactory& operator= (const CommandFactory& fact)
//------------------------------------------------------------------------------
/**
 * GBSFactory operator for the GBSFactory base class.
 *
 * @param <fact> the GBSFactory object that is copied.
 *
 * @return "this" GBSFactory with data set to match the input factory (fact).
 */
//------------------------------------------------------------------------------
GBSFactory& GBSFactory::operator=(const GBSFactory& fact)
{
   if (this != &fact)
   {
      Factory::operator=(fact);
   }

   return *this;
}


//------------------------------------------------------------------------------
// ~GBSFactory()
//------------------------------------------------------------------------------
/**
 * Destructor for the GBSFactory base class.
 */
//------------------------------------------------------------------------------
GBSFactory::~GBSFactory()
{
}
