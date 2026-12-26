# How FLYOVER measures a speed

## 1. The effect

Sentinel-2 photographs the ground with a line of detectors that sweeps along with the satellite. The detectors for blue, green and red sit a little behind each other, so each colour sees the same spot at another moment:

| Colour (band) | Seconds after blue |
|---|---|
| Blue (B02) | 0 |
| Green (B03) | 0.527 |
| Red (B04) | 1.005 |

A vehicle at speed *v* has moved *v* × 1.005 s between blue and red: 20 m at 72 km/h. One pixel is 10 m wide. The times come from Binet and others (2022).

The satellites pass over India between 10 and 11 in the morning. Since 2025 three of them fly, each back over the same spot after ten days.

## 2. From photo to vehicle

1. **Road line.** Both carriageways are traced on OpenStreetMap, piece by piece, always taking the straightest continuation (`roads.py`). A point is set every 2.5 m.
2. **One brightness scale.** Since 26 January 2022 the space agency adds 1000 to every pixel. Older photos do not have that, so it is added on reading (`catalog.brightness_lift`). Without this step the tool missed most vehicles when old and new photos were mixed.
3. **One position.** Photos from before 2022 can sit up to 11 m beside newer ones, more than a pixel. Green and red patterns of the ground, a piece of 4.8 km, are matched against the newest photos to a tenth of a pixel (`align.py`). The shift is used only if both colours agree within 2.5 m and the match is clear. Newer photos fit within 2 m and stay as they are. On NH-44 near Hyderabad this and the brightness scale raised the finds in 28 photos from 2018 to 2020 from 90 to 108, with 15 and 13 in the wrong direction (`tools/old_photos.py`).
4. **Light along the road.** The brightness of each colour is read along the line, averaged over 6 m across (`photos.py`).
5. **What is normal is removed.** In logarithms: minus the day's median (haze, sun), minus the median of the 9 photos closest in time at that point (the road itself), minus an 80 m running mean (slow changes). What remains is divided by the day's noise (`finder.clean`).
6. **Clouds and shadows** show as broad bright or dark areas and are cut out with a margin. Whole hazy days are dropped.
7. **Search.** For every speed from -160 to 160 km/h the three colours are shifted back on top of each other and added up. A vehicle is accepted when (`finder.find`)
   - the sum is at least 5.5 times the noise,
   - every single colour is at least 1.3 times the noise,
   - the best speed fits clearly better than standing still (by 1.6),
   - nothing stronger lies within 25 m.

   Bright and dark vehicles are both searched for.
8. **Fine fit.** Around each find, place and speed are fitted together in steps of 1.25 m and 1 km/h, reading along a curve instead of a straight line (`finder.finest`). Before this step readings gathered at a few favourite speeds, and 64 or 80 km/h never came out. Against the Finnish sensors it cut the error of a single truck from 10.3 to about 8.5 km/h.
9. **Restless places need stronger evidence.** Beside a toll gate trucks wait somewhere else every day. Their light mixes into patterns that look like fast vehicles, in both directions alike. So the evidence at each place is divided by how much more than usual that place changes from day to day (`finder.restless`). Within 300 m of 12 toll gates this cut the finds from 174 to 26. A third of the 174 had seemed to drive the wrong way, so they were mostly mistakes. On open road nothing was lost.

**Why the closest photos?** Over the years a road gets new asphalt, trees grow and seasons change. With all photos of four years as background, the Mumbai–Pune Expressway showed 1,095 vehicles. With the 9 closest it shows far more, and a smaller share of them seems to go the wrong way. In Finland, where all photos are from one season, the number hardly changes.

## 3. Which way did it move?

The camera is made of twelve strips. In odd strips red is taken after blue, in even strips before it, so in every second strip traffic seems to run backwards. FLYOVER learns the sign from the traffic itself, and finds the line where a road crosses from one strip to the next (`strips.py`). We checked this against the strip numbers in the photo's metadata (`tools/direction.py`). The strip number alone predicted the direction at 26 of 27 places on 25 roads. The last one had too few vehicles to tell. The satellite's path wanders a little, so close to a border between two strips the neighbour sees the road on a few days. A day counts as turned when at least 4 finds, clearly more than ordinary mistakes could explain, go the wrong way (`measure.turned_days`). On the Mumbai–Pune Expressway the road crosses from strip 2 to strip 3: on one side 540 of 541 finds seem to drive backwards, on the other 466 of 467 drive forwards.

## 4. Taking out mistakes

False finds point either way equally often. Each carriageway has only one direction. So the vehicles that seem to drive the wrong way show how many false finds hide among the others, and at which speeds. They are counted as minus one in every average and in every comparison.

## 5. Cars, and slow trucks that are missed

**Cars.** A bright car can be found too. Against the Finnish sensors we looked at what each find really was (`validate.composition`): between 35 and 100 km/h about 3 in 100 were cars, above 100 km/h most were. Goods vehicles and buses in India carry speed limiters set to 80 km/h. So finds above 100 km/h are left out, and so are those below 35, which cannot be told from parked vehicles.

**Slow trucks.** The finder must be sure that a vehicle is not parked. For a bright truck that is easy at 40 km/h. For a faint one it takes 60 or 70, because its three dots nearly touch. So slow, faint vehicles are missed, a plain average runs too high, and a real slow-down looks too small. We found this out late, with the brake test below: 5 km/h came out as 3.7.

The way out comes from astronomy, where faint stars are only seen when they are near (Lynden-Bell, 1971):

1. **Every vehicle gets its own limit** (`finder.slowest`): its own three dots are moved closer together, step by step, until the finder would call it "standing still". We tested these limits by really slowing vehicles in the photos. More than 3 km/h above its limit a vehicle was still found in 95 of 100 cases, and more than 3 km/h below it in 2 of 100.
2. **Average speed** (`missed.weights`): a vehicle found at 45 km/h is compared only with those whose limit is below 45. From that follows how many vehicles each find stands for: 1 when none like it are missed, more for slow ones.
3. **Before and after** (`missed.slowed`, `verdict.compare`): the question is asked the other way round. If all vehicles of the first period drove slower by 1, 2, 3 ... km/h, and those that fall below their own limit vanished, when would they look like the second period? That is the change.

There is no table and no number to tune in this. Three tests with known answers:

**Planted vehicles** (`plant.py`): blurred vehicles with known speeds, most of them faint, in real photos of two Indian highways. Average speed in km/h:

<!-- slow:start -->
| True average | 49.1 | 54.6 | 60.8 | 67.9 | 75.6 |
|---|---|---|---|---|---|
| Plain average of the finds | 53.0 | 57.9 | 63.3 | 68.9 | 75.7 |
| FLYOVER | 49.5 | 54.9 | 61.4 | 67.9 | 75.3 |
| Share found | 46% | 54% | 57% | 60% | 61% |
<!-- slow:end -->

**The brake test** (`brakes.py`): a vehicle that drives 5 km/h slower stands 0.7 m less far ahead in the blue photo and 0.7 m less far in the red one. So the moving light in real photos of real Indian roads is shifted by exactly that much, for every vehicle at once, known or not. Then two random halves of the days are compared, one with and one without this shift, with the full six-way rule:

<!-- brakes:start -->
| All traffic slower by | Measured, average of 6 roads | Said "slower" | Said "no change" | Said "faster" | Said "cannot tell yet" |
|---|---|---|---|---|---|
| 0 km/h | 0.1 km/h | 1 of 360 | 110 | 0 | 249 |
| 3 km/h | 3.2 km/h | 46 of 360 | 49 | 0 | 265 |
| 5 km/h | 5.1 km/h | 143 of 360 | 13 | 0 | 204 |
| 8 km/h | 7.7 km/h | 259 of 360 | 1 | 0 | 100 |
<!-- brakes:end -->

**Road sensors** (`validate.py`): on the same mornings, trucks and buses between 35 and 100 km/h drove

<!-- sensors:start -->
| Satellite | Road sensors |
|---|---|
| 83.1 km/h | 84.6 km/h |
<!-- sensors:end -->

**Two speed gun surveys in India** (`tools/speed_gun.py`). Others have measured trucks with laser speed guns on two roads that FLYOVER reads too.

- **NH-16 between Debra and Buramala.** [Kumar and Maitra, IIT Kharagpur, 2024](https://doi.org/10.11175/easts.15.271) found that 85 of 100 trucks drove 58 km/h or less on these 5 km of open road. For this test we read photos from November 2021 to December 2026. On the same 5 km FLYOVER sees 104 vehicles, 52.5 km/h on average, and 85 of 100 stay below 62.8 km/h (likely 58.1 to 68.2). As read, before a correction, it is 65.4. The correction: a single speed from the satellite scatters by about 8.6 km/h, known from the Finnish sensors. That leaves an average alone, but pushes the "85 of 100" speed up, so it is taken off.
- **Delhi to Karnal**, today NH-44. [Velmurugan, Madhu and Reddy, CRRI](https://wctrs-society.com/wp-content/uploads/abstracts/istanbul/2165.pdf) measured averages in 2001: loaded trucks 62.9, empty trucks 67.7, buses 75.4 km/h. FLYOVER reads 64.4 (62.0 to 66.9) for all of them together, between Panipat and Karnal, 2021 to 2026.

- **Ratulia Bazar, a test that did not come out.** By the same IIT Kharagpur paper, barricades and guards hold 85 of 100 trucks to 30 km/h at this market on NH-16. FLYOVER finds nothing below 35 km/h, so trucks should be rare there. In 126 photos it found 13 within 300 m, and 14 would be normal. We do not know why. The barricades are temporary, and the exact spot is not in the paper. So we claim nothing from it.

The first two fit roughly, and FLYOVER tells the slow road from the faster one. It is not a full proof: the years and hours differ, and FLYOVER counts buses and a few cars together with the trucks. On NH-16 our number is the higher one. A check at the same time and place is still the first step of a pilot.

**Three satellites** (`satellites.py`): the third one takes photos since 2025. If it read other speeds, it could fake a change. On the same roads they agree:

<!-- satellites:start -->
| Compared | Roads | Vehicles | Difference | Likely range |
|---|---|---|---|---|
| S2A against S2B | 18 | 6,976 | −0.1 km/h | −1.7 to +1.4 |
| S2C against S2B | 21 | 4,322 | −0.5 km/h | −2.2 to +1.6 |
<!-- satellites:end -->

## 6. The second method: all traffic at once

Single vehicles do not have to be found to know the average (`average.py`). For each trial speed, the match of the three colours is added up over the whole road and all days, once forwards and once backwards. Anything that stands still matches equally in both, so the difference comes from moving traffic only. The resulting curve is explained as a mix of speeds, none of them negative, with neighbours alike.

How the curve of one single speed looks is computed by sending a model vehicle through the same filters. The only free number, the vehicle's apparent width (6 m), was set with artificial traffic. It was not fitted to the Finnish sensors.

## 7. The verdict

- The same months are used before and after. This matters: over 21 roads, October to February reads 2.0 km/h slower than March to September (likely 0.9 to 3.4). That may be the traffic or the low sun, and we cannot tell which.
- The change is worked out as described in section 5: by how much must the first period slow down to look like the second?
- The likely range comes from redrawing whole days 2,000 times, because vehicles seen on one day are not independent.
- "Slower" or "faster" needs at least 60 vehicles and 8 clear days on each side, a change of at least 3 km/h, and a range that does not include zero.
- "No change", for each single way, needs the same number of vehicles and days, and a range that lies entirely within 5 km/h.
- Everything else is "cannot tell yet", with an estimate of how many more clear days are needed.
- The question is answered six ways: three thresholds, each with a background of 7 or of 15 photos. Five of six must agree on "slower" or "faster" (`verdict.settle`). Otherwise the verdict is "no clear change" when fewer than three of the six say "cannot tell yet" and all six changes are below 5 km/h, and else "cannot tell yet".
- **Several places with the same fix** (`pool.py`): every place is compared with itself, and gets the same weight before and after. So a fast road with more photos after the fix cannot fake a change. Then the same six-way rule applies.
- **One road in several parts** is judged in the same way: the Mumbai–Pune Expressway is measured on three parts, 52 km together, and the Bengaluru–Mysuru Expressway on three parts, 60 km together.
- The brake test with 0 km/h shows how often the rule raises a false alarm.

The change in risk uses Nilsson's power model: the risk of a fatal crash follows the fourth power of the average speed.

## 8. Every kilometre, and the houses beside it

- **Each kilometre** gets its own average, both directions together, as soon as at least 20 vehicles were seen on it (`report.kilometres`).
- **Houses:** ESA's land map marks built-up land every 10 m. We look at the land 25 to 120 m from the road. OpenStreetMap then tells villages from big junctions, which the land map also calls built-up (`settlement.py`).
- **The place to look at first** is the fastest kilometre with houses beside at least 30% of it. Fastest means the lower end of the likely range, so few vehicles and a lucky average do not win. The one-page brief is made for it.
- **All villages together** (`villages.py`): the average speed between the houses is compared with the average on open road, over all measured National Highways. We also compare how many vehicles are seen there with the number expected at the open-road rate on the same days. Slow trucks are harder to find, so a lower number means that some slow down.

We first tried to flag single villages by the number of fast trucks seen. A second test on photos that had no part in the choice did not confirm the first flagged village, so we dropped that rule. Averages per kilometre rest on many more vehicles.

## 9. The night eye (experimental)

Radar satellites (Sentinel-1) see through night and cloud and pass at about 6 am and 6 pm. A radar image places things by their Doppler shift, so a vehicle moving towards or away from the satellite is drawn beside the road, by slant range / satellite speed x its speed in that direction (`radar.py`). That is about 20 m for every km/h on an east-west road.

- **Finland:** at the places where 337 sensor-counted trucks should be drawn, the radar image is clearly brighter, 22 times above the noise, 10 m from the predicted spot.
- **India:** over 17 highways and 875 radar photos, bright moving dots are 2.3 times denser at 40 to 45 km/h than on empty land (95% range over redrawn roads: 1.6 to 3.5).

For one single road there are too few photos so far, so the radar is not used for any verdict.
