from common import arcgis

arcgis("fires", "https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/California_Historic_Fire_Perimeters/FeatureServer/0",
       fields="YEAR_,FIRE_NAME,GIS_ACRES,CAUSE,ALARM_DATE,COMPLEX_NAME,AGENCY,UNIT_ID", simplify=0.0001, size=500)
