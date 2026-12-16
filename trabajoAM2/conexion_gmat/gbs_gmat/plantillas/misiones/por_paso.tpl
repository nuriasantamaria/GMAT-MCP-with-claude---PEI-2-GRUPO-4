%  Una fila por paso del integrador (escribe en disco en cada paso: no usar
%  para medir tiempos).
Create ReportFile PorPaso;
PorPaso.Filename = 'por_paso.txt';
PorPaso.Add = {Sat.ElapsedSecs, Sat.Earth.TA, Sat.RMAG};
PorPaso.WriteHeaders = true;
PorPaso.Precision = 16;

BeginMissionSequence;
Propagate Prop(Sat) {Sat.ElapsedDays = $dias};
