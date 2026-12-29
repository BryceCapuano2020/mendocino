from common import EDW, arcgis

LAYERS = [
    ("usfs_road", "RoadBasic_01/MapServer/0", None),
    ("usfs_road_closed", "RoadBasic_01/MapServer/1", None),
    ("mvum_road", "MVUM_01/MapServer/1", None),
    ("mvum_trail", "MVUM_01/MapServer/2", None),
    ("usfs_trail", "TrailNFSPublish_01/MapServer/0", None),
    ("usfs_recsite", "InfraRecreationSites_01/MapServer/0", None),
    ("usfs_forest", "ForestSystemBoundaries_01/MapServer/1", 0.0001),
    ("usfs_district", "RangerDistricts_01/MapServer/1", 0.0001),
    ("usfs_ownership", "BasicOwnership_02/MapServer/0", 0.0001),
    ("usfs_wilderness", "Wilderness_02/MapServer/0", 0.0001),
    ("usfs_wsr", "WildScenicRiver_01/MapServer/0", 0.0001),
    ("usfs_ira", "InventoriedRoadlessAreas2001_01/MapServer/0", 0.0001),
    ("usfs_sima", "SpecialInterestManagementArea_01/MapServer/0", 0.0001),
    ("usfs_section", "Section_01/MapServer/0", 0.00005),
    ("usfs_township", "Township_01/MapServer/0", 0.00005),
]

for name, path, simplify in LAYERS:
    arcgis(name, f"{EDW}/EDW_{path}", simplify=simplify)
