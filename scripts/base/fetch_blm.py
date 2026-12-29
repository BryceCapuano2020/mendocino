from common import arcgis

BLM = "https://gis.blm.gov/arcgis/rest/services"

arcgis("blm_sma", f"{BLM}/lands/BLM_Natl_SMA_LimitedScale/MapServer/1",
       fields="ADMIN_DEPT_CODE,ADMIN_AGENCY_CODE,ADMIN_UNIT_NAME", simplify=0.0001, size=500)
for layer, name in enumerate(["road_public", "road_limited", "trail_motor", "trail_motor_limited",
                              "trail_nonmotor", "trail_nonmech", "trail_unassessed", "trail_public"]):
    arcgis(f"blm_{name}", f"{BLM}/transportation/BLM_Natl_GTLF_Public_Display/MapServer/{layer}")
arcgis("blm_wilderness", f"{BLM}/lands/BLM_Natl_NLCS_WLD_WSA/MapServer/0", fields="NLCS_NAME,DESIG_DATE", simplify=0.0001)
arcgis("blm_wsa", f"{BLM}/lands/BLM_Natl_NLCS_WLD_WSA/MapServer/1", fields="NLCS_NAME", simplify=0.0001)
arcgis("blm_monument", f"{BLM}/lands/BLM_Natl_NLCS_NM_NCA_poly/MapServer/0", fields="NCA_NAME", simplify=0.0001)
arcgis("blm_acec", f"{BLM}/lands/BLM_Natl_ACEC/MapServer/0", fields="ACEC_NAME", simplify=0.0001)
