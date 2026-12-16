%  Ida y vuelta: N dias hacia delante y vuelta a la epoca inicial. El script
%  corrige el desfase de la epoca de parada con r0 + v0 dt y calcula el error.
%  En la ida tambien se compara con Kepler (solo tiene sentido en dos cuerpos) y
%  se reporta el estado final, para compararlo con una propagacion de
%  referencia mas precisa (estudio E3).
$kepler_recursos
Create Variable t0 x0 y0 z0 vx0 vy0 vz0 dt_parada_s dx dy dz dvx dvy dvz err_r_km err_v_kms
Create ReportFile Ida;
Ida.Filename = 'ida.txt';
Ida.WriteHeaders = true;
Ida.Precision = 16;
Create ReportFile IdaVuelta;
IdaVuelta.Filename = 'ida_vuelta.txt';
IdaVuelta.WriteHeaders = true;
IdaVuelta.Precision = 16;
$pasos_recurso

BeginMissionSequence;
t0 = Sat.UTCModJulian;
x0 = Sat.EarthMJ2000Eq.X;
y0 = Sat.EarthMJ2000Eq.Y;
z0 = Sat.EarthMJ2000Eq.Z;
vx0 = Sat.EarthMJ2000Eq.VX;
vy0 = Sat.EarthMJ2000Eq.VY;
vz0 = Sat.EarthMJ2000Eq.VZ;
$kepler_inicio
Propagate Prop(Sat) {Sat.ElapsedDays = $dias};
$kepler_muestra
Report Ida Sat.A1ModJulian Sat.Earth.SMA Sat.Earth.ECC err_kepler_r_km err_kepler_v_kms Sat.EarthMJ2000Eq.X Sat.EarthMJ2000Eq.Y Sat.EarthMJ2000Eq.Z Sat.EarthMJ2000Eq.VX Sat.EarthMJ2000Eq.VY Sat.EarthMJ2000Eq.VZ;
Propagate BackProp Prop(Sat) {Sat.UTCModJulian = t0};
dt_parada_s = (Sat.UTCModJulian - t0)*86400;
dx = Sat.EarthMJ2000Eq.X - x0 - vx0*dt_parada_s;
dy = Sat.EarthMJ2000Eq.Y - y0 - vy0*dt_parada_s;
dz = Sat.EarthMJ2000Eq.Z - z0 - vz0*dt_parada_s;
dvx = Sat.EarthMJ2000Eq.VX - vx0;
dvy = Sat.EarthMJ2000Eq.VY - vy0;
dvz = Sat.EarthMJ2000Eq.VZ - vz0;
err_r_km = sqrt(dx*dx + dy*dy + dz*dz);
err_v_kms = sqrt(dvx*dvx + dvy*dvy + dvz*dvz);
Report IdaVuelta dt_parada_s err_r_km err_v_kms;
