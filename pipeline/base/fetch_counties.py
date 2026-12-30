from common import arcgis

arcgis("counties", "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1",
       fields="NAME,STATE", simplify=0.0001)
