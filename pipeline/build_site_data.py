"""Write compact JSON for the web map: corporate-owned homes as points + county stats."""
import json, sys, re
import pandas as pd

homes = pd.read_parquet(sys.argv[1])
counties_geo = json.load(open(sys.argv[2]))
out = sys.argv[3]

homes["CONAME"] = homes.CONAME.str.title().str.replace("St Croix", "St. Croix").str.replace("Fond Du Lac", "Fond du Lac")
# portfolio = owners sharing a normalized mailing address (fallback: owner name)
for col in ["OWNERNME1","SITEADRESS","PLACENAME","PSTLADRESS"]:
    homes[col] = homes[col].fillna("")
c = homes[homes.owner_class == "corporate"].copy()
c["pkey"] = c.mail_norm.where(c.mail_norm.str.len() > 0, c.OWNERNME1.str.upper())
psize = c.groupby("pkey").size()
c["portfolio"] = c.pkey.map(psize)
pname = c.groupby("pkey").OWNERNME1.agg(lambda x: x.value_counts().index[0].strip())
c = c[c.LATITUDE.between(42, 47.5) & c.LONGITUDE.between(-93.5, -86)]

owners = sorted(set(c.OWNERNME1.fillna("").str.strip()))
oidx = {o: i for i, o in enumerate(owners)}
nat = sorted(c.national.dropna().unique())
nidx = {n: i + 1 for i, n in enumerate(nat)}
cos = sorted(homes.CONAME.dropna().unique())
cidx = {n: i for i, n in enumerate(cos)}

pts = []
midx = {}
for r in c.itertuples():
    pts.append([round(r.LONGITUDE, 5), round(r.LATITUDE, 5), oidx[(r.OWNERNME1 or "").strip()],
                (r.SITEADRESS or "").strip(), (r.PLACENAME or "").strip(), cidx.get(r.CONAME, -1),
                1 if r.out_of_state else 0, nidx.get(r.national, 0), int(r.portfolio),
                midx.setdefault(r.PSTLADRESS.strip(), len(midx))])

stats = homes.groupby("CONAME").owner_class.value_counts().unstack(fill_value=0)
county_stats = {}
for co, row in stats.iterrows():
    tot = int(row.sum())
    county_stats[co] = {k: int(v) for k, v in row.items()} | {"total": tot}

# top portfolios statewide
top = (c.groupby("pkey").agg(n=("STATEID", "size"), owner=("OWNERNME1", lambda x: x.value_counts().index[0].strip()),
        llcs=("OWNERNME1", "nunique"), county=("CONAME", lambda x: x.value_counts().index[0]),
        oos=("out_of_state", "max"), national=("national", lambda x: x.dropna().iloc[0] if x.notna().any() else ""))
       .sort_values("n", ascending=False))
top = top[top.index.str.len() > 0].head(50)
toplist = [{"name": r.owner, "mail": k, "n": int(r.n), "llcs": int(r.llcs), "county": r.county, "oos": bool(r.oos), "national": r.national} for k, r in top.iterrows()]

natl = c.groupby("national").agg(n=("STATEID", "size"), counties=("CONAME", lambda x: ", ".join(f"{k} {v}" for k, v in x.value_counts().head(3).items()))).sort_values("n", ascending=False)
natlist = [{"name": k, "n": int(r.n), "where": r.counties} for k, r in natl.iterrows()]

totals = homes.owner_class.value_counts().to_dict()
json.dump({"owners": owners, "national": nat, "counties": cos, "mail": list(midx), "points": pts}, open(f"{out}/points.json", "w"), separators=(",", ":"))
geo = {"type": "FeatureCollection", "features": []}
for f in counties_geo["features"]:
    if f["properties"]["STATE"] == "55":
        name = f["properties"]["NAME"].replace("Saint Croix", "St. Croix")
        f["properties"] = {"name": name}
        geo["features"].append(f)
json.dump({"geo": geo, "stats": county_stats, "top": toplist, "nationalFirms": natlist,
           "totals": {k: int(v) for k, v in totals.items()}, "corporatePoints": len(pts),
           "outOfState": int(c.out_of_state.sum())}, open(f"{out}/summary.json", "w"), separators=(",", ":"))
missing = [f["properties"]["name"] for f in geo["features"] if f["properties"]["name"] not in county_stats]
print(len(pts), "points; counties without stats:", missing)
