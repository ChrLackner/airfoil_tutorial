from ngapp import AppConfig
from . import __version__, AirfoilChallenge

_DESCRIPTION = "App descrition shown in preview"

config = AppConfig(
    name="Airfoil Tutorial",
    version = __version__,
    python_class=AirfoilChallenge,
    frontend_pip_dependencies=["ngsolve", "ngsolve_webgpu", "ngsolve_gui"],
    description=_DESCRIPTION,
)
    
