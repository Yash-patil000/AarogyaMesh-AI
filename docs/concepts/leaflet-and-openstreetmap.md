# Leaflet & OpenStreetMap Concepts

## 1. What Are Leaflet and OpenStreetMap?
**Leaflet** (`react-leaflet`) is a lightweight open-source interactive mapping library; **OpenStreetMap (OSM)** provides community-maintained map tiles without paid API keys.

## 2. Why Use Leaflet + OSM?
- Zero paid map API keys or billing lock-in.
- Clean support for custom status markers (`L.divIcon`), search-radius `Circle` overlays, straight-line `Polyline` indicators, and interactive `Popup` cards.

## 3. How It Works in `FacilityMap.tsx`
- Centers on Chhatrapati Sambhajinagar (`[19.868, 75.335]`) and plots all 14 fictional facilities returned by `/api/v1/facilities`.
- Colors markers green/amber/red by `operational_status` and highlights `recommended_facility_id` (purple ring) and `alternative_facilities` (cyan ring).
- Handles `tileerror` gracefully by displaying an offline fallback notice while keeping facility markers and the directory list functional.

## 4. Real-World Use Cases
- Public-health geospatial visualization and disaster-relief resource mapping.
- Open-source logistics and regional infrastructure dashboards.
