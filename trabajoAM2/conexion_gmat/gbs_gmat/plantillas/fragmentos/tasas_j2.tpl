%  Tasas seculares de J2 con los elementos iniciales que da GMAT, en grados/dia:
%  Wdot = -1.5 n J2 (R/p)^2 cos i,  wdot = 0.75 n J2 (R/p)^2 (4 - 5 sin^2 i)
mu = $mu;
radio = $radio;
j2 = $j2;
t0 = Sat.A1ModJulian;
a0 = Sat.Earth.SMA;
e0 = Sat.Earth.ECC;
i0 = DegToRad(Sat.EarthMJ2000Eq.INC);
n0 = sqrt(mu/(a0*a0*a0));
p0 = a0*(1 - e0*e0);
f0 = n0*j2*(radio/p0)*(radio/p0);
ci = cos(i0);
si = sin(i0);
Wdot_teo = -1.5*f0*ci;
wdot_teo = 0.75*f0*(4 - 5*si*si);
Wdot_teo = RadToDeg(Wdot_teo);
wdot_teo = RadToDeg(wdot_teo);
Wdot_teo = Wdot_teo*86400;
wdot_teo = wdot_teo*86400;
limite = $dias;
t_dias = 0;
