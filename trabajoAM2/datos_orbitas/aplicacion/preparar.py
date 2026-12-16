"""Aplicacion: una Molniya que da servicio a Madrid. Escribe los scripts de GMAT.

Solo escribe texto: todo lo fisico lo calcula GMAT al ejecutar los scripts.

Paso 1 (sin argumentos): escribe datos_orbitas/aplicacion/a1_disenar_semieje.script, que
busca con el targeter de GMAT el semieje con el que la traza no deriva.

    python datos_orbitas\\aplicacion\\preparar.py

Paso 2 (con el semieje que da el paso 1): escribe los cuatro scripts del ano de
servicio (GBS y PD78, a 1e-9 y 1e-11) y el de la GUI.

    python datos_orbitas\\aplicacion\\preparar.py --sma 26xxx.xxxxxx

Los scripts se ejecutan con la herramienta ejecutar_script del MCP (o con
gbs_gmat.ejecutor); las salidas van a resultados/scripts/<script>/.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from string import Template

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "conexion_gmat"))
from gbs_gmat import rutas  # noqa: E402

AQUI = rutas.APLICACION
TRABAJO = rutas.TRABAJO

# Orbita de partida: la Molniya del catalogo con RAAN = 270 (E5: el perigeo no
# baja en 2 anos) y el apogeo, en la epoca del catalogo, sobre el Atlantico al
# oeste de la Peninsula. El semieje lo fija el paso 1.
ORBITA = dict(epoca="01 Jan 2000 12:00:00.000", sma_inicial=26561.76, ecc=0.74,
              inc=63.4349, raan=270.0, aop=270.0, ta=0.0)
DIAS_SERVICIO = 365
ELEVACION_MIN = 10.0
VARIANTES = [("GBS", "GBS", 1e-9), ("GBS", "GBS", 1e-11),
             ("PD78", "PrinceDormand78Contado", 1e-9), ("PD78", "PrinceDormand78Contado", 1e-11)]

COMUN = Template("""\
Create Spacecraft Sat;
Sat.DateFormat = UTCGregorian;
Sat.Epoch = '$epoca';
Sat.CoordinateSystem = EarthMJ2000Eq;
Sat.DisplayStateType = Keplerian;
Sat.SMA = $sma;
Sat.ECC = $ecc;
Sat.INC = $inc;
Sat.RAAN = $raan;
Sat.AOP = $aop;
Sat.TA = $ta;

Create GroundStation Madrid;
Madrid.CentralBody = Earth;
Madrid.StateType = Spherical;
Madrid.HorizonReference = Ellipsoid;
Madrid.Location1 = 40.4168;      % latitud (grados N)
Madrid.Location2 = 356.2962;     % longitud (grados E) = -3.7038
Madrid.Location3 = 0.667;        % altitud (km)
Madrid.MinimumElevationAngle = $elevacion;

%  Modelo completo: JGM3 20x20 + Sol + Luna
Create ForceModel FM;
FM.CentralBody = Earth;
FM.PrimaryBodies = {Earth};
FM.GravityField.Earth.Degree = 20;
FM.GravityField.Earth.Order = 20;
FM.GravityField.Earth.PotentialFile = 'JGM3.cof';
FM.PointMasses = {Sun, Luna};
FM.Drag = None;
FM.SRP = Off;
FM.ErrorControl = RSSStep;

Create Propagator Prop;
Prop.Type = $tipo;
Prop.FM = FM;
Prop.InitialStepSize = 60;
Prop.Accuracy = $accuracy;
Prop.MinStep = 0.001;
Prop.MaxStep = $paso_max;
Prop.MaxStepAttempts = 50;
Prop.StopIfAccuracyIsViolated = false;
""")

DISENO = Template("""\
%  APLICACION, paso 1: semieje con el que la traza de la Molniya no deriva.
%  Generado por datos_orbitas/aplicacion/preparar.py; no editar a mano.
%
%  Con el semieje kepleriano de medio dia sidereo (26561.76 km) el apogeo
%  deriva ~1.4 grados hacia el oeste en cada vuelta (E6): con J2 el periodo
%  real es mas largo. El targeter de GMAT cambia el semieje inicial hasta que
%  el apogeo vuelve a la misma longitud 20 vueltas (unos 10 dias) despues.
%  Modelo completo y nuestro GBS a 1e-11.

$comun
Create DifferentialCorrector DC;
DC.ShowProgress = true;
DC.ReportStyle = Normal;
DC.ReportFile = 'targeter.txt';
DC.MaximumIterations = 25;
DC.DerivativeMethod = ForwardDifference;
DC.Algorithm = NewtonRaphson;

Create Variable sma_v sma_sol lon0 lat0 lon_f deriva
Create ReportFile Diseno;
Diseno.Filename = 'diseno.txt';
Diseno.WriteHeaders = true;
Diseno.Precision = 16;

BeginMissionSequence;
Target DC {SolveMode = Solve, ExitMode = SaveAndContinue};
   Vary DC(sma_v = $sma, {Perturbation = 0.01, Lower = 26300, Upper = 26800, MaxStep = 50});
   Sat.SMA = sma_v;
   sma_sol = sma_v;
   Propagate Prop(Sat) {Sat.Apoapsis};
   lon0 = Sat.Earth.Longitude;
   lat0 = Sat.Earth.Latitude;
   Propagate Prop(Sat) {Sat.ElapsedDays = 9.9};
   Propagate Prop(Sat) {Sat.Apoapsis};
   lon_f = Sat.Earth.Longitude;
   deriva = lon_f - lon0;
   If deriva > 180;
      deriva = deriva - 360;
   EndIf;
   If deriva < -180;
      deriva = deriva + 360;
   EndIf;
   Achieve DC(deriva = 0, {Tolerance = 0.001});
EndTarget;
Report Diseno sma_sol lon0 lat0 lon_f deriva;
""")

SERVICIO = Template("""\
%  APLICACION, paso 2: un ano de servicio a Madrid con $nombre a $accuracy.
%  Generado por datos_orbitas/aplicacion/preparar.py; no editar a mano.
%
%  Semieje del paso 1 (traza sin deriva). Modelo completo. GMAT calcula:
%   - contactos_madrid.txt: ventanas en que Madrid ve el satelite por encima
%     de $elevacion grados (ContactLocator, al final de la ejecucion);
%   - por_apogeo.txt: una fila en cada apogeo (longitud, latitud, altura del
%     perigeo y elementos).

$comun
Create ContactLocator Visibilidad;
Visibilidad.Target = Sat;
Visibilidad.Filename = 'contactos_madrid.txt';
Visibilidad.Observers = {Madrid};
Visibilidad.StepSize = 60;
Visibilidad.UseEntireInterval = true;
Visibilidad.UseLightTimeDelay = false;
Visibilidad.UseStellarAberration = false;
Visibilidad.WriteReport = true;
Visibilidad.RunMode = Automatic;

Create Variable t0 t_dias h_perigeo
Create ReportFile PorApogeo;
PorApogeo.Filename = 'por_apogeo.txt';
PorApogeo.WriteHeaders = true;
PorApogeo.Precision = 16;

BeginMissionSequence;
t0 = Sat.A1ModJulian;
While t_dias < $dias;
   Propagate Prop(Sat) {Sat.Apoapsis};
   t_dias = Sat.A1ModJulian - t0;
   h_perigeo = Sat.Earth.RadPer - 6378.1363;
   Report PorApogeo t_dias Sat.Earth.Longitude Sat.Earth.Latitude Sat.Earth.Altitude h_perigeo Sat.Earth.SMA Sat.Earth.ECC Sat.EarthMJ2000Eq.INC Sat.EarthMJ2000Eq.RAAN Sat.EarthMJ2000Eq.AOP;
EndWhile;
""")

GUI = Template("""\
%  APLICACION, para ver: la Molniya disenada (semieje del paso 1) y Madrid,
%  2 dias con el modelo completo y el GBS. Generado por datos_orbitas/aplicacion/preparar.py.
%  python gui\\abrir_gui.py gui\\servicio_madrid.script

$comun
Create GroundTrackPlot Traza;
Traza.Add = {Sat, Madrid};
Traza.CentralBody = Earth;
Traza.DataCollectFrequency = 1;
Traza.UpdatePlotFrequency = 50;
Traza.NumPointsToRedraw = 0;
Traza.ShowPlot = true;

Create OrbitView Vista3D;
Vista3D.Add = {Sat, Earth};
Vista3D.CoordinateSystem = EarthFixed;
Vista3D.ViewPointReference = Earth;
Vista3D.ViewPointVector = [60000 -60000 60000];
Vista3D.ViewDirection = Earth;

BeginMissionSequence;
Propagate Prop(Sat) {Sat.ElapsedDays = 2};
""")


def comun(sma: float, tipo: str, accuracy: float, paso_max: float) -> str:
    return COMUN.substitute(ORBITA, sma=f"{sma:.6f}", tipo=tipo, accuracy=f"{accuracy:g}",
                            paso_max=f"{paso_max:g}", elevacion=f"{ELEVACION_MIN:g}")


def etiqueta(accuracy: float) -> str:
    return f"{accuracy:.0e}".replace("e-", "em").replace("+", "")


def escribir(ruta: Path, texto: str) -> None:
    ruta.write_text(texto, encoding="utf-8")
    print(f"escrito {ruta.relative_to(TRABAJO)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sma", type=float, help="semieje del paso 1 (km); sin el, solo el paso 1")
    args = p.parse_args()

    escribir(AQUI / "a1_disenar_semieje.script",
             DISENO.substitute(comun=comun(ORBITA["sma_inicial"], "GBS", 1e-11, 2700),
                               sma=ORBITA["sma_inicial"]))
    if args.sma is None:
        print("Ejecuta a1_disenar_semieje.script y vuelve con --sma <sma_sol de diseno.txt>.")
        return
    for nombre, tipo, acc in VARIANTES:
        escribir(AQUI / f"a2_servicio_{nombre}_{etiqueta(acc)}.script",
                 SERVICIO.substitute(comun=comun(args.sma, tipo, acc, 2700), nombre=nombre,
                                     accuracy=f"{acc:g}", elevacion=f"{ELEVACION_MIN:g}",
                                     dias=DIAS_SERVICIO))
    escribir(rutas.GUI / "servicio_madrid.script",
             GUI.substitute(comun=comun(args.sma, "GBS", 1e-11, 300)))


if __name__ == "__main__":
    main()
