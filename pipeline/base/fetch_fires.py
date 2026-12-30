from common import arcgis
from firedata import SOURCE, SOURCES

source = SOURCES[SOURCE]
arcgis("fires", source["url"], fields=source["fields"], simplify=0.0001, size=500, where=source["where"])
