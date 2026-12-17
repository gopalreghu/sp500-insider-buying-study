import json
import zipfile

import numpy as np
import pandas as pd
import pytest

from insiders.prices import compound, daily_returns, equal_weight_index, parse_chart
from insiders.sec import load_quarter, role
from insiders.study import (build_events, clustered_mean, entry_index, event_returns,
                            newey_west_mean, strategy,
                            universe)


def _tsv(rows):
    return "\n".join("\t".join(map(str, r)) for r in rows) + "\n"


@pytest.fixture
def sec_zip(tmp_path):
    sub = [["ACCESSION_NUMBER", "FILING_DATE", "PERIOD_OF_REPORT", "DATE_OF_ORIG_SUB", "NO_SECURITIES_OWNED",
            "NOT_SUBJECT_SEC16", "FORM3_HOLDINGS_REPORTED", "FORM4_TRANS_REPORTED", "DOCUMENT_TYPE",
            "ISSUERCIK",
            "ISSUERNAME", "ISSUERTRADINGSYMBOL", "REMARKS", "AFF10B5ONE"],
           ["A1", "05-JAN-2024", "03-JAN-2024", "", "", "0", "", "", "4", "0000000111", "Acme",
            "ACME", "", "0"],
           ["A2", "05-JAN-2024", "03-JAN-2024", "", "", "0", "", "", "4", "0000000111", "Acme",
            "ACME", "", "0"],
           ["A3", "06-JAN-2024", "03-JAN-2024", "", "", "0", "", "", "4/A", "0000000111", "Acme",
            "ACME", "", "0"],
           ["A4", "10-JAN-2024", "08-JAN-2024", "", "", "0", "", "", "4", "0000000999", "Other",
            "OTH", "", "0"]]
    own = [["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNERNAME", "RPTOWNER_RELATIONSHIP",
            "RPTOWNER_TITLE", "RPTOWNER_TXT",
            "RPTOWNER_STREET1", "RPTOWNER_STREET2", "RPTOWNER_CITY", "RPTOWNER_STATE", "RPTOWNER_ZIPCODE",
            "RPTOWNER_STATE_DESC", "FILE_NUMBER"],
           ["A1", "9001", "Boss", "Officer,Director", "President and CEO", "", "", "", "", "", "", "", ""],
           ["A2", "9002", "Board", "Director", "", "", "", "", "", "", "", "", ""],
           ["A3", "9001", "Boss", "Officer", "CEO", "", "", "", "", "", "", "", ""],
           ["A4", "9003", "X", "Officer", "CFO", "", "", "", "", "", "", "", ""]]
    hdr = ["ACCESSION_NUMBER", "NONDERIV_TRANS_SK", "SECURITY_TITLE", "SECURITY_TITLE_FN",
           "TRANS_DATE", "TRANS_DATE_FN",
           "DEEMED_EXECUTION_DATE", "DEEMED_EXECUTION_DATE_FN", "TRANS_FORM_TYPE", "TRANS_CODE",
           "EQUITY_SWAP_INVOLVED",
           "EQUITY_SWAP_TRANS_CD_FN", "TRANS_TIMELINESS", "TRANS_TIMELINESS_FN", "TRANS_SHARES",
           "TRANS_SHARES_FN",
           "TRANS_PRICEPERSHARE", "TRANS_PRICEPERSHARE_FN", "TRANS_ACQUIRED_DISP_CD",
           "TRANS_ACQUIRED_DISP_CD_FN",
           "SHRS_OWND_FOLWNG_TRANS", "SHRS_OWND_FOLWNG_TRANS_FN", "VALU_OWND_FOLWNG_TRANS",
           "VALU_OWND_FOLWNG_TRANS_FN",
           "DIRECT_INDIRECT_OWNERSHIP", "DIRECT_INDIRECT_OWNERSHIP_FN", "NATURE_OF_OWNERSHIP",
           "NATURE_OF_OWNERSHIP_FN"]

    def tr(acc, code, sh, px, ad):
        r = [""] * len(hdr)
        r[0], r[1], r[4], r[9], r[10], r[14], r[16], r[18] = acc, "1", "03-JAN-2024", code, "0", sh, px, ad
        return r
    trans = [hdr, tr("A1", "P", 1000, 50, "A"), tr("A2", "P", 100, 50, "A"), tr("A2", "M", 500, 10, "A"),
             tr("A3", "P", 1000, 50, "A"), tr("A4", "S", 10, 5, "D")]
    p = tmp_path / "2024q1_form345.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("SUBMISSION.tsv", _tsv(sub))
        z.writestr("REPORTINGOWNER.tsv", _tsv(own))
        z.writestr("NONDERIV_TRANS.tsv", _tsv(trans))
    return p


def test_load_quarter_keeps_purchases_and_sales_only_on_original_form4(sec_zip):
    df = load_quarter(sec_zip, ciks={111, 999})
    assert set(df["accession"]) == {"A1", "A2",
                                    "A4"}             # 4/A amendment dropped, option exercise (M) dropped
    a1 = df[df["accession"] == "A1"].iloc[0]
    assert a1["value"] == 50_000 and a1["is_ceo_cfo"] and a1["is_director"]
    assert list(role(df.sort_values("accession"))) == ["CEO/CFO", "director", "CEO/CFO"]
    assert load_quarter(sec_zip, ciks={999})["accession"].tolist() == ["A4"]


def test_events_and_entry_timing(sec_zip):
    tr = load_quarter(sec_zip, ciks={111})
    uni = universe(pd.DataFrame({"Symbol": ["ACME"], "Security": ["Acme"], "GICS Sector": ["X"],
                                 "Date added": ["2000-01-01"], "CIK": [111]}))
    ev = build_events(tr, uni)
    assert len(ev) == 1 and ev.iloc[0]["value"] == 55_000 and ev.iloc[0]["insiders"] == 2 and ev.iloc[0]["cluster"]
    dates = pd.DatetimeIndex(["2024-01-04", "2024-01-05", "2024-01-08", "2024-01-09"])
    # filed on Fri 5 Jan -> buy at the close of the next trading day, Mon 8 Jan (never the filing day itself)
    assert entry_index(dates, ev["filing_date"]).tolist() == [2]


def test_event_returns_and_strategy_on_synthetic_prices():
    dates = pd.bdate_range("2024-01-01", periods=200)
    px = pd.DataFrame({"ACME": 100 * 1.001 ** np.arange(200), "SPY": 100.0, "RSP": 100.0,
                       "OTH": 50.0}, index=dates)
    ret = daily_returns(px)
    ew = equal_weight_index(ret)
    ev = pd.DataFrame({"ticker": ["ACME"], "filing_date": [dates[10]], "cik": [1], "value": [1e5],
                       "top_role": ["CEO/CFO"]})
    er = event_returns(ev, px, (1 + ew.fillna(0)).cumprod(), horizons=(5,))
    assert er["ret_5"].iloc[0] == pytest.approx(1.001 ** 5 - 1)
    assert er["abn_spy_5"].iloc[0] == pytest.approx(1.001 ** 5 - 1)
    st = strategy(ev, px, ret, ew, hold=5)
    held_days = st.index[st["stocks_held"] > 0]
    assert len(held_days) == 5 and held_days[0] == dates[12]       # entry close on day 11, returns from day 12


def test_equal_weight_index_respects_join_dates():
    dates = pd.bdate_range("2024-01-01", periods=4)
    ret = pd.DataFrame({"A": [np.nan, 0.01, 0.01, 0.01], "B": [np.nan, 0.05, 0.05, 0.05]}, index=dates)
    ew = equal_weight_index(ret, {"B": dates[2]})
    assert ew.iloc[1] == pytest.approx(0.01) and ew.iloc[2] == pytest.approx(0.03)


def test_parse_chart_and_stats():
    j = {"chart": {"result": [{"meta": {"exchangeTimezoneName": "America/New_York"},
                               "timestamp": [1700058600, 1700145000],
                               "indicators": {"adjclose": [{"adjclose": [10.0, 11.0]}]}}]}}
    s = parse_chart(json.dumps(j))
    assert list(s.index.strftime("%Y-%m-%d")) == ["2023-11-15", "2023-11-16"] and s.iloc[1] == 11.0
    assert parse_chart(json.dumps({"chart": {"result": None}})) is None
    assert compound(pd.Series([0.1, 0.1])) == pytest.approx(0.21)
    m, se, n = clustered_mean(pd.Series([1.0, 2.0, 3.0, 4.0]), pd.Series(["a", "b", "c", "d"]))
    assert m == 2.5 and n == 4 and se == pytest.approx(np.std([1, 2, 3, 4], ddof=1) / 2)
    mu, se = newey_west_mean(np.ones(10) + np.arange(10) * 0.0)
    assert mu == 1.0 and se == 0.0
