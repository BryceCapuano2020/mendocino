from common import arcgis

BLM = "https://gis.blm.gov/arcgis/rest/services"

arcgis("blm_sma", f"{BLM}/lands/BLM_Natl_SMA_LimitedScale/MapServer/1",
       fields="ADMIN_DEPT_CODE,ADMIN_AGENCY_CODE,ADMIN_UNIT_NAME", simplify=0.0001, size=500)
arcgis("blm_trail_public", f"{BLM}/transportation/BLM_Natl_GTLF_Public_Display/MapServer/7")
arcgis("blm_wilderness", f"{BLM}/lands/BLM_Natl_NLCS_WLD_WSA/MapServer/0", fields="NLCS_NAME,DESIG_DATE", simplify=0.0001)
