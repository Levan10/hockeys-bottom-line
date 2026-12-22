"""Static team facts: ESPN-to-NHL codes, names, arena location and time zone, and Forbes finances."""
ESPN = {"LA": "LAK", "NJ": "NJD", "SJ": "SJS", "TB": "TBL", "UTAH": "UTA"}

# arena latitude, longitude, time zone
ARENA = {
 "ANA": (33.81, -117.88, "America/Los_Angeles"), "ARI": (33.43, -111.93, "America/Phoenix"),
 "BOS": (42.37, -71.06, "America/New_York"), "BUF": (42.88, -78.88, "America/New_York"),
 "CGY": (51.04, -114.05, "America/Edmonton"), "CAR": (35.80, -78.72, "America/New_York"),
 "CHI": (41.88, -87.67, "America/Chicago"), "COL": (39.75, -105.01, "America/Denver"),
 "CBJ": (39.97, -83.01, "America/New_York"), "DAL": (32.79, -96.81, "America/Chicago"),
 "DET": (42.34, -83.06, "America/New_York"), "EDM": (53.55, -113.50, "America/Edmonton"),
 "FLA": (26.16, -80.33, "America/New_York"), "LAK": (34.04, -118.27, "America/Los_Angeles"),
 "MIN": (44.94, -93.10, "America/Chicago"), "MTL": (45.50, -73.57, "America/Toronto"),
 "NSH": (36.16, -86.78, "America/Chicago"), "NJD": (40.73, -74.17, "America/New_York"),
 "NYI": (40.72, -73.72, "America/New_York"), "NYR": (40.75, -73.99, "America/New_York"),
 "OTT": (45.30, -75.93, "America/Toronto"), "PHI": (39.90, -75.17, "America/New_York"),
 "PIT": (40.44, -79.99, "America/New_York"), "SJS": (37.33, -121.90, "America/Los_Angeles"),
 "SEA": (47.62, -122.35, "America/Los_Angeles"), "STL": (38.63, -90.20, "America/Chicago"),
 "TBL": (27.94, -82.45, "America/New_York"), "TOR": (43.64, -79.38, "America/Toronto"),
 "UTA": (40.77, -111.90, "America/Denver"), "VAN": (49.28, -123.11, "America/Vancouver"),
 "VGK": (36.10, -115.18, "America/Los_Angeles"), "WSH": (38.90, -77.02, "America/New_York"),
 "WPG": (49.89, -97.14, "America/Winnipeg")}

ATL = "BOS BUF DET FLA MTL OTT TBL TOR".split()
MET = "CAR CBJ NJD NYI NYR PHI PIT WSH".split()
CEN = "CHI COL DAL MIN NSH STL UTA WPG ARI".split()
PAC = "ANA CGY EDM LAK SJS SEA VAN VGK".split()
DIVISION = {t: d for d, ts in {"ATL": ATL, "MET": MET, "CEN": CEN, "PAC": PAC}.items() for t in ts}

# Forbes 2026 list: estimated team revenue for 2025-26, US$ millions
FORBES_REVENUE = dict(TOR=360, NYR=322, MTL=352, EDM=438, LAK=384, BOS=325, CHI=290, PHI=375, WSH=285,
    DET=258, NJD=321, NYI=242, VGK=272, TBL=319, DAL=242, CAR=230, VAN=251, COL=244, CGY=218, MIN=252,
    FLA=224, PIT=251, SEA=243, NSH=230, STL=214, UTA=219, ANA=211, SJS=199, OTT=183, WPG=194, BUF=198, CBJ=168)

NAMES = dict(
    ANA="Anaheim Ducks", BOS="Boston Bruins", BUF="Buffalo Sabres", CAR="Carolina Hurricanes",
    CBJ="Columbus Blue Jackets", CGY="Calgary Flames", CHI="Chicago Blackhawks", COL="Colorado Avalanche",
    DAL="Dallas Stars", DET="Detroit Red Wings", EDM="Edmonton Oilers", FLA="Florida Panthers",
    LAK="Los Angeles Kings", MIN="Minnesota Wild", MTL="Montréal Canadiens", NJD="New Jersey Devils",
    NSH="Nashville Predators", NYI="New York Islanders", NYR="New York Rangers", OTT="Ottawa Senators",
    PHI="Philadelphia Flyers", PIT="Pittsburgh Penguins", SEA="Seattle Kraken", SJS="San Jose Sharks",
    STL="St. Louis Blues", TBL="Tampa Bay Lightning", TOR="Toronto Maple Leafs", UTA="Utah Mammoth",
    VAN="Vancouver Canucks", VGK="Vegas Golden Knights", WPG="Winnipeg Jets", WSH="Washington Capitals")
