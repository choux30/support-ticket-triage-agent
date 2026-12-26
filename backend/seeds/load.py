import json
import sys

from app.models import db, migrate, record, run
from app.services.intake import ingest
from app.services.metrics import snapshot

from .demo_dataset import dataset

if __name__ == "__main__":
    with db(True) as conn:
        migrate(conn)
        if not conn.execute("SELECT 1 FROM tickets LIMIT 1").fetchone():
            print(ingest(conn, dataset(), "seed")["added"])
            run(conn)
        if "--export" in sys.argv:
            record(conn, "export", scope="synthetic demo")
            from app.registry import ROOT

            data = snapshot(conn)
            assert (
                all(t["source"] == "seed" and not t.get("corrected") for t in data["tickets"])
                and not data["history"]
                and not data["confirmed"]
            )
            (ROOT.parent / "frontend/seed.json").write_text(json.dumps(data))
        print(conn.execute("SELECT parent_id,member_count FROM clusters").fetchall())
