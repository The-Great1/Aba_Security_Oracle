import numpy as np
from sklearn.cluster import KMeans
import pandas as pd

def cluster_threats(incidents_df, n_clusters=5):
    coords = incidents_df[['lat', 'lon']].values
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    incidents_df['cluster'] = kmeans.fit_predict(coords)
    centers = kmeans.cluster_centers_
    summary = incidents_df.groupby('cluster').agg(
        count=('type', 'count'),
        dominant_crime=('type', lambda x: x.mode()[0] if not x.empty else 'Unknown'),
        lat=('lat', 'mean'),
        lon=('lon', 'mean')
    )
    return incidents_df, summary, centers