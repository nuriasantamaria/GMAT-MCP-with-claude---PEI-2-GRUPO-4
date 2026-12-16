%  Error frente a Kepler cada $muestra_s s durante $dias dias. Cada muestra es
%  un Propagate nuevo (el integrador se reinicia con InitialStepSize).
$kepler_recursos
Create Variable t_dias limite
Create ReportFile Kepler;
Kepler.Filename = 'kepler.txt';
Kepler.WriteHeaders = true;
Kepler.Precision = 16;

BeginMissionSequence;
$kepler_inicio
limite = $dias - 1e-9;
t_dias = 0;
While t_dias < limite;
   Propagate Prop(Sat) {Sat.ElapsedSecs = $muestra_s};
$kepler_muestra
   t_dias = Sat.A1ModJulian - tk0;
   Report Kepler t_dias err_kepler_r_km err_kepler_v_kms Sat.Earth.SMA Sat.Earth.ECC Sat.EarthMJ2000Eq.AOP;
EndWhile;
