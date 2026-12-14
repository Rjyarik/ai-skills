---
name: "location-imagery-scout"
description: "Find a property's real location and gather satellite, aerial and street-level imagery plus sun direction, to brief realistic drone and exterior shots or AI image prompts."
---

# Location imagery scout

Use when a property, venue or shooting location must be pinned to real coordinates and its surroundings described from real imagery (layout, neighbours, water, roads, orientation, light) - typically before writing prompts for drone fly-overs, exteriors or establishing shots.

## Rules
- Before opening a browser, starting any paid service or running heavy tools, describe what will run and get the user's consent.
- Never present a guess as fact: mark which building is the target as confirmed or assumed, and say what the assumption rests on.
- Imagery is for layout and reference. Generated images must not change the real property; say so in every prompt.
- Aerials can be years old. When an aerial and the agency's own photos disagree (e.g. solar panels on the roof), the listing photos win: keep what they show, and tell the user about the difference instead of removing or adding features.

## Steps
1. **Pin the location.** Take coordinates from the user (Google Maps share link, pin, address). If there are no coordinates, start from the place name and the listing photos: web-search the listing (agency site, portals, the caption's place names, island or district names), read clues in the photos (river, hills, landmarks, house style, number plates of the region, shop signs), geocode the candidate area, then scan it on satellite view for buildings matching the photos. Record lat, lon, place names, country/region.
2. **Identify the exact building.** Match listing photos to the map: roof shape and colour, solar panels, pools, decks, trees, water, embankments, what is visible behind the house in the photos (hills, towers). If not certain, list the candidates and ask the user to confirm.
3. **Collect imagery links** (replace LAT, LON):
   - Google Maps satellite: https://www.google.com/maps/@LAT,LON,150m/data=!3m1!1e3
   - Google Street View at the point: https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=LAT,LON (private ground often has no coverage; try nearby public roads and riverbanks)
   - Esri World Imagery Wayback, dated versions since 2014: https://livingatlas.arcgis.com/wayback/ (version name = publish date, not capture date)
   - Bing Maps aerial: https://www.bing.com/maps?cp=LAT~LON&lvl=19&style=a
   - Apple Maps satellite: https://maps.apple.com/?ll=LAT,LON&t=k&z=18
   - Copernicus Browser, Sentinel-2 (freshest free imagery, every few days, but 10 m/pixel: season, water, vegetation only): https://browser.dataspace.copernicus.eu/ (free account)
   - France: Geoportail IGN orthophoto 20 cm, open licence: https://www.geoportail.gouv.fr/carte?c=LON,LAT&z=19&l0=ORTHOIMAGERY.ORTHOPHOTOS::GEOPORTAIL:OGC:WMTS(1)&permalink=yes ; history: https://remonterletemps.ign.fr/ ; check the capture date per department/commune.
   - Other countries: look for the national orthophoto portal (e.g. PNOA/IGN Espana CNIG, Geoportal Italy, etc.) - usually more detailed and better dated than global basemaps.
   - Paid, near real-time: Planet (~3 m daily), Pleiades Neo / Maxar (30 cm, archive or tasking). Offer only if the user wants to pay.
   Be explicit: there is no free real-time satellite imagery at house-level detail.
4. **Capture several angles.** For the target building take at least: straight top-down (satellite / orthophoto, close and wide), oblique 3D views from 3-4 sides (Google Earth 3D, Apple Maps Flyover, Bing bird's eye where available), a wide establishing view with the surroundings (water, hills, village), and street-level views from the nearest public roads or riverbanks. Note for each the compass direction the camera looks. These become layout references for drone shots (establishing, low over water, top-down roof, descent). Workspace shells usually cannot reach map tile servers. With consent, use the user's browser (Claude in Chrome or the built-in browser) to open each source at the location, screenshot the view, and note the capture date the source shows. Save captures next to the project files with source and date in the file name.
5. **Sun and light.** Compute sun azimuth and elevation for the location and the shooting season with `astral` (pip install astral): one hour and 20 minutes before sunset, and after sunrise. Translate to frame directions for each planned camera position (e.g. camera facing north at golden hour in October: sun from frame left).
6. **Write the location brief** (in the user's doc or reply):
   - place, coordinates, what surrounds the property (water, roads, neighbours, shared amenities, landmarks) by compass direction;
   - which building is the target and how certain;
   - light table by time of day;
   - sources table: source, what it shows, capture date, access/cost.
7. **Use it in prompts.** For every exterior or drone prompt: real place name and surroundings by direction, camera position by compass bearing and distance/height, sun direction from the computed azimuth, and "use the satellite screenshot as LAYOUT reference only, keep the property exactly as in the photos".