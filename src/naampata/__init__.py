"""Read Bihar surname counts and recorded jati distributions."""

from importlib.metadata import version

from naampata.population import Population

__version__ = version("naampata")
__all__ = ["Population", "__version__"]
