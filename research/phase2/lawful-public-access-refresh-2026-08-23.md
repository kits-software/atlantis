# Lawful public-access refresh — 2026-08-23

## Decision

The public-source state changed twice. First, an exact anonymous EW0107 raw
route was newly located and decoded. Second, PANGAEA SO175 raw and processed
bytes were located and shown to cross the frozen published-summit envelope as
a genuinely independent acquisition family. These are **newly located, not
proven newly released**; no release timestamp or change log establishes when
the routes first became discoverable to this audit.

The checked TV-GIB, SeaDataNet, SHOM, IEO/EMODnet, and SEANOE states remain
unchanged. The Hinojos refresh found no gate-changing public catalogue,
restricted report, site card, or item-level dataset. In every case, public
silence describes catalogue and route coverage; it is not evidence that a
survey, archive record, site, object, or archaeology is absent.

The matching machine-readable record is
[lawful-public-access-refresh-2026-08-23.json](lawful-public-access-refresh-2026-08-23.json).

## Spartel/Majuan routes

| Source | 2026-08-23 state | Change from 2026-08-13 |
|---|---|---|
| [NOAA/NCEI EW0107 raw](https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/MB/0107hs.d194.mb21.gz) | Anonymous `MBF_HSATLRAW` bytes decode to navigation and 59 hard beam depths. The southern AOI strip is measured, but the nominated centre is not. See the [raw AOI audit](spartel-ew0107-raw-aoi-audit.md). | **Changed finding:** exact public route newly located. Not evidence of a new release. |
| [PANGAEA SO175 raw](https://doi.org/10.1594/PANGAEA.905699), [v1 grid](https://doi.org/10.1594/PANGAEA.905700), and [v2 grid](https://doi.org/10.1594/PANGAEA.921872) | Anonymous CC BY 4.0 EM120 bytes cross the frozen high. V1 and modeled-tide v2 both have zero `-55 m` cells, different `-60 m` singletons, limited `-65 m` patches, and no complete 3×3 core. The [vertical-reference audit](spartel-so175-vertical-reference-audit-2026-08-23.md) keeps absolute datum and TPU unresolved. | **Changed finding:** qualifying independent summit measurement located; same-family reprocessing sensitivity added. Not absolute palaeoshore or archaeology. |
| [RC2911](spartel-rc2911-summit-catalogue-audit-2026-08-23.md) | The official NCEI point catalogue returns zero records in the rectangle enclosing the one-kilometre summit circle. The earlier 126 m crossing came from generalized display geometry. Source bytes still require an email-backed order or terms-and-purpose acceptance; neither route was used. | **Corrected lead:** summit candidate rejected; wider-AOI control only. |
| [TV-GIB](https://campagnes.flotteoceanographique.fr/campagnes/3020070/) | Navigation remains public under CC BY 4.0; raw `Tv-Gib.mbg` remains restricted. No request was made. | Unchanged |
| [SeaDataNet CDI 3342709](https://cdi.seadatanet.org/report/3342709) | Current `S200801600` survey-wide footprint still misses the AOI and XYZ access still requires registration. Historical `540-S200801600-3` remains an unresolved identity whose [old route](https://cdi-bathymetry.seadatanet.org/report/edmo/540/540-S200801600-3) returns `404`. | Unchanged |
| [SHOM S200801600](https://services.data.shom.fr/geonetwork/WS/api/records/S200801600_LEVE_BATHY) | The Open Licence 2.0 package remains a 1,398,471-sounding survey family with zero AOI soundings; no separate target subset was located. | Unchanged |
| [IEO/EMODnet composite 353_291711](https://sextant.ifremer.fr/geonetwork/srv/api/records/SDN_CPRD_353_291711/formatters/xml) | Metadata and rendered context remain public, but no anonymous numeric high-resolution AOI grid was exposed; the numeric composite remains contact-restricted and the legacy IEO sheet/catalogue routes remain `404`. | Unchanged |
| SEANOE [Ras Spartel 15 m DTM](https://doi.org/10.17882/109440) and [profiles](https://doi.org/10.17882/109442) | Both remain public but lie south/west of the target summit. Exact identifier and place searches exposed no new AOI-capable high-resolution package. | Unchanged |

SeaDataNet CDI `3342709` and SHOM `S200801600` are the same survey origin
family and must not be counted as independent confirmations. EW0107 is
independent of TV-GIB but is not independent of products that explicitly use
EW0107. SO175 is independent of both EW0107/GMRT and TV-GIB at acquisition,
but its raw and processed products are one vote, and the SO175 report author
list means the test is not interpretively blind.

## Hinojos public-access refresh

Anonymous exact searches in
[@rchivAWeb](https://ws096.juntadeandalucia.es/archivaWeb/searchSimple) returned
zero results for the protection-catalogue title, `Hinojos arqueología`,
`Hinojos yacimientos`, `11/05/PU/HU`, `07/PU/HU/07`, `EBD 18/2009`,
`Carrizosa-Vetalarena`, `B-287646`, `CV1 Hinojos`, and `S6 Hinojos`. A bare
`17/2005` search returned eight unrelated generic records; the refined
`Proyecto Hinojos 17/2005` and `Wickboldt-Kühne 17/2005` searches returned
zero.

The current [CSIC bibliography mirror](https://illa.csic.es/sites/default/files/2023-07/VillariasRobles_TodasLasPublicaciones_04jul2023.pdf)
is byte-identical to the prior official copy, SHA-256
`70b27e4e915d26bb040bd9a1ccf8e126f24ce1d09f0270e5027270aae3a1da1a`,
and still labels four fuller Hinojos reports restricted: the 2010
`EBD 18/2009; 07/PU/HU/07` report, the 2009 `17/2005` report, and the 2007 and
2006 `11/05/PU/HU` reports. No access control was bypassed.

The [IAPH open-data catalogue](https://www.juntadeandalucia.es/datosabiertos/portal/dataset/patrimonio-inmueble-de-andalucia)
currently exposes 30,027 basic records, 11 for Hinojos. Only La Alquería is
archaeological, and its public period is medieval. Exact repository searches
did not expose the restricted reports, final protection catalogue, original
site cards, `B-287646`, `CV1`, or `S6` item-level metadata.

Crossref exposes no related-object links for
[`10.1016/j.geomorph.2014.05.004`](https://api.crossref.org/works/10.1016%2Fj.geomorph.2014.05.004)
or [`10.1016/j.yqres.2014.08.005`](https://api.crossref.org/works/10.1016%2Fj.yqres.2014.08.005).
Exact-title and phrase searches in [DataCite Commons](https://commons.datacite.org/)
and [Zenodo](https://zenodo.org/) returned zero datasets. These are registry
non-observations only; unregistered, unpublished, restricted, differently
titled, or separately curated material remains possible.

## Epistemic boundary

EW0107 supports measured beam coverage only within one southern transit swath.
SO175 supports independent physical coverage of the summit and a strong bounded
statement about the downloaded grid's zero `-55 m` cells; unresolved vertical
normalization prevents physical absence or absolute palaeoshore promotion. The
other route results support access, identity, and catalogue coverage only. None
establishes archival/archaeological absence at Hinojos.
No fieldwork, registration, request, contact, authentication, or restricted
access was performed or authorized.
