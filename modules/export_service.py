import csv, io

def rows_to_csv(rows):
    if not rows: return ""
    out=io.StringIO(); writer=csv.DictWriter(out,fieldnames=list(rows[0].keys())); writer.writeheader(); writer.writerows(rows); return out.getvalue()
