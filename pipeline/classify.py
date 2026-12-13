"""Classify Wisconsin parcel owners as corporate, individual, trust, government, etc."""
import re, sys
import pandas as pd

UNKNOWN = re.compile(r"^(NOT AVAILABLE NOT AVAILABLE|NOT AVAILABLE|CURRENT OWNER|OWNER UNKNOWN|UNKNOWN|NONE|REDACTED)?$")
GOV = re.compile(r"\b(CITY OF|COUNTY OF|COUNTY|STATE OF WIS|STATE OF WI|VILLAGE OF|TOWN OF|HOUSING AUTH\w*|UNITED STATES|USA|REDEVELOPMENT|CDA|SCHOOL DIST\w*|BOARD OF REGENTS|UNIV OF WIS|SECRETARY OF|DEPT OF|DEPARTMENT OF|HUD|WHEDA|TRIBE|NATION|BAND OF \w+|INDIAN COMMUNITY)\b")
LENDER = re.compile(r"\b(BANK|BANCORP|MORTGAGE|FEDERAL NATIONAL|FANNIE MAE|FREDDIE MAC|FEDERAL HOME LOAN|CREDIT UNION|SAVINGS|NATIONAL ASSOCIATION|TRUST NA|TRUSTEE FOR|NATIONSTAR|LOAN SERVICING|LENDING)\b")
NONPROFIT = re.compile(r"\b(CONDO\w*|CONDOMINIUM|HOMEOWNERS|ASSOCIATION|ASSN|CHURCH|HABITAT|PARISH|CONGREGATION|MINISTR\w*|DIOCESE|ARCHDIOCESE|SYNOD|COMMUNITY LAND TRUST|COMMUNITY LAND|FOUNDATION|NEIGHBORHOOD|HOMEOWNERS INIT\w*|SCATTERED SITES?)\b")
CORP = re.compile(r"\b(LLC|L L C|LC|INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LP|L P|LLP|LTD|LIMITED|PARTNERSHIP|PARTNERS|HOLDINGS?|PROPERTIES|PROPERTY|INVESTMENTS?|INVESTORS|INVEST|VENTURES?|CAPITAL|REALTY|REAL ESTATE|RENTALS?|MANAGEMENT|MGMT|ENTERPRISES?|GROUP|FUND|BORROWER|ASSETS?|ACQUISITIONS?|REIT|PROPCO|SFR|DEVELOPMENT|BUILDERS?|HOMES|HOUSING|APARTMENTS?|APTS|ASSOCIATES|PROPS?|HLDGS?|INV|INVS|PTNRSHP|PRTSHP|PTSHP|PTNRS)\b|\bLL$")
ENTITY = re.compile(r"\b(LLC|L L C|INC|INCORPORATED|CORP|CORPORATION|COMPANY|LP|L P|LLP|LTD|LIMITED LIABILITY|SERIES)\b|\bLL$")
TRUST = re.compile(r"\b(TRUST|TRST|TR|REV|REVOC\w*|LIVING|LIV|ESTATE|EST OF|FAMILY TRUST)\b")

# National single-family rental operators: (parent, regex on owner name)
NATIONAL = [
    ("Invitation Homes", r"^INVITATION|^(\d{4}-\d+ )?IH\d? (PROPERTY|BORROWER)|^THR PROPERTY|^STARWOOD WAYPOINT|^PREEMINENT"),
    ("AMH (American Homes 4 Rent)", r"^AMH |^AMERICAN HOMES 4|^AH4R"),
    ("Tricon (Blackstone)", r"^TRICON|^TAH \d|^TAH[ -]|^SFR JV"),
    ("Home Partners of America (Blackstone)", r"^HPA |^HOME PARTNERS"),
    ("Progress Residential (Pretium)", r"^PROGRESS RESID|^PRETIUM|^FREO "),
    ("FirstKey Homes (Cerberus)", r"^FKH|^FIRSTKEY|^CERBERUS"),
    ("VineBrook Homes / NexPoint", r"^VINEBROOK|^NEXPOINT|^VB (ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE|TEN|ELEVEN|TWELVE)\b"),
    ("Amherst / Main Street Renewal", r"^AMHERST (LONG TERM|SFR|RESIDENTIAL|HOMES)|^MSR |^MAIN STREET RENEWAL|^ALTO \d|^ARMM INV"),
    ("SFR3", r"^SFR3"),
    ("Opendoor", r"^OPENDOOR"),
    ("Offerpad", r"^OFFERPAD"),
    ("Mynd / Roofstock / Arrived", r"^MYND |^ROOFSTOCK|^ARRIVED HOMES"),
    ("Bridge / Starwood / Other institutional", r"^BRIDGE SINGLE|^SOF[- ]XII|^RIPARIAN VPC|^HAVENBROOK|^FRONT YARD RESID"),
]
NATIONAL_RX = [(p, re.compile(r)) for p, r in NATIONAL]

def norm(s):
    s = s.upper() if isinstance(s, str) else ""
    s = re.sub(r"[.,'`]", "", s)
    return re.sub(r"\s+", " ", s).strip()

def classify(name):
    n = norm(name)
    if UNKNOWN.match(n):
        return "unknown"
    if GOV.search(n):
        return "government"
    if LENDER.search(n):
        return "lender"
    if NONPROFIT.search(n):
        return "nonprofit_assoc"
    if ENTITY.search(n):
        return "corporate"
    if TRUST.search(n):
        return "trust"
    if CORP.search(n):
        return "corporate"
    return "individual"

def national(name):
    n = norm(name)
    for p, rx in NATIONAL_RX:
        if rx.search(n):
            return p
    return None

def norm_addr(a):
    a = norm(a)
    a = re.sub(r"\b(SUITE|STE|UNIT|APT|#)\s*\S+", "", a)
    a = re.sub(r"(\d{5})-\d{4}", r"\1", a)
    return re.sub(r"\s+", " ", a).strip()

def main(src, out):
    df = pd.read_parquet(src)
    pc = df.PROPCLASS.fillna("")
    aux = df.AUXCLASS.fillna("")
    improved = (df.IMPVALUE.fillna(0) > 0) | (df.IMPVALUE.isna() & (df.CNTASSDVALUE.fillna(0) > df.LNDVALUE.fillna(0)))
    homes = df[pc.str.split(",").apply(lambda xs: "1" in xs) & improved & ~aux.str.contains("X")].copy()
    homes["owner_class"] = homes.OWNERNME1.map(classify)
    homes["national"] = homes.OWNERNME1.map(national)
    homes.loc[homes.national.notna(), "owner_class"] = "corporate"
    homes["mail_norm"] = homes.PSTLADRESS.map(norm_addr)
    homes["mail_state"] = homes.mail_norm.str.extract(r"\b([A-Z]{2}) \d{5}$")[0]
    homes["out_of_state"] = homes.mail_state.notna() & (homes.mail_state != "WI")
    homes.to_parquet(out)
    print(len(homes), "improved residential parcels")
    print(homes.owner_class.value_counts())

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
