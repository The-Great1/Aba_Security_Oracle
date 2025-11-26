import geopandas as gpd
from shapely.ops import unary_union

def create_police_coverage(police_df, radius_km=1.0):
    gdf = gpd.GeoDataFrame(police_df, geometry=gpd.points_from_xy(police_df.lon, police_df.lat), crs="EPSG:4326")
    gdf_m = gdf.to_crs(epsg=32633)
    gdf_m['buffer'] = gdf_m.geometry.buffer(radius_km * 1000)
    coverage_m = unary_union(gdf_m['buffer'])
    coverage_gs = gpd.GeoSeries([coverage_m], crs=gdf_m.crs)
    coverage = coverage_gs.to_crs("EPSG:4326")[0]
    return coverage

def find_gaps(incidents_gdf, coverage):
    gaps = [{'lat': row.lat, 'lon': row.lon, 'type': row.type} for _, row in incidents_gdf.iterrows() if not coverage.contains(row.geometry)]
    return gaps