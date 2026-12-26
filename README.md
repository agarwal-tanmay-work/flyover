# FLYOVER

**India has thousands of flyovers. This one is 786 km up.**

FLYOVER reads how fast trucks and buses drive on Indian highways from free satellite photos, old and new. It shows whether a road-safety fix really slowed them down, and where the next fix is needed. Nothing has to be installed on the road, and it can look back to 2018.

**Try it now: [flyover-india.vercel.app](https://flyover-india.vercel.app).** The live check there measures any divided highway in India, usually in about 15 seconds. The same website runs on your own computer, see [section 4](#4-setup-and-run).

![The website: real trucks on NH-16 near Kharagpur, seen from space](docs/images/opening.jpg)

## For the jury

| You want to | Do this | Takes |
|---|---|---|
| See it work | Open [flyover-india.vercel.app/check](https://flyover-india.vercel.app/check) and pick any highway | 15 seconds |
| See the main result | [Did the speed cameras slow the trucks?](https://flyover-india.vercel.app/roads/mumbai-pune) | 1 minute |
| Watch the film | [submission/FLYOVER-demo.mp4](submission/FLYOVER-demo.mp4) | 1:42 |
| Check our numbers | [Section 6](#6-results). Every row has the command that repeats it | seconds to minutes |
| Know the limits | [Where it fails](#where-it-fails) | 2 minutes |

## Contents

1. [Theme and problem](#1-theme-and-problem)
2. [Solution overview](#2-solution-overview)
3. [How it works](#3-how-it-works)
4. [Setup and run](#4-setup-and-run)
5. [Data and components](#5-data-and-components)
6. [Results](#6-results)
7. [Demo and pitch links](#7-demo-and-pitch-links)
8. [Team](#8-team)
9. [Pilot plan, cost and scale](#9-pilot-plan-cost-and-scale)
10. [For developers](#10-for-developers)
11. [Questions and answers](#11-questions-and-answers)
12. [Words we use](#12-words-we-use)
13. [Sources](#13-sources)

---

## 1. Theme and problem

**Theme 1: Safer Speeds on Rural Roads and Highways.**

### The size of the problem

- Speeding was linked to 1,30,134 of the 1,84,769 road deaths in India in 2025 (70.4%). National Highways had 36.6% of all deaths.
- Trucks and buses were the vehicle that struck in 45,990 deaths, about one in four.
- 72% of all road deaths happen in rural areas.
- Speed decides who survives. By the rule the World Health Organization uses, 1% less average speed means about 4% less risk of a fatal crash. From 58 to 53 km/h that is about 30% less.

These counts come from *Road Accidents in India 2025* by the Ministry of Road Transport and Highways, see [section 13](#13-sources).

### The gap

India installs speed cameras, rumble strips, bar markings and signs. Whether they work is hard to know:

- **Speeds are rarely measured before and after.** Once a camera stands, nobody can go back and measure the day before.
- **The official alarm comes late.** A 500 m stretch becomes a "black spot" only after 5 serious crashes or 10 deaths in 3 years. Speed is visible long before that.
- **So officials often cannot tell which fix works**, and which one to buy next.

An example. The Mumbai–Pune Expressway got speed cameras in July 2024. In their first year they led to 27.76 lakh fines, reported the news agency PTI. Did trucks slow down? We searched and found no published speeds from before.

### Who this protects

Riders of two-wheelers (88,070 deaths in 2025) and people on foot (37,681), who together are 68% of all road deaths. Also villagers who live beside highways, and the crews of trucks and buses.

## 2. Solution overview

FLYOVER is a speed measurement that needs nothing on the road and works backwards in time.

| Question | What FLYOVER gives | Who uses it |
|---|---|---|
| Did the fix work? | "Slower", "faster", "no clear change" or "cannot tell yet", measured six ways, for fixes since 2019 | Highway authorities, state road agencies, researchers |
| Where should the next fix go? | The speed on every kilometre with enough trucks, the fastest ones beside houses first, with a one-page brief to print | District Highway Safety Task Forces |
| Which kind of fix works? | One answer for all places that got the same fix | Highway authorities, researchers |
| How do we start? | A pilot plan for 90 days with people, cost and stop rules, a sheet for one hour with a speed gun, a page that times trucks with a phone, an empty list of fixes | Road agencies |
| How fast do trucks drive here? | Average speed, every single vehicle and its photo | Anyone, for any divided highway in India |

### A walk through the website

| Page | What you can do there |
|---|---|
| [Home](https://flyover-india.vercel.app/) | See the idea, the main result and the map of measured roads |
| [Check a road](https://flyover-india.vercel.app/check) | Type a highway, paste a point or a Google Maps link. Add the day a fix was finished for a before-and-after answer. Add up to ten places with the same fix, or load them as a list |
| [Roads](https://flyover-india.vercel.app/roads) | Open each of the measured stretches: every vehicle by speed and date, the photo it came from, the highway unrolled kilometre by kilometre, a slider that shows what a slow-down would be worth, all vehicles as a table for Excel |
| Brief, linked from each road | A one-page brief for the District Highway Safety Task Force, ready to print |
| [Proof](https://flyover-india.vercel.app/proof) | Every test, including the ones that failed |
| [Pilot](https://flyover-india.vercel.app/pilot) | The 90-day plan, with a [sheet for the speed gun](https://flyover-india.vercel.app/pilot/sheet) and a [page that times trucks with a phone](https://flyover-india.vercel.app/pilot/phone) |

### What is new, and what is not

**Known before us:** that a moving truck leaves coloured dots in these photos. Fisser and others described it in 2022, and HeiGIT and others used it for European roads in 2026.

**New here, as far as we could find:**

- verdicts on past road-safety fixes, with a before and an after,
- the use on Indian highways, with 25 stretches ready to look at,
- putting the missed slow trucks back in, so that averages and changes come out right,
- the six-way rule, which prefers "cannot tell yet" to a guess,
- the brake test: real traffic in real photos, slowed on purpose, to see whether the tool notices,
- one answer for many places with the same kind of fix.

## 3. How it works

### The idea in one minute

The Sentinel-2 satellites do not take their colours at the same moment. Green comes 0.527 seconds after blue, and red 1.005 seconds after blue. A parked truck looks normal. A moving truck is caught in three places. The gap between the dots is its speed:

> gap in metres = speed in metres per second × 1.005
>
> 72 km/h = 20 m/s, so blue and red are about 20 m apart. One pixel is 10 m wide.

**No AI model was trained, and none is used.** FLYOVER is physics (the time between the colours) and statistics (many vehicles, many days). Every step can be read and explained.

### Step by step

1. **Find the photos.** The satellites photograph India every few days, between 10 and 11 in the morning. FLYOVER looks for photos of the place with few clouds.
2. **Follow the road.** It traces both carriageways on OpenStreetMap and sets a point every 2.5 m.
3. **Bring old and new photos together.** Older photos use another brightness scale and can sit up to 11 m beside newer ones. Fields and houses do not move, so they show how far. Both are corrected.
4. **Read only the road.** Not whole photos, only the light along the two carriageways. That is why a live check takes seconds and not hours.
5. **Remove everything that stands still.** Each photo is compared with the nine closest in time, because a road changes over the years. The day's haze and the road itself disappear. Clouds are cut out.
6. **Find vehicles.** A spot must be there in all three colours, at one speed, and clearly not at zero speed. Then place and speed are fitted once more, finely. Restless places, such as the queue at a toll gate, need stronger evidence.
7. **Get the direction right.** The satellite's camera is built from strips that see the colours in opposite order. FLYOVER finds where a road crosses from one strip to the next.
8. **Take out mistakes.** Each carriageway has one direction. Vehicles that seem to go the wrong way are nearly always mistakes, so the same number is taken out of the averages.
9. **Take out cars.** Finds above 100 km/h are mostly cars, so they are left out. Below 35 km/h a vehicle cannot be told from a parked one, so those are left out too.
10. **Put the missed ones back.** A faint, slow truck looks almost parked and is easily missed. For every vehicle FLYOVER works out how slowly it could have driven and still been found. From that it knows how many slow ones are missing. Astronomers do the same with faint stars (Lynden-Bell, 1971). Nothing is tuned.
11. **Judge.** The old traffic is slowed down in the computer until it looks like the new traffic. How much that takes is the change.

A second, separate method measures the average of all moving traffic without finding single vehicles. An automatic test checks that both agree.

### How a verdict is made

A verdict is strict on purpose, because a wrong "it worked" would cost lives.

- **Same months before and after.** Over 21 roads, October to February reads 2.0 km/h slower than March to September. So winters are never compared with summers.
- **Six ways.** The question is answered with three thresholds, each with a background of 7 and of 15 photos. Each of the six gives its own answer:
  - **"Slower" or "faster"** needs at least 60 vehicles and 8 clear days on each side, a change of at least 3 km/h, and a likely range that does not include zero.
  - **"No change"** needs as many vehicles and days, and a likely range that lies within 5 km/h of zero.
  - **"Cannot tell yet"** is everything else, with an estimate of how many more clear days are needed.
- **The verdict** puts the six together:
  - **"Slower" or "faster"** only when at least five of the six say so.
  - **"No clear change"** when they do not, but fewer than three of the six say "cannot tell yet" and all six changes are smaller than 5 km/h.
  - **"Cannot tell yet"** otherwise.
- **The likely range** covers 95 of 100 cases. It comes from redrawing whole days 2,000 times at random, because vehicles seen on one day are not independent.

On the Mumbai–Pune Expressway three ways say "faster" and three "no change". Five are needed for "faster", so the verdict is no clear change. Because even the lower end of the likely range is above zero, the website says "not slower".

### How a live check runs

1. You give a point or a name, and if you like the day of a fix.
2. FLYOVER follows the highway for about 4.4 km each way, 9 km together.
3. It reads up to 26 photos: from the last 18 months, or up to 26 from before and 26 from after the fix.
4. It finds the vehicles, works out the averages and draws the page.
5. With a date it answers six ways. The fix must be from 2019 or later and at least 45 days old.

If something is not possible, it says so in plain words. For example, when the road has no separate carriageways or the point is outside India.

### The parts

```
satellite photos ─┐
                  ├─> light along the road ─> vehicles ─> averages ─> verdict ─> website, brief, table
road on the map ──┘                              │
                                                 └─> a photo of each vehicle
```

The full description with every threshold is in [docs/METHOD.md](docs/METHOD.md).

## 4. Setup and run

Needs Python 3.11 or newer. No account, no key, no graphics card. We test on Windows 11 with Python 3.14. The website online runs with Python 3.13 on Linux.

### The quick way

Double-click `start.bat` on Windows, or run `sh start.sh` on Mac and Linux. It sets everything up in this folder and opens the website.

### By hand

Open a terminal in this folder:

```bash
pip install -r requirements.txt
python -m flyover serve
```

Open http://localhost:8786. The website is already built, so Node is not needed.

### Check the results again, offline

These work from files in this folder, without internet:

```bash
python -m flyover road mumbai-pune      # measure one road again
python -m flyover verdict mumbai-pune   # did the cameras work? six ways, 2 minutes
python -m flyover validate              # compare with real road sensors, 1 minute
python -m flyover plant                 # trucks of known speed in real photos, half a minute
python -m flyover brakes nh52-solapur   # real traffic slowed on purpose, 2 minutes
python tools/speed_gun.py               # compare with speed gun surveys in India, half a minute
python -m pytest                        # all tests, about 2 minutes
```

The names of all roads are in the table in [section 6](#every-measured-stretch).

### Measure something new

This needs internet and takes one to three minutes on an ordinary line:

```bash
python -m flyover live 15.8193 76.1748
python -m flyover live 21.3034 72.9542 --date 2026-05-01
python -m flyover pool docs/example-fixes.csv    # one verdict for many places with the same fix
```

A list of fixes is a plain table with five columns:

```
name,lat,lon,date,kind
Choryasi toll plaza,21.3034,72.9542,2026-05-01,barrier-free toll
Gharaunda toll plaza,29.5608,76.9765,2026-06-25,barrier-free toll
```

### If something does not work

| What you see | What to do |
|---|---|
| `python` is not found | Install Python 3.11 or newer from python.org. On Mac and Linux try `python3` |
| The port is in use | `python -m flyover serve --port 8800` |
| "The satellite archive or the map did not answer" | The free data service is busy. Try again after a minute |
| "FLYOVER needs a highway with separate carriageways" | Pick a point on a divided highway. Two-lane roads are not supported |
| "Cannot tell yet" | Not an error. There were too few trucks or clear days |

## 5. Data and components

### Data

| What | Source | Licence |
|---|---|---|
| Photos | Sentinel-2 L2A, European Union / ESA, read through Microsoft Planetary Computer | Free and open. "Contains modified Copernicus Sentinel data 2018 to 2026" |
| Radar (experimental) | Sentinel-1 GRD, same source | Free and open |
| Roads, place names | OpenStreetMap contributors | ODbL |
| Buildings beside the road | ESA WorldCover 2021 | CC BY 4.0 |
| Road sensors for the check | Fintraffic / digitraffic.fi | CC BY 4.0 |
| Outline of India | DataMeet, as drawn by the Survey of India | CC0 |

The data costs nothing. What was measured ships with this project: the light along each road, the vehicles and their small photos. So the results can be repeated without a download.

### Components

| Part | Made with |
|---|---|
| Engine | Python, NumPy, SciPy, Rasterio |
| Server | FastAPI, Uvicorn |
| Website | React, TypeScript, Vite, plain CSS. Charts are drawn by hand as SVG and canvas |
| Letters | Website: Figtree and Instrument Serif (OFL). Deck, idea document and film: Bahnschrift, part of Windows |
| Online | Vercel. The live check is one Python function in Frankfurt |
| Tests | pytest |
| Film | Music: "Close Up" by Michael Ramir C., Mixkit free licence. Some sounds: Teaser, the author's own tool for product films. Neither is in this folder as a separate file, because the licence allows them only inside a film |

This project's own code is under the [MIT licence](LICENSE). AI coding tools helped to write the code and the texts.

### Privacy and safety

- One pixel is 10 m wide. No face, no number plate and no driver can be seen.
- The website has no accounts. The phone page keeps your timings on your phone until you download them.
- The live server checks every input, allows 24 checks per visitor in 15 minutes and at most ten places in one question.

## 6. Results

<!-- results:start -->
### How well it measures

| Test | Result | Do it again |
|---|---|---|
| 492 trucks that passed 7 Finnish motorway sensors during a flyover | 260 found one by one. Luck alone would give 49 | `python -m flyover validate` |
| Average speed of trucks and buses on the same mornings | satellite 83.1 km/h, road sensors 84.6 | same |
| What the finds really are, by the sensors | 74% trucks and buses, 5% vans, 3% cars, 18% not matched | same |
| Published speed gun survey of IIT Kharagpur on 5 km of NH-16 near Debra: the speed that 85 of 100 trucks stay below | speed gun 58 km/h, satellite 63 (likely 58 to 68). Other year, and buses are counted too | `python tools/speed_gun.py` |
| Published laser speed gun survey of CRRI between Delhi and Karnal, 2001, average speeds | loaded trucks 63, empty trucks 68, buses 75 km/h. Satellite today, all together: 64 | same |
| All real traffic in photos of 6 Indian roads made slower by 3, 5 and 8 km/h | measured 3.2, 5.1, 7.7 km/h | `python -m flyover brakes mumbai-pune` |
| Pretend fixes on random days, when nothing had changed | 1 false alarm in 360 tries | same |
| A real slow-down of 5 km/h | wrongly called "no change" in 13 of 360 tries, never "faster" | same |
| Speed of one single truck, against the sensor | off by 8.5 km/h on average, −0.2 km/h overall | same |
| Average speed of all traffic on 8 busy roads, satellite against sensor | off by 2.5 km/h | same |
| 9,227 vehicles of known speed planted in real Indian photos | averages from 49 to 76 km/h come back within 0.6 km/h | `python -m flyover plant` |
| Which way traffic seems to move, predicted from the satellite's design before looking at the traffic | right at 26 of 27 places, and the last had too few vehicles. On the Mumbai–Pune Expressway 540 of 541 finds seem to drive backwards on one side of the sensor border, and 466 of 467 forwards on the other, just as predicted | `python tools/direction.py --again` |
| Do old photos work? One busy highway, 52 photos from 2018 to 2026 | 3.4 trucks and buses per photo from 2018 to 2020, 5.2 in newer ones. Average 63 and 63 km/h | `python tools/old_photos.py` |
| 12 Indian toll gates | 89% fewer fast vehicles within 300 m of the gate, as it should be | `python tools/build_proof.py` |
| Wrong way on the Mumbai–Pune Expressway | 33 of 2,084 finds | `python -m flyover road mumbai-pune` |
| Three satellites on the same roads | agree within 0.5 km/h | `python tools/exams.py satellites` |

### What it found in India

| Question | Answer |
|---|---|
| Did the speed cameras on the Mumbai–Pune Expressway (July 2024) slow trucks and buses? | **No, they did not get slower.** 4,592 vehicles on 52 km in 3 parts. Six ways of measuring gave +1.6 to +3.4 km/h, likely range +0.6 to +5.3 |
| Did the speed cameras on the Bengaluru–Mysuru Expressway (July 2024) slow trucks and buses? | **No clear change.** 1,924 vehicles on 60 km in 3 parts. Six ways gave +0.2 to +2.0 km/h, likely range −2.1 to +4.4 |
| Did the ban of two-wheelers on the same expressway (August 2023) change truck speeds? | **Cannot tell yet.** The road had just opened, so there are only 15 clear days from before. FLYOVER gives no verdict |
| Do trucks slow down between the houses? | 29 villages on 13 National Highways: 58 km/h (56 to 61) between the houses, 57 (56 to 58) on open road. About 18% fewer vehicles were found there, so some do slow down |
| How fast do trucks and buses drive? | 49 to 75 km/h on 25 stretches in 15 states, 10,241 vehicles |
<!-- results:end -->

![NH-52 near Solapur, unrolled. Every milestone shows the average speed on its kilometre](docs/images/unrolled.jpg)

### The two camera verdicts, all six ways

A likely range that crosses zero means that the change may also be nothing.

<!-- ways:start -->
**Mumbai–Pune Expressway**, cameras since July 2024. Average before 65 km/h, after 68 km/h.

| Way of measuring | Change | Likely range | Answer |
|---|---|---|---|
| Loose, 7 photos as background | +2.5 km/h | +0.2 to +4.7 | no change |
| Loose, 15 photos as background | +3.3 km/h | +1.1 to +6.4 | faster |
| Standard, 7 photos as background | +2.9 km/h | +0.4 to +5.0 | no change |
| Standard, 15 photos as background | +3.3 km/h | +1.1 to +6.3 | faster |
| Strict, 7 photos as background | +3.4 km/h | +0.8 to +5.6 | faster |
| Strict, 15 photos as background | +1.6 km/h | −0.5 to +4.6 | no change |
| **Together** | **+3.1 km/h** | **+0.6 to +5.3** | **not slower** |

**Bengaluru–Mysuru Expressway**, cameras since July 2024. Average before 72 km/h, after 73 km/h.

| Way of measuring | Change | Likely range | Answer |
|---|---|---|---|
| Loose, 7 photos as background | +0.8 km/h | −2.1 to +3.5 | no change |
| Loose, 15 photos as background | +0.2 km/h | −3.3 to +3.3 | no change |
| Standard, 7 photos as background | +1.4 km/h | −1.4 to +4.0 | no change |
| Standard, 15 photos as background | +1.3 km/h | −2.0 to +4.8 | no change |
| Strict, 7 photos as background | +2.0 km/h | −1.8 to +6.4 | cannot tell yet |
| Strict, 15 photos as background | +0.8 km/h | −2.8 to +4.8 | no change |
| **Together** | **+1.1 km/h** | **−2.1 to +4.4** | **no change** |
<!-- ways:end -->

**Read this with care.** It covers trucks and buses, late in the morning. It does not say that the cameras failed. Deaths on the Mumbai–Pune Expressway fell from 82 to 61 between January to November 2024 and the same months of 2025. The cameras may have helped in other ways, for example with cars. In their first year, 17.2 of the 27.76 lakh fines went to cars, by the PTI report.

### Every measured stretch

Average speed of trucks and buses between 35 and 100 km/h, with the range it most likely lies in. Use the name in the first column in the commands of [section 4](#4-setup-and-run).

<!-- roads:start -->
| Name in the commands | Stretch | Road | State | Average, km/h | Likely range | Vehicles | Clear days | Photos |
|---|---|---|---|---|---|---|---|---|
| `mumbai-pune` | Mumbai–Pune Expressway | MPE | Maharashtra | 67 | 66 to 68 | 2,020 | 120 | 2022 to 2026 |
| `mumbai-pune-west` | Mumbai–Pune Expressway, Khalapur side | MPE | Maharashtra | 63 | 61 to 65 | 1,021 | 70 | 2022 to 2026 |
| `mumbai-pune-east` | Mumbai–Pune Expressway, Talegaon side | MPE | Maharashtra | 66 | 65 to 68 | 1,551 | 120 | 2022 to 2026 |
| `yamuna` | Yamuna Expressway | Yamuna Expressway | Uttar Pradesh | 62 | 60 to 65 | 303 | 88 | 2021 to 2026 |
| `bengaluru-mysuru` | Bengaluru–Mysuru Expressway | NH-275 | Karnataka | 75 | 73 to 76 | 851 | 65 | 2023 to 2026 |
| `bengaluru-mysuru-west` | Bengaluru–Mysuru Expressway, Mandya side | NH-275 | Karnataka | 73 | 72 to 75 | 517 | 47 | 2023 to 2026 |
| `bengaluru-mysuru-east` | Bengaluru–Mysuru Expressway, Ramanagara side | NH-275 | Karnataka | 72 | 70 to 75 | 556 | 65 | 2023 to 2026 |
| `nh16-balasore` | Sergarh, near Balasore | NH-16 | Odisha | 57 | 54 to 64 | 56 | 30 | 2024 to 2026 |
| `nh16-debra` | Debra, near Kharagpur | NH-16 | West Bengal | 51 | 46 to 55 | 37 | 30 | 2024 to 2026 |
| `nh48-surat` | Choryasi, near Surat | NH-48 | Gujarat | 54 | 52 to 57 | 113 | 30 | 2024 to 2026 |
| `nh27-kutch` | Surajbari, Little Rann of Kutch | NH-27 | Gujarat | 55 | 53 to 58 | 141 | 30 | 2024 to 2026 |
| `nh44-karnal` | Panipat to Karnal | NH-44 | Haryana | 64 | 62 to 67 | 339 | 105 | 2021 to 2026 |
| `nh44-jalandhar` | Near Jalandhar | NH-44 | Punjab | 62 | 57 to 69 | 48 | 30 | 2024 to 2026 |
| `nh16-ongole` | Near Ongole | NH-16 | Andhra Pradesh | 58 | 56 to 62 | 205 | 53 | 2021 to 2026 |
| `nh544-erode` | Vijayamangalam, near Erode | NH-544 | Tamil Nadu | 54 | 50 to 59 | 54 | 18 | 2025 to 2026 |
| `nh27-assam` | Near Nalbari | NH-27 | Assam | 49 | 46 to 53 | 51 | 70 | 2022 to 2026 |
| `nh44-shadnagar` | Raikal, south of Hyderabad | NH-44 | Telangana | 60 | 59 to 61 | 807 | 105 | 2021 to 2026 |
| `nh19-etawah` | Etawah | NH-19 | Uttar Pradesh | 59 | 56 to 64 | 110 | 36 | 2025 to 2026 |
| `nh19-kaushambi` | Kaushambi, near Prayagraj | NH-19 | Uttar Pradesh | 57 | 54 to 61 | 134 | 36 | 2025 to 2026 |
| `nh19-mohania` | Mohania | NH-19 | Bihar | 55 | 52 to 58 | 128 | 36 | 2025 to 2026 |
| `nh52-tonk` | Sonwa, near Tonk | NH-52 | Rajasthan | 61 | 58 to 65 | 129 | 36 | 2025 to 2026 |
| `nh52-shajapur` | Near Shajapur | NH-52 | Madhya Pradesh | 53 | 52 to 55 | 180 | 36 | 2025 to 2026 |
| `nh52-khalghat` | Khalghat ghat road | NH-52 | Madhya Pradesh | 53 | 50 to 56 | 134 | 35 | 2025 to 2026 |
| `nh52-shirpur` | Shirpur | NH-52 | Maharashtra | 54 | 51 to 58 | 144 | 36 | 2025 to 2026 |
| `nh52-solapur` | Tamalwadi, near Solapur | NH-52 | Maharashtra | 61 | 60 to 63 | 612 | 111 | 2021 to 2026 |
<!-- roads:end -->

### Where it fails

- **Only large vehicles.** Most cars and all two-wheelers are too small. A few cars are still among the trucks, 3 in 100 in the Finnish test, and perhaps more in India, where cars drive slower.
- **Only free traffic.** The averages are those of vehicles driving 35 to 100 km/h. Queues and crawling trucks do not count.
- **Only divided highways.** Two-lane roads have both directions on one line, which the method cannot separate.
- **Only clear days, between 10 and 11 in the morning.** No night, rain or fog in the photo speeds. The radar test points to a way out, but it cannot judge a single road yet.
<!-- fails:start -->
- **Slow town roads.** On 5 slower Finnish roads it found only 24 of 219 trucks.
- **Quiet roads.** With little traffic the average was off by 7.9 km/h, once by 27. The tool marks these as "too little traffic".
<!-- fails:end -->
- **Very bright concrete.** Between Bhubaneswar and Cuttack the road hides the vehicles.
- **Photos from before 2022 need corrections.** They use another brightness scale and can sit up to 11 m beside newer ones. Our first version missed most vehicles when both kinds were mixed. Now both are corrected, but photos from 2018 to 2020 still show about a third fewer vehicles than newer ones.
- **Short stretches need patience.** One kilometre needs 60 to 100 photos for a useful average. We dropped an early rule that flagged single villages, because a second test on fresh photos did not confirm it.
- **We have not found a fix that worked yet.** So far we judged two camera systems, and trucks drive there as before. At Ratulia Bazar on NH-16, where IIT Kharagpur measured slow trucks beside barricades, we did not see the effect: 13 trucks found, 14 would be normal.
- **Our own check on the ground in India is still missing.** Two published speed gun surveys on Indian roads fit roughly, see the table above. But they come from other years and were not made for this, and on NH-16 our number is 5 km/h higher. One hour with a speed gun, at the same time as the satellite, is the first step of any pilot.

### What we got wrong on the way

- Until the last days before the deadline our averages were 5 to 9 km/h too high, and a real slow-down of 5 km/h came out as 3.7. The brake test showed it. Step 10 above is the correction.
- In the first version no truck ever drove 64 or 80 km/h. That was our arithmetic, not the traffic. A finer fit removed the gaps.
- Waiting trucks at toll gates looked like fast ones. A stricter rule for restless places removed them.

## 7. Demo and pitch links

| What | Where |
|---|---|
| Live website | https://flyover-india.vercel.app |
| Demo video, 1:42 | [submission/FLYOVER-demo.mp4](submission/FLYOVER-demo.mp4) |
| Pitch deck, 10 slides | [submission/FLYOVER-pitch-deck.pdf](submission/FLYOVER-pitch-deck.pdf). The [PowerPoint](submission/FLYOVER-pitch-deck.pptx) has the spoken words in the notes |
| Idea document, 2 pages | [submission/FLYOVER-idea.pdf](submission/FLYOVER-idea.pdf) |

The film is made by the scripts in [docs/video](docs/video/film.py). Every number in it comes from the measured data, every photo from the satellite, and every website picture from the running website. Only the live check is speeded up, and the film says so. The voice is computer generated.

## 8. Team

<!-- team:start -->
**Tanmay Agarwal**, Data Science and AI, Masters’ Union University

- Who built what: Solo entry: idea, direction, testing and submission by Tanmay Agarwal. AI coding tools helped to write the code and the texts.
- Skills: Data analysis and AI, product thinking, and building software with AI tools.
<!-- team:end -->

## 9. Pilot plan, cost and scale

### Ninety days on one corridor

| When | What | Detail |
|---|---|---|
| Week 1 and 2 | List the fixes | Pick one corridor. Write down past fixes with their dates: cameras, bar markings, humps, signs. Thirty places are enough |
| Week 3 | Check on the ground | One hour with a speed gun at five spots, between 10 and 11 am. Compare the averages with the satellite |
| Week 4 to 8 | Judge the past | The photos already exist. A verdict for three kinds of fixes, ten places each |
| Week 9 to 13 | Fix the next place | Take the fastest kilometre beside houses to the District Highway Safety Task Force. FLYOVER keeps watching after the work |

**The stop rule:** satellite and speed gun must agree within 5 km/h at four of the five spots. If not, the pilot stops after three weeks.

### Who is needed

| Who | Does what | Time |
|---|---|---|
| Road agency, such as NHAI or a state PWD | Names the corridor and the past fixes | 2 days |
| One student or engineer | Runs FLYOVER, measures at five spots, writes the briefs | 3 months |
| Traffic police | Lends the speed gun and stands along | 5 mornings |
| District Highway Safety Task Force | Decides on the next fix with the brief in hand | 1 meeting |

No agency has agreed to a pilot yet. This is what we ask for.

### What it costs, by our own estimate

| Item | Rupees |
|---|---|
| Satellite photos | 0 |
| Anything on the road | 0 |
| Software, on a laptop that is already there | 0 |
| One student for three months | 60,000 |
| Travel to five spots | 25,000 |
| Internet, printing and reserve | 15,000 |
| **Together** | **1,00,000** |

### What a pilot should achieve

- Verdicts on three kinds of fixes within one dry season.
- Trucks at least 5 km/h slower where a weak fix is replaced by one that works. From 58 to 53 km/h that means about 30% less risk of a fatal crash, by the rule the World Health Organization uses.
- Measured with FLYOVER in the same months before and after, checked with a speed gun, and later with police crash records.

To show the scale: if all trucks and buses drove just 1% slower, about 1,800 fewer people would die each year. That is 4% of the 45,990 deaths in which they strike. It is a calculation, not a forecast.

Fixes can work. A study by IIT Kharagpur, presented in June 2026, found heavy vehicles 29 to 33% slower on NH-16 after physical measures.

### Risks

| Risk | What we do about it |
|---|---|
| Clouds | Most clear photos come between November and May. A pilot that starts in January has the best months ahead |
| Something else changed too | A new toll or roadworks can also change the speed. In the pilot each verdict is checked against a stretch nearby that got no fix |
| A quiet road | Places with the same fix are put together. FLYOVER says "cannot tell yet" when it is still not enough |
| Nobody believes it | Every single vehicle can be opened in a public viewer of the same satellite photos. And the ground check comes before any verdict |

### From one corridor to India

The same program works on any divided highway without a new setup. By our estimate, all 43,500 km of National Highways with four or more lanes are about six days of work for one laptop. New roads need no new hardware, only time.

**After the pilot:** verdicts for one state, a yearly list of what worked and what did not, and radar photos for the night.

## 10. For developers

### What is in this folder

```
flyover/          the engine (Python)
  catalog.py      find satellite photos            finder.py      find single vehicles
  roads.py        trace a highway on the map       strips.py      which way did it move
  photos.py       read only the road               average.py     speed of all traffic
  align.py        lay old photos on new ones       missed.py      put missed slow trucks back in
  measure.py      one stretch, start to end        settlement.py  houses beside the road
  verdict.py      before and after, six ways       villages.py    speeds between the houses
  report.py       every kilometre, every vehicle   pool.py        one verdict for many places
  check.py        live check of any highway        stream.py      live checks in the cloud
  server.py       website and API                  chips.py       the photo of each vehicle
  validate.py     against Finnish road sensors     brakes.py      real traffic, slowed on purpose
  plant.py        trucks of known speed            satellites.py  do three satellites agree?
  gates.py        trucks at toll gates             store.py       measurements, small enough to ship
  radar.py        the night eye (experimental)     night.py       its evidence
  places.py       the stretches that ship          constants.py   numbers that describe the satellites
  static/         the built website                __main__.py    the commands
web/              the website's source (React, TypeScript)
cloud/            what Vercel needs to run it online
tools/            scripts that made the data and the checks
data/             measurements
tests/            automatic tests
docs/             the method, and what makes the deck, the idea document and the film
submission/       film, deck and idea document
```

### The API

The server answers with JSON. While it runs, a page to try it is at http://localhost:8786/docs.

| Request | What it does |
|---|---|
| `GET /api/health` | Is the server alive? |
| `GET /api/highways?q=nh-48` | Places on divided highways whose name or number fits |
| `POST /api/checks` | Start a check. Body: `{"lat": 21.756, "lon": 75.157}`, optional `date`, `name` and `also` for up to nine more places |
| `GET /api/checks/{id}` | How far is it? |
| `DELETE /api/checks/{id}` | Stop it |
| `POST /api/stream` | One check in one request, with progress line by line. Used online |
| `POST /api/settle` | One verdict for places that were measured one by one |
| `GET /data/roads/{id}.json` | The finished result |

### Automatic tests

`python -m pytest` runs 86 tests. They check, among other things, that

- nothing is found on an empty road, and a parked vehicle is not a moving one,
- planted vehicles come back with their speed, and a slow-down has its full size,
- random days rarely raise a false alarm, and few photos give no verdict,
- the website shows what the engine measures,
- bad questions are refused, and no other files can be reached through the server.

### Change it

```bash
cd web && npm install && npm run dev      # work on the website, with the server running beside it
cd web && npm run build                   # build it into flyover/static
python tools/build_proof.py               # run every check again, about two minutes
python tools/readme.py                    # write the measured numbers into this file
python tools/deploy.py                    # put it online with Vercel
python tools/pack.py                      # pack the ZIP
```

The tables in section 6 are written by `tools/readme.py` from the measured data, so text and results cannot drift apart. To build the deck, the idea document or the film again: `pip install -r docs/requirements.txt`, then see the first lines of the scripts in `docs/`.

## 11. Questions and answers

**Is a photo with 10 m pixels sharp enough?** To see what a truck looks like, no. To see that a bright spot moved 20 m between two colours, yes. One single truck is off by 8.5 km/h on average. Many trucks together give a good average.

**How do you know it is right?** We gave it exams with known answers, see [section 6](#6-results). The most important one slows down all real traffic in real photos by 5 km/h. It measured 5.1.

**Why Finland?** Finland publishes the speed of every single vehicle that passes its road sensors, with the time. We needed that to compare truck by truck.

**Did the cameras fail?** We do not say that. For trucks and buses, late in the morning, the speed did not go down on the measured parts.

**Why not Google traffic data?** It gives one average of the phones on the road. It does not show the trucks by themselves.

**Why not speed guns and cameras?** Both are good, from the day they stand there. They cannot go back to the time before a fix.

**Does it work at night?** Not with photos. Radar satellites also see at night. Over 17 highways they already show moving trucks, but not yet for one single road.

**Can it be used for fines?** No. It measures traffic, not drivers. Nobody can be identified.

**Why does a chart show pale dots?** They are slow vehicles that were too faint to find. FLYOVER works out how many there must be, and the averages count them.

**What if my highway is not in the list?** Use the live check. It works for any divided highway in India.

## 12. Words we use

| Word | Meaning |
|---|---|
| Fix | Anything done to make a road safer: a camera, a hump, bar markings, a sign |
| Stretch | The piece of highway that is measured together, about 9 km, or up to 23 km on the expressways |
| Clear day | A day with a photo in which the road is not hidden by clouds |
| Likely range | The true value lies in it in 95 of 100 cases, as far as chance is concerned |
| Verdict | The answer to "did the fix work?" |
| Wrong way | A find that seems to drive against the traffic. Nearly always a mistake, and used to count mistakes |
| Trucks and buses | Large vehicles between 35 and 100 km/h. A few vans and cars are among them |

## 13. Sources

- Road deaths: [Road Accidents in India 2025](https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%202025.pdf), Ministry of Road Transport and Highways.
- Speed and risk: World Health Organization, *Road traffic injuries*. The formula is Nilsson's power model.
- Fines on the Mumbai–Pune Expressway: [PTI in The Week, August 2025](https://www.theweek.in/wire-updates/national/2025/08/10/bes12-mh-echallans-expressway.html).
- Cameras on the Bengaluru–Mysuru Expressway: [Star of Mysore](https://starofmysore.com/mysuru-bengaluru-highway-nh-275-installation-of-60-ai-based-cameras-begins/amp), [Asianet Newsable](https://newsable.asianetnews.com/karnataka-news/accidents-on-bengaluru-mysuru-expressway-drop-by-75-after-itms-installation-vkp-somsn9).
- Speed gun near Debra: [Kumar and Maitra, IIT Kharagpur, 2024](https://doi.org/10.11175/easts.15.271).
- Speed gun between Delhi and Karnal: [Velmurugan, Madhu and Reddy, CRRI, 2004](https://wctrs-society.com/wp-content/uploads/abstracts/istanbul/2165.pdf).
- Physical measures on NH-16: [IIT Kharagpur and Road Safety Network, June 2026](https://www.motorindiaonline.in/iit-kharagpur-study-finds-speed-management-interventions-cut-fatal-crash-risk-on-indian-highways/).
- The time between the colours: Binet and others, 2022, *Accurate Sentinel-2 inter-band time delays*, as used in [arXiv 2608.22116](https://arxiv.org/abs/2608.22116).
- The three-dot effect: Fisser and others, 2022, and HeiGIT and others, 2026.
- Putting missed objects back in: Lynden-Bell, 1971.
