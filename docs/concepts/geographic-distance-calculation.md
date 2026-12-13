# Geographic Distance Calculation (Haversine Formula)

## 1. What Is the Haversine Formula?
The **Haversine formula** computes the shortest great-circle distance across a sphere (Earth radius $R = 6371\text{ km}$) between two WGS84 `(latitude, longitude)` pairs:

$$a = \sin^2\left(\frac{\Delta\phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta\lambda}{2}\right), \qquad d = 2R \cdot \text{atan2}(\sqrt{a}, \sqrt{1-a})$$

## 2. Implementation in AarogyaMesh AI
- Implemented in [backend/app/services/geo_service.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/geo_service.py) (`haversine_km`, `resolve_origin_coordinates`).
- Supports both explicit coordinates (`origin_lat`, `origin_lng`) and Chhatrapati Sambhajinagar locality lookup (`CIDCO N-1`, `Jalna Road`, `Waluj MIDC`, `Garkheda`, `Kranti Chowk`, etc.).

## 3. Important Limitation
Every API response explicitly labels `distance_km` via `distance_method` as a **straight-line Haversine estimate in kilometers**, **not** live road-network travel distance or traffic ETA.

## 4. Real-World Use Cases
- Fast first-pass spatial radius filtering (`max_radius_km`) before expensive road-routing API calls.
- Geolocation clustering and fallback proximity ranking in offline/controlled simulation environments.
