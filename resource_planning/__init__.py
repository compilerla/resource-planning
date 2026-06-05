from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("resource_planning")
except PackageNotFoundError:
    # package is not installed
    pass


VERSION = __version__
