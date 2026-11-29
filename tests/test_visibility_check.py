"""One command an agent (or CI) runs for a whole-site check: ordered steps, gate report, top fixes, exit code."""
import json
from pathlib import Path

import visibility_check
from test_dev_mode import PROD, dev_server


def gates(out):
    return json.loads((out / "visibility.json").read_text())["gates"]


def test_live_run_writes_reports_scores_gates_and_fails_on_critical(site, tmp_path):
    out = tmp_path / "r"
    rc = visibility_check.main([site + "/", "--out", str(out), "--delay", "0", "--bot-pause", "0"])
    assert rc == 1                                            # fixture has a critical (noindex URL in sitemap)
    g = gates(out)
    assert g["G3"]["status"] == "FAIL" and g["G1"]["status"] == "FAIL"
    assert g["G0"]["status"] == "UNKNOWN" and g["G4"]["status"] == "UNKNOWN"   # human-judged gates never auto-pass
    report = (out / "GATE-REPORT.md").read_text()
    fixes = (out / "TOP-FIXES.md").read_text()
    assert "| G3 " in report and "noindex" in fixes and "references/" in fixes
    assert json.loads((out / "visibility.json").read_text())["bot_access"]   # bot checks ran in live mode


def test_dev_mode_clean_site_passes_and_skips_live_only_checks(tmp_path):
    srv, base = dev_server()
    out = tmp_path / "d"
    rc = visibility_check.main([base + "/", "--site-url", PROD, "--out", str(out), "--delay", "0"])
    srv.shutdown()
    data = json.loads((out / "visibility.json").read_text())
    assert rc == 0
    assert data["gates"]["G10"]["status"] == "N/A" and data["bot_access"] == []
    assert data["gates"]["G2"]["status"] == "PASS" and data["gates"]["G3"]["status"] == "PASS"


def test_rate_limited_audit_never_reports_pass(tmp_path, monkeypatch):
    import seo_lib
    import test_rate_limit
    monkeypatch.setattr(seo_lib, "MAX_RETRY_WAIT", 0.0)
    monkeypatch.setattr(seo_lib.time, "sleep", lambda s: None)
    monkeypatch.setattr(visibility_check.site_audit.time, "sleep", lambda s: None)
    srv, base, _ = test_rate_limit.server(limit_after=3)
    out = tmp_path / "rl"
    visibility_check.main([base + "/", "--site-url", "https://www.x.com", "--out", str(out), "--delay", "0"])
    srv.shutdown()
    g = gates(out)
    assert all(v["status"] != "PASS" for v in g.values()), g
