%  Nave auxiliar: en cada muestra se le asigna la anomalia verdadera de Kepler
Create Spacecraft SatKepler;
SatKepler.DateFormat = UTCGregorian;
SatKepler.Epoch = '$epoca';
SatKepler.CoordinateSystem = EarthMJ2000Eq;
SatKepler.DisplayStateType = Keplerian;
SatKepler.SMA = $sma;
SatKepler.ECC = $ecc;
SatKepler.INC = $inc;
SatKepler.RAAN = $raan;
SatKepler.AOP = $aop;
SatKepler.TA = $ta;
