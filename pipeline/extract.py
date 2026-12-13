"""Read the needed columns of the statewide parcel geodatabase into Parquet (no geometry)."""
import sys
import pyogrio.raw as raw
import pyarrow.parquet as pq

COLS = ["STATEID", "PARCELID", "OWNERNME1", "OWNERNME2", "PSTLADRESS", "SITEADRESS", "PLACENAME", "ZIPCODE",
        "CNTASSDVALUE", "LNDVALUE", "IMPVALUE", "PROPCLASS", "AUXCLASS", "CONAME", "LONGITUDE", "LATITUDE"]
_, table = raw.read_arrow(sys.argv[1], read_geometry=False, columns=COLS)
pq.write_table(table, sys.argv[2])
print(table.num_rows, "parcels")
