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
// Developed jointly by NASA/GSFC and Thinking Systems, Inc. under contract
// number NNG06CA54C
//
// Author: Darrel Conway
// Created: 2012/06/14
//
/**
 * Declaration code for the GBSFactory class, which creates
 * propagators that are not part of the core GMAT system.
 */
//------------------------------------------------------------------------------


#ifndef GBSFactory_hpp
#define GBSFactory_hpp


#include "GBSDefs.hpp"
#include "Factory.hpp"


/**
 * GBSFactory is a factory plug-in that creates Propagator objects
 * for use in GMAT's propagation subsystem.
 */
class PROPAGATOR_API GBSFactory : public Factory
{
public:
   virtual GmatBase* CreateObject(const std::string &ofType,
                                const std::string &withName /* = "" */);
   virtual Propagator* CreatePropagator(const std::string &ofType,
                                const std::string &withName /* = "" */);

   // default constructor
   GBSFactory();
   // constructor
   GBSFactory(StringArray createList);
   // copy constructor
   GBSFactory(const GBSFactory& fact);
   // assignment operator
   GBSFactory& operator=(const GBSFactory& fact);

   virtual ~GBSFactory();

};

#endif // GBSFactory_hpp
