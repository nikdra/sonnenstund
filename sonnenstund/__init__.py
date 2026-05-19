from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("sonnenstund")
except PackageNotFoundError:  # noqa
    # package is not installed
    pass
