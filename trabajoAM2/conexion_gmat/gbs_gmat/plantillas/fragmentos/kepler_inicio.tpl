mu = $mu;
dospi = DegToRad(360);
tk0 = Sat.A1ModJulian;
a0 = Sat.Earth.SMA;
e0 = Sat.Earth.ECC;
n0 = sqrt(mu/(a0*a0*a0));
M0 = DegToRad(Sat.Earth.MA);
