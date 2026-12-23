"""FeurBot. Ce fichier passe avant tout le reste : il allège aiogram.

aiogram construit ses 634 modèles dès l'import : 130 Mo de mémoire, facturés chaque mois, pour quelques dizaines utilisés.
Ici chaque modèle se construit à son premier usage (`defer_build`, prévu par pydantic) : le bot tient dans deux fois moins.
Seulement avec la version vérifiée. Une autre se charge normalement, et `test_aiogram_allege` le signale.
"""

import sys
from importlib.metadata import version

import pydantic

CHECKED = "3.31.0"

if version("aiogram") == CHECKED and "aiogram" not in sys.modules:
    _build = vars(pydantic.BaseModel)["model_rebuild"]
    pydantic.BaseModel.model_rebuild = classmethod(lambda cls, **options: None)
    try:
        import aiogram.methods
        import aiogram.types
    finally:
        pydantic.BaseModel.model_rebuild = _build
    # Les modules d'aiogram ne se connaissent qu'à travers cette construction : on leur donne les noms qu'elle aurait fournis
    _names = {name: getattr(aiogram.types, name) for name in aiogram.types.__all__}
    for _module in [module for name, module in sys.modules.items() if name.startswith(("aiogram.types.", "aiogram.methods."))]:
        for _name, _value in _names.items():
            vars(_module).setdefault(_name, _value)
