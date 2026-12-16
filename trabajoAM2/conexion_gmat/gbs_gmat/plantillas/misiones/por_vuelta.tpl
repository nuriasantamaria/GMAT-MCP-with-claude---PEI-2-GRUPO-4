%  Una fila en cada perigeo durante $dias dias, con las tasas teoricas de J2.
Create Variable mu radio j2 t0 a0 e0 i0 n0 p0 f0 ci si Wdot_teo wdot_teo t_dias limite
Create ReportFile PorVuelta;
PorVuelta.Filename = 'por_vuelta.txt';
PorVuelta.WriteHeaders = true;
PorVuelta.Precision = 16;

BeginMissionSequence;
$tasas_j2
Report PorVuelta t_dias Sat.EarthMJ2000Eq.RAAN Sat.EarthMJ2000Eq.AOP Sat.Earth.ECC Sat.EarthMJ2000Eq.INC Sat.Earth.RadPer Wdot_teo wdot_teo;
While t_dias < limite;
   Propagate Prop(Sat) {Sat.Periapsis};
   t_dias = Sat.A1ModJulian - t0;
   Report PorVuelta t_dias Sat.EarthMJ2000Eq.RAAN Sat.EarthMJ2000Eq.AOP Sat.Earth.ECC Sat.EarthMJ2000Eq.INC Sat.Earth.RadPer Wdot_teo wdot_teo;
EndWhile;
