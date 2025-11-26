import osmnx as ox
import networkx as nx


G = ox.load_graphml('./data/aba_roads.graphml')


def find_escape_routes(hotspots):
    routes = []
    border_latlon = (5.0, 7.0)  # Example border
    border_node = ox.nearest_nodes(G, border_latlon[1], border_latlon[0])
    for lat, lon in hotspots:
        start = ox.nearest_nodes(G, lon, lat)
        try:
            path = nx.shortest_path(G, start, border_node, weight='length')
            coords = [(G.nodes[n]['y'], G.nodes[n]['x']) for n in path]
            routes.append(coords)
        except:
            pass
    return routes