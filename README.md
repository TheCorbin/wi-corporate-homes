# Who owns Wisconsin's homes

A public map of Wisconsin homes owned by companies and LLCs rather than people.

- **Data:** Wisconsin Statewide Parcel Map Initiative, V12 (2026), State Cartographer's Office.
- **Homes:** parcels with residential class (`PROPCLASS` includes 1), building value above 0, and no exemption (`AUXCLASS` empty). About 2.10 million.
- **Owners:** sorted by name in `pipeline/classify.py` into corporate, individual, trust (counted with people), government, lender, nonprofit/association and unknown (withheld). National rental firms are matched by their subsidiary naming patterns.
- **Portfolios:** company-owned homes grouped by normalized tax-bill mailing address.
- **Privacy:** only company-owned homes are mapped and named.
- **Gaps:** Kenosha County withholds all owner names; Dane County about 1 in 8.

## Rebuild

```
pip install -r requirements.txt
pipeline/run.sh   # downloads ~760 MB, writes site/points.json and site/summary.json
```

The `Rebuild map data` workflow does this on a schedule or on demand; `Deploy site` publishes `site/` to GitHub Pages.
