"""Datos de entrada de los casos: orbitas, modelos de fuerzas, integradores y
misiones. Solo datos: este modulo no calcula nada ni importa nada del paquete.

Todo es inmutable. Para variar una entrada se usa .con(**cambios), que
devuelve una copia:  ORBITAS["Molniya"].con(inc=62.0)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Any

# Constantes que el script usa como DATOS (GMAT no deja leer Earth.Mu ni
# Earth.EquatorialRadius en una Variable). mu y radio son los valores del
# propio GMAT R2026a; J2 es el dato del enunciado.
CONSTANTES: dict[str, float] = {
    "mu": 398600.4415,       # km^3/s^2
    "radio": 6378.1363,      # km
    "j2": 1.0826269e-3,
}

EPOCA = "01 Jan 2000 12:00:00.000"      # UTCGregorian, EarthMJ2000Eq


class _Copiable:
    def con(self, **cambios: Any):
        """Copia con algunos campos cambiados."""
        return replace(self, **cambios)


@dataclass(frozen=True)
class Orbita(_Copiable):
    nombre: str
    sma: float          # km
    ecc: float
    inc: float          # grados
    raan: float = 0.0
    aop: float = 0.0
    ta: float = 0.0


@dataclass(frozen=True)
class ModeloFuerzas(_Copiable):
    nombre: str                     # = fichero plantillas/fuerzas/<nombre>.tpl
    error_control: str = "RSSStep"


@dataclass(frozen=True)
class Integrador(_Copiable):
    tipo: str                       # Prop.Type
    accuracy: float = 1e-11
    paso_inicial: float = 60.0
    paso_min: float = 0.001
    paso_max: float = 2700.0
    intentos_max: int = 50
    fila_fija: int = -1             # FixedRow (solo GBS); -1 = desactivado
    paso_fijo: bool = False         # FixedStep (solo GBS)


@dataclass(frozen=True)
class Mision(_Copiable):
    nombre: str                     # = fichero plantillas/misiones/<nombre>.tpl
    informes: tuple[str, ...]       # ReportFile que escribe (sin .txt)
    muestra_s: float = 21600.0      # intervalo entre muestras (mision kepler)
    pasos: bool = False             # ida_vuelta: anade un ReportFile por paso

    @property
    def ficheros(self) -> tuple[str, ...]:
        """Todos los ReportFile del caso, incluido el de pasos si lo hay."""
        return self.informes + (("pasos",) if self.pasos else ())


@dataclass(frozen=True)
class Caso(_Copiable):
    orbita: Orbita
    fuerzas: ModeloFuerzas
    integrador: Integrador
    mision: Mision
    dias: float
    etiqueta: str = ""              # nombre de la carpeta; si falta, se compone
    epoca: str = EPOCA
    constantes: dict[str, float] = field(default_factory=lambda: dict(CONSTANTES))

    @property
    def nombre(self) -> str:
        if self.etiqueta:
            return self.etiqueta
        tol = f"{self.integrador.accuracy:.0e}".replace("-", "m")
        return (f"{self.orbita.nombre}_{self.fuerzas.nombre}_{self.integrador.tipo}"
                f"_{tol}{self._opciones()}_{self.mision.nombre}_{self.dias:g}d")

    def _opciones(self) -> str:
        """Sufijo con lo que el integrador cambia respecto a su entrada del
        catalogo (paso maximo, fila fija, paso fijo), para que dos casos que
        solo difieren en eso no compartan carpeta."""
        i = self.integrador
        base = INTEGRADORES.get(i.tipo, Integrador(i.tipo))
        s = ""
        if i.paso_max != base.paso_max:
            s += f"_max{i.paso_max:g}"
        if i.fila_fija >= 0:
            s += f"_k{i.fila_fija}"
        if i.paso_fijo:
            s += f"_H{i.paso_inicial:g}"
        return s

    def a_dict(self) -> dict[str, Any]:
        return asdict(self)

    def __hash__(self) -> int:       # constantes es un dict: hash por el nombre
        return hash(self.nombre)


ORBITAS: dict[str, Orbita] = {o.nombre: o for o in (
    Orbita("LEO", 7000.0, 0.0, 51.6),
    Orbita("Molniya", 26561.76, 0.74, 63.4349, aop=270.0),
    Orbita("Molniya_ecuatorial", 26561.76, 0.74, 63.4349),
    Orbita("Molniya_comparativa", 26600.0, 0.74, 63.4),      # la de la bateria antigua
    Orbita("SJ31", 27322.64, 0.6936, 63.4, aop=180.0),
    # La de la aplicacion: semieje del targeter de GMAT (datos_orbitas/aplicacion/a1), RAAN 270
    Orbita("Molniya_Madrid", 26420.568, 0.74, 63.4349, raan=270.0, aop=270.0),
    # Geoestacionario sobre la longitud de Madrid, para compararlo con la anterior:
    # en la epoca (1 ene 2000 12:00 UTC) el meridiano de Greenwich esta a 280,46 grados
    # (GMST), asi que 280,46 - 3,70 = 276,76 grados de longitud inercial
    Orbita("GEO_Madrid", 42164.17, 0.0, 0.0, ta=276.76),
)}

MODELOS: dict[str, ModeloFuerzas] = {m.nombre: m for m in (
    ModeloFuerzas("dos_cuerpos"),
    ModeloFuerzas("J2"),
    ModeloFuerzas("J2_sol_luna"),
    ModeloFuerzas("completo"),
)}

INTEGRADORES: dict[str, Integrador] = {i.tipo: i for i in (
    Integrador("GBS"),
    Integrador("BulirschStoerGMAT"),
    Integrador("BulirschStoerCorregido"),
    Integrador("RungeKutta89Contado"),
    Integrador("PrinceDormand78Contado"),
    Integrador("Euler", paso_inicial=10.0, paso_max=10.0),
    Integrador("RK4", paso_inicial=60.0, paso_max=60.0),
)}

MISIONES: dict[str, Mision] = {m.nombre: m for m in (
    Mision("ida_vuelta", ("ida", "ida_vuelta")),
    Mision("kepler", ("kepler",)),
    Mision("por_vuelta", ("por_vuelta",)),
    Mision("por_apogeo", ("por_apogeo",)),
    Mision("por_paso", ("por_paso",)),
    Mision("trayectoria", ("trayectoria",)),     # interfaz 3D (gui/interfaz)
)}
