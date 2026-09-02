"""Extraction depuis du CSV/TSV."""
import csv
import io


def extract_csv(content: str, url: str = "") -> dict:
    sample = content[:1024]
    delimiter = "\t" if "\t" in sample and "," not in sample else ","
    try:
        reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
        rows = [row for row in reader if any(v.strip() for v in row.values())]
    except csv.Error:
        rows = []
    return {"rows": rows[:200], "text": ""}
