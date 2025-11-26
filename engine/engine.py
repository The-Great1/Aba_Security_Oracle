import pandas as pd
import geopandas as gpd
from .clustering import cluster_threats
from .gaps import create_police_coverage, find_gaps
from .routes import find_escape_routes

def run_full_analysis(query=None):
    incidents = pd.read_csv('./data/incidents.csv')
    police = pd.read_csv('./data/police.csv')
    incidents_gdf = gpd.GeoDataFrame(incidents, geometry=gpd.points_from_xy(incidents.lon, incidents.lat), crs="EPSG:4326")
    clustered, summary, centers = cluster_threats(incidents)
    coverage = create_police_coverage(police)
    gaps = find_gaps(incidents_gdf, coverage)
    hotspots = summary.nlargest(3, 'count')[['lat', 'lon']].values.tolist() if 'lat' in summary.columns else []
    routes = find_escape_routes(hotspots)
    return {'gaps': gaps, 'routes': routes, 'summary': summary.to_dict()}