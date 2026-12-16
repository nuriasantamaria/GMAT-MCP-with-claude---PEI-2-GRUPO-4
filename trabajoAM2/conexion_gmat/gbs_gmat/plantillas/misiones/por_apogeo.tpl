%  Una fila en cada apogeo durante $dias dias: posicion sobre la Tierra.
Create Variable mu radio j2 t0 a0 e0 i0 n0 p0 f0 ci si Wdot_teo wdot_teo t_dias limite
Create ReportFile PorApogeo;
PorApogeo.Filename = 'por_apogeo.txt';
PorApogeo.WriteHeaders = true;
PorApogeo.Precision = 16;

BeginMissionSequence;
$tasas_j2
While t_dias < limite;
   Propagate Prop(Sat) {Sat.Apoapsis};
   t_dias = Sat.A1ModJulian - t0;
   Report PorApogeo t_dias Sat.Earth.Longitude Sat.Earth.Latitude Sat.Earth.Altitude Sat.EarthMJ2000Eq.RAAN Sat.EarthMJ2000Eq.AOP;
EndWhile;
