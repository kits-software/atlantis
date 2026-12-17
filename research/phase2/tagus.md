# The river island opposite Moron

**The modern proposal gets the length about right and the width wrong.** On one flood map, adding a proxy for the normal river isolates an irregular patch around [Tapada](https://www.google.com/maps/search/?api=1&query=39.230540%2C-8.656510), opposite [Santarém](https://www.google.com/maps/search/?api=1&query=39.233760%2C-8.676200). Its proportions look remarkably like a modern reconstruction. Neither matches the nearly equal sides of the ancient description. More importantly, Strabo describes navigable water and a flourishing island, not the loss of either.

[Earth file](../../spatial/phase2/tagus/map-handoff.kml) · [GeoJSON](../../spatial/phase2/tagus/map-handoff.geojson) · [Samples and transmission](tagus-records.md) · [Reproduction and audit](tagus-method.md)

![Three flood observations with the effect of a one-cell change on Tapada](../../plates/tagus/flood.png)

## What the words actually constrain

[Strabo 3.3.1, Greek](https://beta.perseus.tufts.edu/urn%3Acts%3AgreekLit%3Atlg0099.tlg001.perseus-grc2%3A3.3/) and [Jones's translation](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Strabo/3C%2A.html#3.3.1) give four different measurements. The sea-like expanse forms at flood **tide**. The language does not require the island to vanish at low water. The text places the city on high ground near the river; the island lies in relation to that city. It is not the city itself. Large ships can go partway, river craft farther. The reported Roman supply operation is later than Plato.

| What is measured | Stades | At 185 m | Modern check |
|---|---:|---:|---|
| Width of mouth | 20 | 3.70 km | 5.86 km between [Praia da Torre](https://www.google.com/maps/search/?api=1&query=38.675260%2C-9.322690) and [Cova do Vapor](https://www.google.com/maps/search/?api=1&query=38.664550%2C-9.256720) references |
| Sea-like reach | 150 | 27.75 km | To [Póvoa station](https://www.google.com/maps/search/?api=1&query=38.859320%2C-9.064240), 28.7 km straight or about 34.8 km on the grid; a proposed endpoint, not named by Strabo |
| Length of island | 30 | 5.55 km | A modern outline can approach this; compare the width below |
| City from sea | 500 | 92.50 km | From the [mouth midpoint](https://www.google.com/maps/search/?api=1&query=38.669910%2C-9.289703) to the Santarém reference, 82.1 km straight or roughly 95–96 km on connected water |

These are **not four independent hits**. The distances refer to different things. No common conversion of the three tested makes the mouth and route line up exactly. In particular 5.86 km divided by 20 would demand a stade of about 293 m. A narrower point inland would move the start. Map points are modern geographic references, not ancient banks.

[Mantas, p. 14](https://www.cm-vfxira.pt/uploads/document/file/895/Cira_Arqueologia_N_1.pdf#page=16) compares the 500 stades with 62 Roman miles on a road from [Lisbon](https://www.google.com/maps/search/?api=1&query=38.710000%2C-9.133700) and proposes an island between the Vala de Alvisquer and the low-water channel. At eight stades per mile that is 496, not precisely 500. The road starts 14.3 km inland by straight line from the mouth midpoint. Its distance is not an independent measurement of the voyage. [Sobota, pp. 119–121](https://cbg.uvt.ro/wp-content/uploads/2022/04/Santarem-the-paradise-of-delights.pdf#page=5) favours 185 m after comparing places and uses today's channel; a lost nautical source is his hypothesis.

**Route control.** The [water grid](https://www.google.com/maps/@38.977435,-8.948871,12z) gives nearest-water distances, not sailing directions. With eight neighbours, a long-term occurrence threshold of 20 or 50 gives 95.40 or 96.23 km to Santarém. From Lisbon the same runs give 79.92 or 80.64 km. Restrict motion to four neighbours and corresponding mouth runs rise to 116.65 and 117.00 km through staircase bias. At 80 both methods disconnect.

The [Almeirim](https://www.google.com/maps/search/?api=1&query=39.208370%2C-8.626140) alternative lies 83.0 km straight from the midpoint but its nearest qualifying water is 1.7–3.7 km away and disconnected. This tests that particular modern proxy only. Jones's Al-Merim is an editorial note. Chões de Alpompé and the other literary proposals remain unscreened for comparable ancient routes. No city identification follows from this two-town comparison.

## The width test

- **Text:** the width falls only a little short of the length. I used a width/length floor of 0.80 and relaxed it to 0.65. These are stated analyst choices, not Greek measurements.
- **Published proposal:** [Sobota, p. 130, fig. 7](https://cbg.uvt.ro/wp-content/uploads/2022/04/Santarem-the-paradise-of-delights.pdf#page=16) suggests an old arm around Tapada, a lagoon level of 7 m and an island about 5.4 × 2.5 km. Ratio **0.46**. He allows a perennial island if topography has not changed significantly. A chosen rectangular outline is not surveyed evidence.
- **7 February 2026:** the [Tapada patch window](https://www.google.com/maps/@39.220244,-8.655652,12z) contains a 4.3974 km² region not marked wet, inside a 4,963 × 2,645 m minimum rectangle. Ratio **0.53**, with only a third of that rectangle occupied. A separate [comparison patch](https://www.google.com/maps/@39.260746,-8.610533,12z) has a 5,201 × 1,231 m rectangle. Two different shapes in the same scene look interesting by length alone.
- **Remove one 10 m cell from the edge of the mapped flood** while retaining the same long-term river proxy: the Tapada component grows to 44.08 km² and reaches the edge. Expanding the flood by a cell leaves 3.98 km² enclosed. Neither shift is an estimate of actual sensor error. The first is smaller than the reported 20 m input resolution. A reviewer independently reproduced the nominal patch by polygonization.

**Why a real flood is an imperfect control.** The [15 × 12 km frame](https://www.google.com/maps/@39.230208,-8.656655,12z) has 156.06 km² inside the valid mask on each date. Mapped flood covers 33.08, 51.37 and 54.79 km² respectively. Of 18 variants, just the two adjacency choices on 7 February with at least 50% long-term surface-water occurrence added give a bounded patch at Tapada. None of the observed-flood layers alone does. They are flood products, not a census of ordinary water. Radar shadow, vegetation and the temporal mismatch can leave openings. These fractions describe processing choices on one storm sequence, not event frequencies.

[O Mirante, 11 February](https://omirante.pt/sociedade/2026-02-11-tapada-temporariamente-isolada-ate-cerca-das-22h00-0846a392) reports temporary isolation. Water blocked one road while slope failure and tree removal affected the other. That was later than the three images. Contemporary road isolation does not prove a continuous water perimeter.

**Height control.** At a uniform 7 m, modern terrain leaves the target connected to the window edge in every setting. At 10 m, the eight variants isolate small patches of 0.17–0.83 km². At 11 m the reference cell is under the hypothetical plane. No bounded component reaches 1 km² anywhere in these 104 whole-metre trials, so that comparison set cannot establish rarity. The surface today includes dikes and accumulated sediment. A uniform plane is not a hydraulic model of two ancient river arms.

**Decision:** retain the area as a modern analogy and park the branch unless a separately dated loss or early witness turns up. Neither a river flood nor a high tide explains why an outer-sea passage would become permanently obstructed. The [source checks](tagus-records.md) leave a literary or composite account entirely viable.
