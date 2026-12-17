# Spartel independent-survey access audit — 2026-08-23

## Outcome

Two acquisition families outside the earlier NOAA-only inventory were recovered.
They do not have the same evidential status:

| Family | Exact summit evidence | Access | Decision |
|---|---|---|---|
| SO175, R/V *Sonne*, EM120, 2003 | Raw navigation and processed 40 m grid measured inside the frozen envelope | Anonymous direct bytes, CC BY 4.0 | Qualifying independent measurement |
| RC2911, R/V *Robert D. Conrad*, SeaBeam, 1988 | Official NCEI catalogue has zero points in the rectangle enclosing the summit circle | Metadata/geometry public; source bytes require an email-backed order or terms-and-purpose click-through | Summit lead rejected; wider-AOI control only |

SO175 is independent of EW0107/GMRT and TV-GIB at the acquisition-family level.
It is not interpretively blind: Gutscher is among the authors listed for the SO175
cruise report. The raw DOI and processed DOI are one SO175 observation family and
count as one vote.

The later [PANGAEA v2 processing](https://doi.org/10.1594/PANGAEA.921872) is the
same vote. Its modeled-tide branch retains zero `-55 m` cells, moves the `-60 m`
singleton, and retains no complete 3×3 `-65 m` core. It adds processing
sensitivity, not an absolute datum or independent corroboration.

RC2911 is a genuinely separate year, ship, instrument, and expedition. It does
not corroborate the summit. The exact NCEI point-catalogue query returns zero
points throughout the rectangle enclosing the frozen circle. The earlier 126 m
lead came from interpolation along sparse display geometry and is rejected. No
terms were accepted, no email-backed order was created, and no measurement bytes
were downloaded. RC2911 remains only a wider-AOI and access control.

## Attribution control

The current GMRT GridServer attribution response for the exact summit box returns
no named contributing dataset. Its five-kilometre response names only EW0107
`uid16819`. SO175 is therefore not explicitly attributed as an ingredient of the
earlier GMRT target result.

This is a bounded catalogue non-observation. It does not prove that SO175 was
never ingested, that the GMRT service has complete lineage metadata, or that no
other acquisition family exists.

The bounded near-miss/control set also retained RC2910 (1.239 km from the high),
RC0912 (3.248 km), OXR20220912 (5.631 km), navigation-only V1416, same-family
TV-GIB CDI `931666`, three negotiated-access European candidates, and the public
SEANOE `109440/109442` products more than 11.9 km south. None was silently turned
into a summit measurement or absence claim.

## Official records

- [SO175 raw EM120 dataset](https://doi.org/10.1594/PANGAEA.905699)
- [SO175 processed 40 m grid](https://doi.org/10.1594/PANGAEA.905700)
- [RC2911 MGDS/IEDA record](https://www.marine-geo.org/tools/search/Files.php?data_set_uid=15259)
- [RC2911 official XML](https://www.marine-geo.org/services/xml/datafileservice.php?data_set_uid=15259)
- [RC2911 official file geometry](https://www.marine-geo.org/services/geojson/data_files_json.php?data_set_uids=15259)
- [RC2911 exact NCEI summit query](https://www.ngdc.noaa.gov/next-catalogs/rest/trackline/catalog/extents?surveyIds=RC2911&geometry=-5.991658067,35.898847517,-5.969501933,35.916872470&surveyTypes=Bathymetry&format=M77T&includeAncillary=false)
- [RC2911 summit catalogue audit](spartel-rc2911-summit-catalogue-audit-2026-08-23.md)
- [GMRT summit attribution query](https://www.gmrt.org/services/GridServer/attribution?north=35.916872470&west=-5.991658067&east=-5.969501933&south=35.898847517&format=netcdf&resolution=1024)
- [GMRT five-kilometre attribution query](https://www.gmrt.org/services/GridServer/attribution?north=35.961729147&west=-6.022063469&east=-5.911270531&south=35.871604514&format=netcdf&resolution=1024)

The exact source/rights/coverage matrix is in
[`spartel-independent-survey-access-audit-2026-08-23.json`](spartel-independent-survey-access-audit-2026-08-23.json).
