"""Synthetic review confined to LocalCase temporary directories."""
from contextlib import contextmanager
from datetime import date
import json
from unittest.mock import patch

from c6_support import kit
import provenance
import rights
import standards


@contextmanager
def reviewed(entries, key, origin="original"):
    assert kit.OUT != kit.ROOT / "work" / "distribution"
    lookup = standards.registry
    tables = {name: lookup(name) for name in ("provenance/components", "provenance/rights")}
    source = tables["provenance/components"][key]
    source.update(origin=origin, author="fixture", license="fixture",
                  reviewStatus="confirmed", redistribution="confirmed")
    row = tables["provenance/rights"][key]
    row.update(origin=origin, uses=dict.fromkeys(rights.USES, "confirmed"))

    def registry(name):
        return tables[name] if name in tables else lookup(name)

    with patch.object(standards, "registry", registry), patch.object(provenance, "registry", registry):
        folder = rights.init(entries, key)
        form = json.loads((folder / "REVIEW.json").read_bytes())
        body = b"synthetic evidence only"
        (folder / "evidence" / "example.txt").write_bytes(body)
        for name in rights.NOTES:
            (folder / name).write_bytes(body)
        form.update(reviewedOn=date.today().isoformat(), uses=row["uses"], evidence={"example.txt": kit.sha(body)})
        (folder / "REVIEW.json").write_bytes(kit.encode(form))
        yield folder, row, source
