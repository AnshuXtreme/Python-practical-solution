# Global Earthquake Monitor (USGS API)
import requests
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
PARAMS = {
    "format": "geojson",
    "starttime": "2026-10-01",
    "endtime": "2026-10-31",
    "minmagnitude": 4.5,
}

# Fallback GeoJSON (used only if the API cannot be reached)
FALLBACK = {"features": [
    {"properties": {"mag": 6.1, "place": "120 km SE of Tokyo, Japan", "time": 1759800000000, "tsunami": 0},
     "geometry": {"coordinates": [140.9, 34.8, 45.2]}},
    {"properties": {"mag": 4.8, "place": "40 km N of Pokhara, Nepal", "time": 1760200000000, "tsunami": 0},
     "geometry": {"coordinates": [84.0, 28.6, 12.0]}},
    {"properties": {"mag": 7.2, "place": "Kermadec Islands region", "time": 1760900000000, "tsunami": 1},
     "geometry": {"coordinates": [-177.8, -30.1, 350.0]}},
    {"properties": {"mag": 5.3, "place": "Andaman Islands, India region", "time": 1761300000000, "tsunami": 0},
     "geometry": {"coordinates": [93.1, 11.9, 88.0]}},
]}

# 1. Call the API (fall back to given data on failure)
try:
    response = requests.get(URL, params=PARAMS, timeout=15)
    response.raise_for_status()
    data = response.json()
    print("Data source: USGS API")
except requests.exceptions.RequestException as e:
    print(f"API not reachable ({type(e).__name__}). Using fallback data.")
    data = FALLBACK

# 2. Extract fields from nested GeoJSON
rows = []
for feature in data["features"]:
    props = feature["properties"]
    coords = feature["geometry"]["coordinates"]
    rows.append({
        "magnitude": props["mag"],
        "place": props["place"],
        "time": pd.to_datetime(props["time"], unit="ms"),   # ms -> datetime
        "longitude": coords[0],
        "latitude": coords[1],
        "depth": coords[2],                                  # depth = coordinates[2]
        "tsunami": props["tsunami"],
    })
df = pd.DataFrame(rows)

# 3. Classify magnitude and depth with pd.cut
df["mag_class"] = pd.cut(df["magnitude"], bins=[4.5, 5, 6, 7, float("inf")],
                         labels=["Light", "Moderate", "Strong", "Major"], right=False)
df["depth_class"] = pd.cut(df["depth"], bins=[0, 70, 300, float("inf")],
                           labels=["Shallow", "Intermediate", "Deep"], right=False)

print("\nTotal earthquakes:", len(df))
print(df.to_string(index=False))

strongest = df.loc[df["magnitude"].idxmax()]
print(f"\nStrongest: M{strongest['magnitude']} - {strongest['place']} on {strongest['time'].date()}")

region = df[df["place"].str.contains("India|Nepal", case=False, na=False)]
print("\nIndia/Nepal quakes:", len(region))
print(region[["magnitude", "place", "time"]].to_string(index=False))

print("\nQuakes per depth class:")
print(df.groupby("depth_class", observed=False).size())
print("\nQuakes per magnitude class:")
print(df.groupby("mag_class", observed=False).size())

# 4. Scatter 'map': size = magnitude, colour = depth
plt.figure(figsize=(10, 5))
sc = plt.scatter(df["longitude"], df["latitude"], s=df["magnitude"] ** 3,
                 c=df["depth"], cmap="viridis_r", alpha=0.7, edgecolors="k")
plt.colorbar(sc, label="Depth (km)")
plt.xlabel("Longitude"); plt.ylabel("Latitude")
plt.title("Earthquakes, Oct 2026 (size = magnitude, colour = depth)")
plt.xlim(-180, 180); plt.ylim(-90, 90); plt.grid(True, alpha=0.3)
plt.savefig("earthquake_map.png", dpi=150, bbox_inches="tight")
print("\nPlot saved as earthquake_map.png")
