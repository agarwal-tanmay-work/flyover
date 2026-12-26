"""Numbers that describe the satellites. Every value here has a source; see docs/METHOD.md."""

# Sentinel-2 does not take its colours at the same instant. Seconds after the blue photo.
# Source: Binet et al. 2022, "Accurate Sentinel-2 inter-band time delays" (CNES), as used by
# the 2026 European vehicle-speed dataset (arXiv 2608.22116).
BAND_DELAY = {"B02": 0.0, "B03": 0.527, "B04": 1.005}
BANDS = ("B02", "B03", "B04")  # blue, green, red
DELAYS = tuple(BAND_DELAY[b] for b in BANDS)

STEP = 2.5  # metres between samples along the road
KMH = 3.6  # metres per second to kilometres per hour

# Speeds the vehicle finder tries, km/h. Both signs, because the order of the colours flips
# between neighbouring sensor strips.
SPEED_GRID = tuple(range(-160, 161, 4))

# A slower reading is treated as "not moving or cannot tell".
MIN_SPEED = 35.0

# A faster one is no truck. Goods vehicles and buses in India carry speed limiters set to 80 km/h, and
# against the Finnish road sensors most finds above 100 km/h were cars, but only 3% of those below.
MAX_SPEED = 100.0

# ESA orbit page: mean altitude of Sentinel-2.
ALTITUDE_KM = 786

USER_AGENT = {"User-Agent": "flyover-road-safety/1.0"}

# The road without traffic is the median of this many photos, the ones closest in time. A road changes
# over the years: new asphalt, growing trees, another season. With all photos of several years as
# background, half of the vehicles drown in those changes.
AROUND = 9
