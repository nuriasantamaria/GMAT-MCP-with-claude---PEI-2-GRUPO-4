%  Un registro por paso del integrador (solo para contar pasos de ida y de
%  vuelta; t_integrador_s no incluye esta escritura)
Create ReportFile Pasos;
Pasos.Filename = 'pasos.txt';
Pasos.Add = {Sat.A1ModJulian};
Pasos.WriteHeaders = true;
Pasos.Precision = 16;
