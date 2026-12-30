from area import SETTINGS
from common import RAW, arcgis, save

NPS = "https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/NPS_Land_Resources_Division_Boundary_and_Tract_Data_Service/FeatureServer/2"
WILD = "https://services1.arcgis.com/ERdCHt0sNM6dENSD/arcgis/rest/services/Wilderness_Areas_in_the_United_States/FeatureServer/0"
HOLDINGS = {"cpad": "https://services2.arcgis.com/Uq9r85Potqm3MfRV/arcgis/rest/services/CPAD_Holdings_wm/FeatureServer/0"}

arcgis("nps_boundary", NPS, fields="UNIT_CODE,UNIT_NAME,UNIT_TYPE", simplify=0.00005)
arcgis("wilderness", WILD, simplify=0.00005)
if "holdings" in SETTINGS:
    arcgis("holdings", HOLDINGS[SETTINGS["holdings"]], fields="UNIT_NAME,AGNCY_NAME,AGNCY_LEV,LAND_WATER", simplify=0.00003)
else:
    save(RAW / "holdings.geojson", {"type": "FeatureCollection", "features": []})
