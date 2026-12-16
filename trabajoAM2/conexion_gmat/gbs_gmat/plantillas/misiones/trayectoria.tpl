%  Trayectoria para la interfaz 3D: una fila por paso del integrador (como
%  por_paso: no cambia la integracion; escribe en disco en cada paso, asi que
%  no usar para medir tiempos). Estado inercial (EarthMJ2000Eq) para la orbita
%  3D y estado fijo a la Tierra (EarthFixed, transformado por GMAT) para la
%  traza terrestre. RA - Longitude da el giro de la Tierra en la vista inercial; el Sol, la iluminacion.
Create ReportFile Trayectoria;
Trayectoria.Filename = 'trayectoria.txt';
Trayectoria.Add = {Sat.UTCModJulian, Sat.ElapsedSecs, Sat.EarthMJ2000Eq.X, Sat.EarthMJ2000Eq.Y, Sat.EarthMJ2000Eq.Z, Sat.EarthMJ2000Eq.VX, Sat.EarthMJ2000Eq.VY, Sat.EarthMJ2000Eq.VZ, Sat.EarthFixed.X, Sat.EarthFixed.Y, Sat.EarthFixed.Z, Sat.EarthFixed.VX, Sat.EarthFixed.VY, Sat.EarthFixed.VZ, Sat.Earth.Latitude, Sat.Earth.Longitude, Sat.Earth.Altitude, Sat.EarthMJ2000Eq.RA, Sat.Earth.TA, Sat.RMAG, Sun.EarthMJ2000Eq.X, Sun.EarthMJ2000Eq.Y, Sun.EarthMJ2000Eq.Z};
Trayectoria.WriteHeaders = true;
Trayectoria.Precision = 16;

BeginMissionSequence;
Propagate Prop(Sat) {Sat.ElapsedDays = $dias};
