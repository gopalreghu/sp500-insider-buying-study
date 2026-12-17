"""SEC Insider Transactions Data Sets (Forms 3/4/5) -> insider purchases and sales.

Each quarterly zip has SUBMISSION (one row per filing: issuer, filing date, form type),
REPORTINGOWNER (filer, role, title) and NONDERIV_TRANS (the trades).
P = open-market or private purchase, S = open-market or private sale.
"""

import re
import zipfile

import numpy as np
import pandas as pd

CEO_CFO = re.compile(r"\bCEO\b|CHIEF EXECUTIVE|\bCFO\b|CHIEF FINANCIAL|\bC\.E\.O\b|\bC\.F\.O\b",
                     re.IGNORECASE)


def _read(z, name, cols):
    return pd.read_csv(z.open(name), sep="\t", dtype=str, usecols=cols, quoting=3, on_bad_lines="skip")


def load_quarter(path, ciks=None):
    """One row per P or S trade on a Form 4, with filer roles. 4/A amendments are dropped so nothing is counted twice."""
    z = zipfile.ZipFile(path)
    sub = _read(z, "SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE",
                                      "ISSUERCIK", "ISSUERNAME",
                                      "ISSUERTRADINGSYMBOL"])
    sub = sub[sub["DOCUMENT_TYPE"] == "4"].copy()
    sub["cik"] = pd.to_numeric(sub["ISSUERCIK"], errors="coerce")
    if ciks is not None:
        sub = sub[sub["cik"].isin(ciks)]
    tr = _read(z, "NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE",
                                         "EQUITY_SWAP_INVOLVED",
                                         "TRANS_SHARES", "TRANS_PRICEPERSHARE", "TRANS_ACQUIRED_DISP_CD"])
    tr = tr[tr["TRANS_CODE"].isin(["P", "S"]) & tr["ACCESSION_NUMBER"].isin(sub["ACCESSION_NUMBER"])].copy()
    own = _read(z, "REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK",
                                          "RPTOWNER_RELATIONSHIP", "RPTOWNER_TITLE"])
    own = own[own["ACCESSION_NUMBER"].isin(tr["ACCESSION_NUMBER"])]
    rel = own["RPTOWNER_RELATIONSHIP"].fillna("")
    own = own.assign(is_officer=rel.str.contains("Officer", case=False),
                     is_director=rel.str.contains("Director", case=False),
                     is_10pct=rel.str.contains("TenPercent", case=False),
                     is_ceo_cfo=own["RPTOWNER_TITLE"].fillna("").str.contains(CEO_CFO))
    roles = own.groupby("ACCESSION_NUMBER").agg(owner_cik=("RPTOWNERCIK", "first"),
                                                owners=("RPTOWNERCIK", "nunique"),
                                                is_officer=("is_officer", "any"),
                                                is_director=("is_director", "any"),
                                                is_10pct=("is_10pct", "any"),
                                                is_ceo_cfo=("is_ceo_cfo", "any"),
                                                title=("RPTOWNER_TITLE", "first")).reset_index()
    df = tr.merge(sub, on="ACCESSION_NUMBER").merge(roles, on="ACCESSION_NUMBER", how="left")
    df["shares"] = pd.to_numeric(df["TRANS_SHARES"], errors="coerce")
    df["price"] = pd.to_numeric(df["TRANS_PRICEPERSHARE"], errors="coerce")
    df["value"] = df["shares"] * df["price"]
    df["filing_date"] = pd.to_datetime(df["FILING_DATE"], format="%d-%b-%Y", errors="coerce")
    df["trans_date"] = pd.to_datetime(df["TRANS_DATE"], format="%d-%b-%Y", errors="coerce")
    ok = (df["shares"] > 0) & (df["price"] > 0) & (df["EQUITY_SWAP_INVOLVED"].fillna("0").isin(["0", "false", "False"]))
    ok &= np.where(df["TRANS_CODE"] == "P", df["TRANS_ACQUIRED_DISP_CD"] == "A",
                   df["TRANS_ACQUIRED_DISP_CD"] == "D")
    df = df[ok & df["filing_date"].notna()]
    df["quarter_file"] = path.name
    return df[["ACCESSION_NUMBER", "cik", "ISSUERNAME", "ISSUERTRADINGSYMBOL", "filing_date",
               "trans_date", "TRANS_CODE",
               "shares", "price", "value", "owner_cik", "owners", "is_officer", "is_director",
               "is_10pct", "is_ceo_cfo",
               "title", "quarter_file"]].rename(columns={"ACCESSION_NUMBER": "accession",
                                                         "ISSUERNAME": "issuer",
                                                         "ISSUERTRADINGSYMBOL": "issuer_symbol",
                                                         "TRANS_CODE": "code"})


def load_all(folder, ciks=None):
    files = sorted(folder.glob("*_form345.zip"))
    if not files:
        raise FileNotFoundError(f"no *_form345.zip files in {folder}")
    return pd.concat([load_quarter(f, ciks) for f in files], ignore_index=True).drop_duplicates()


def role(df):
    """Most senior role on the filing: CEO/CFO > other officer > director > 10% owner."""
    return pd.Series(np.select([df["is_ceo_cfo"].fillna(False), df["is_officer"].fillna(False),
                                df["is_director"].fillna(False), df["is_10pct"].fillna(False)],
                               ["CEO/CFO", "other officer", "director", "10% owner only"], "other"),
                               index=df.index)
