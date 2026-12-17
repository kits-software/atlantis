# RC2911 summit catalogue audit — 2026-08-23

## Outcome

RC2911 does **not** currently corroborate the frozen Spartel summit. The official
NCEI measurement catalogue returns zero RC2911 trackline points throughout the
rectangle enclosing the one-kilometre summit circle. The earlier approximately
126 m “crossing” was created by interpolating along a sparse MGDS display line,
not by locating a measurement.

The exact [NCEI bathymetry query](https://www.ngdc.noaa.gov/next-catalogs/rest/trackline/catalog/extents?surveyIds=RC2911&geometry=-5.991658067,35.898847517,-5.969501933,35.916872470&surveyTypes=Bathymetry&format=M77T&includeAncillary=false)
returned:

```json
{"pointCount":0,"pointSize":0,"fileCount":0,"fileSize":0}
```

The matching [survey-membership query](https://www.ngdc.noaa.gov/next-catalogs/rest/trackline/catalog/survey?surveyIds=RC2911&geometry=-5.991658067,35.898847517,-5.969501933,35.916872470&surveyTypes=Bathymetry&format=M77T&max=100&offset=0)
returned no items. All-parameter M77T and bathymetry XYZ/depth variants also
returned zero. Because the rectangle encloses the circle, there can be no
current NCEI-catalogued RC2911 point in that circle.

## Why the map line failed

The [MGDS file geometry](https://www.marine-geo.org/services/geojson/data_files_json.php?data_set_uids=15259)
is a generalized display `MultiLineString`. A long segment between retained
vertices passes close to the marked high, but the item-level catalogue does not
place a measurement there. Display geometry is therefore useful for discovery,
not for sounding coverage.

RC2911 still exists in the [whole-survey NCEI catalogue](https://www.ngdc.noaa.gov/next-catalogs/rest/trackline/catalog/survey?surveyIds=RC2911&max=100&offset=0),
and remains an independent family elsewhere in the wider five-kilometre area.
Its whole-survey record counts must not be misreported as target-area counts.

## Access and inference boundary

The [NCEI route](https://www.ngdc.noaa.gov/trackline/request/?surveyIds=RC2911)
requires an email-backed asynchronous order. MGDS requires acceptance of terms
and an intended-purpose selection. Neither path was used. No source bytes were
downloaded, so no item-level depth, datum, validity, or file hash is claimed.

This is weak, route-bounded negative catalogue evidence. It rejects one
summit lead; it does not prove that no unindexed RC2911 copy exists, say anything
about seabed absence, or provide archaeological evidence. The complete query,
hash, access, and reversal record is in
[the machine-readable audit](spartel-rc2911-summit-catalogue-audit-2026-08-23.json).
