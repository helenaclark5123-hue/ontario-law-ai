"""Stage 1: Download Ontario laws from the A2AJ dataset and save them to data/.

The A2AJ "canadian-laws" dataset (Osgoode Hall / TMU) has one file per
jurisdiction and type. We download the Ontario statutes and regulations files,
pick out our laws and the regulations made under them, and save each one as a
JSON file.
"""

import quiet  # noqa: F401  (must come before the AI libraries)

import json
import re
from pathlib import Path

import pandas as pd
from huggingface_hub import hf_hub_download

DATA_DIR = Path(__file__).parent / "data"

# Exact English names as they appear in the dataset.
# Note: there is also a "Consumer Protection Act, 2023", but it is a newer
# replacement that is mostly not in force yet, so we use the 2002 Act.
LAWS = [
    "Residential Tenancies Act, 2006",
    "Employment Standards Act, 2000",
    "Consumer Protection Act, 2002",
    "Occupational Health and Safety Act",
    "Highway Traffic Act",
    "Human Rights Code",
    "Workplace Safety and Insurance Act, 1997",
    "Family Law Act",
    "Ontario Works Act, 1997",
    "Ontario Disability Support Program Act, 1997",
    "Children's Law Reform Act",
    "Payday Loans Act, 2008",
    "Collection and Debt Settlement Services Act",
    "Condominium Act, 1998",
    "Trespass to Property Act",
    "Liquor Licence and Control Act, 2019",
    "Cannabis Control Act, 2017",
    "Education Act",
    "Health Care Consent Act, 1996",
    "Mental Health Act",
    "Personal Health Information Protection Act, 2004",
    "Provincial Offences Act",
    "Courts of Justice Act",
    "Dog Owners' Liability Act",
    "Smoke-Free Ontario Act, 2017",
    "Child, Youth and Family Services Act, 2017",
    "Fixing Long-Term Care Act, 2021",
]

# Regulations made under those Acts that fill gaps the Acts leave (detailed
# rules, amounts and definitions). "name" is the short citation the assistant
# cites; "skip_schedules" leaves out long schedules (e.g. Reg. 619's lists of
# highway stretches) that would add noise to search.
REGULATIONS = [
    {"citation": "O Reg 516/06", "title": "General", "parent": "Residential Tenancies Act, 2006"},
    {"citation": "O Reg 290/98", "title": "Business Practices Permissible to Landlords in Selecting Prospective Tenants",
     "parent": "Residential Tenancies Act, 2006"},
    {"citation": "O Reg 285/01", "title": "When Work Deemed to be Performed, Exemptions and Special Rules",
     "parent": "Employment Standards Act, 2000"},
    {"citation": "O Reg 288/01", "title": "Termination and Severance of Employment", "parent": "Employment Standards Act, 2000"},
    {"citation": "O Reg 17/05", "title": "General", "parent": "Consumer Protection Act, 2002"},
    {"citation": "O Reg 297/13", "title": "Occupational Health and Safety Awareness and Training",
     "parent": "Occupational Health and Safety Act"},
    {"citation": "RRO 1990, Reg 851", "title": "Industrial Establishments", "parent": "Occupational Health and Safety Act"},
    {"citation": "O Reg 339/94", "title": "Demerit Point System", "parent": "Highway Traffic Act"},
    {"citation": "O Reg 455/07", "title": "Races, Contests and Stunts", "parent": "Highway Traffic Act"},
    {"citation": "RRO 1990, Reg 619", "title": "Speed Limits", "parent": "Highway Traffic Act", "skip_schedules": True},
    {"citation": "O Reg 340/94", "title": "Drivers' Licences", "parent": "Highway Traffic Act"},
    {"citation": "O Reg 391/97", "title": "Child Support Guidelines", "parent": "Family Law Act"},
    {"citation": "O Reg 134/98", "title": "General", "parent": "Ontario Works Act, 1997"},
    {"citation": "O Reg 222/98", "title": "General", "parent": "Ontario Disability Support Program Act, 1997"},
    {"citation": "O Reg 98/09", "title": "General", "parent": "Payday Loans Act, 2008"},
    {"citation": "RRO 1990, Reg 74", "title": "General", "parent": "Collection and Debt Settlement Services Act"},
    {"citation": "O Reg 48/01", "title": "General", "parent": "Condominium Act, 1998"},
    {"citation": "O Reg 745/21", "title": "General", "parent": "Liquor Licence and Control Act, 2019"},
    {"citation": "O Reg 181/98", "title": "Identification and Placement of Exceptional Pupils", "parent": "Education Act"},
    {"citation": "O Reg 472/07", "title": "Behaviour, Discipline and Safety of Pupils", "parent": "Education Act"},
    {"citation": "O Reg 626/00", "title": "Small Claims Court Jurisdiction and Appeal Limit", "parent": "Courts of Justice Act"},
    {"citation": "O Reg 268/18", "title": "General", "parent": "Smoke-Free Ontario Act, 2017"},
    {"citation": "O Reg 493/17", "title": "Food Premises", "parent": "Health Protection and Promotion Act"},
]


def short_name(citation):
    """'O Reg 516/06' -> 'O. Reg. 516/06'; 'RRO 1990, Reg 619' -> 'R.R.O. 1990, Reg. 619'"""
    return citation.replace("RRO", "R.R.O.").replace("O Reg", "O. Reg.").replace(", Reg ", ", Reg. ")


for regulation in REGULATIONS:
    regulation["name"] = short_name(regulation["citation"])

# ---- Other provinces (core laws: renting, work, buying things, human rights) ----
PROVINCES = {"ON": "Ontario", "BC": "British Columbia", "AB": "Alberta", "SK": "Saskatchewan", "MB": "Manitoba",
             "NS": "Nova Scotia", "NB": "New Brunswick", "NL": "Newfoundland and Labrador", "PE": "Prince Edward Island",
             "QC": "Quebec", "YT": "Yukon", "NT": "Northwest Territories"}
SHORT = {"ON": "Ontario", "BC": "B.C.", "AB": "Alberta", "SK": "Sask.", "MB": "Manitoba", "NS": "N.S.", "NB": "N.B.",
         "NL": "N.L.", "PE": "P.E.I.", "QC": "Quebec", "YT": "Yukon", "NT": "N.W.T."}

# "dataset" is the exact name in the A2AJ dataset; "name" is how answers cite it.
# Names start with the province so they never clash with Ontario's (both have a
# "Human Rights Code").
PROVINCE_LAWS = [
    {"province": "BC", "dataset": "Residential Tenancy Act", "name": "B.C. Residential Tenancy Act", "topic": "Renting"},
    {"province": "BC", "dataset": "Employment Standards Act", "name": "B.C. Employment Standards Act", "topic": "Work"},
    {"province": "BC", "dataset": "Business Practices and Consumer Protection Act",
     "name": "B.C. Business Practices and Consumer Protection Act", "topic": "Buying things"},
    {"province": "BC", "dataset": "Human Rights Code", "name": "B.C. Human Rights Code", "topic": "Human rights"},
    {"province": "AB", "dataset": "Residential Tenancies Act", "name": "Alberta Residential Tenancies Act", "topic": "Renting"},
    {"province": "AB", "dataset": "Employment Standards Code", "name": "Alberta Employment Standards Code", "topic": "Work"},
    {"province": "AB", "dataset": "Consumer Protection Act", "name": "Alberta Consumer Protection Act", "topic": "Buying things"},
    {"province": "AB", "dataset": "Alberta Human Rights Act", "name": "Alberta Human Rights Act", "topic": "Human rights"},
    # Saskatchewan
    {"province": "SK", "citation": "SS 2006, c R-22.0001", "name": "Sask. Residential Tenancies Act, 2006", "topic": "Renting"},
    {"province": "SK", "citation": "SS 2013, c S-15.1", "name": "Sask. Saskatchewan Employment Act", "topic": "Work"},
    {"province": "SK", "citation": "SS 2013, c C-30.2", "name": "Sask. Consumer Protection and Business Practices Act",
     "topic": "Buying things"},
    {"province": "SK", "citation": "SS 2018, c S-24.2", "name": "Sask. Saskatchewan Human Rights Code, 2018", "topic": "Human rights"},
    # Manitoba
    {"province": "MB", "citation": "CCSM c R119", "name": "Manitoba Residential Tenancies Act", "topic": "Renting"},
    {"province": "MB", "citation": "CCSM c E110", "name": "Manitoba Employment Standards Code", "topic": "Work"},
    {"province": "MB", "citation": "CCSM c C200", "name": "Manitoba Consumer Protection Act", "topic": "Buying things"},
    {"province": "MB", "citation": "CCSM c H175", "name": "Manitoba Human Rights Code", "topic": "Human rights"},
    # Nova Scotia
    {"province": "NS", "citation": "RSNS 1989, c 401", "name": "N.S. Residential Tenancies Act", "topic": "Renting"},
    {"province": "NS", "citation": "RSNS 1989, c 246", "name": "N.S. Labour Standards Code", "topic": "Work"},
    {"province": "NS", "citation": "RSNS 1989, c 92", "name": "N.S. Consumer Protection Act", "topic": "Buying things"},
    {"province": "NS", "citation": "RSNS 1989, c 214", "name": "N.S. Human Rights Act", "topic": "Human rights"},
    # New Brunswick (its 2024 Consumer Protection Act comes into force by proclamation, which we can't
    # confirm from the data, so the long-standing Consumer Product Warranty and Liability Act is used)
    {"province": "NB", "citation": "SNB 1975, c R-10.2", "name": "N.B. Residential Tenancies Act", "topic": "Renting"},
    {"province": "NB", "citation": "SNB 1982, c E-7.2", "name": "N.B. Employment Standards Act", "topic": "Work"},
    {"province": "NB", "citation": "SNB 1978, c C-18.1", "name": "N.B. Consumer Product Warranty and Liability Act",
     "topic": "Buying things"},
    {"province": "NB", "citation": "RSNB 2011, c 171", "name": "N.B. Human Rights Act", "topic": "Human rights"},
    # Newfoundland and Labrador
    {"province": "NL", "citation": "SNL 2018, c R-14.2", "name": "N.L. Residential Tenancies Act, 2018", "topic": "Renting"},
    {"province": "NL", "citation": "RSNL 1990, c L-2", "name": "N.L. Labour Standards Act", "topic": "Work"},
    {"province": "NL", "citation": "SNL 2009, c C-31.1", "name": "N.L. Consumer Protection and Business Practices Act",
     "topic": "Buying things"},
    {"province": "NL", "citation": "SNL 2010, c H-13.1", "name": "N.L. Human Rights Act, 2010", "topic": "Human rights"},
    # Prince Edward Island
    {"province": "PE", "citation": "RSPEI 1988, c R-13.11", "name": "P.E.I. Residential Tenancy Act", "topic": "Renting"},
    {"province": "PE", "citation": "RSPEI 1988, c E-6.3", "name": "P.E.I. Employment Standards Act", "topic": "Work"},
    {"province": "PE", "citation": "RSPEI 1988, c C-19", "name": "P.E.I. Consumer Protection Act", "topic": "Buying things"},
    {"province": "PE", "citation": "RSPEI 1988, c H-12", "name": "P.E.I. Human Rights Act", "topic": "Human rights"},
    # Quebec. Renting is in the Civil Code: only the articles on leases (1851 to 2000) are used.
    {"province": "QC", "citation": "CQLR c CCQ-1991", "name": "Civil Code of Québec", "topic": "Renting",
     "articles": (1851, 2000)},
    {"province": "QC", "citation": "CQLR c N-1.1", "name": "Que. Act respecting labour standards", "topic": "Work"},
    {"province": "QC", "citation": "CQLR c P-40.1", "name": "Que. Consumer Protection Act", "topic": "Buying things"},
    {"province": "QC", "citation": "CQLR c C-12", "name": "Que. Charter of human rights and freedoms", "topic": "Human rights"},
    # Yukon (the Residential Tenancies Act, 2025 replaced the Residential Landlord and Tenant Act on Sept 1, 2025)
    {"province": "YT", "citation": "SY 2025, c 7", "name": "Yukon Residential Tenancies Act", "topic": "Renting"},
    {"province": "YT", "citation": "RSY 2002, c 72", "name": "Yukon Employment Standards Act", "topic": "Work"},
    {"province": "YT", "citation": "RSY 2002, c 40", "name": "Yukon Consumers Protection Act", "topic": "Buying things"},
    {"province": "YT", "citation": "RSY 2002, c 116", "name": "Yukon Human Rights Act", "topic": "Human rights"},
    # Northwest Territories
    {"province": "NT", "citation": "RSNWT 1988, c R-5", "name": "N.W.T. Residential Tenancies Act", "topic": "Renting"},
    {"province": "NT", "citation": "SNWT 2007, c 13", "name": "N.W.T. Employment Standards Act", "topic": "Work"},
    {"province": "NT", "citation": "RSNWT 1988, c C-17", "name": "N.W.T. Consumer Protection Act", "topic": "Buying things"},
    {"province": "NT", "citation": "SNWT 2002, c 18", "name": "N.W.T. Human Rights Act", "topic": "Human rights"},
]
PROVINCE_REGULATIONS = [
    {"province": "BC", "citation": "BC Reg 477/2003", "name": "B.C. Reg. 477/2003", "title": "Residential Tenancy Regulation",
     "parent": "B.C. Residential Tenancy Act"},
    {"province": "BC", "citation": "BC Reg 396/95", "name": "B.C. Reg. 396/95", "title": "Employment Standards Regulation",
     "parent": "B.C. Employment Standards Act"},
    {"province": "BC", "citation": "BC Reg 272/2004", "name": "B.C. Reg. 272/2004", "title": "Consumer Contracts Regulation",
     "parent": "B.C. Business Practices and Consumer Protection Act"},
    {"province": "AB", "citation": "Alta Reg 211/2004", "name": "Alta. Reg. 211/2004",
     "title": "Residential Tenancies Ministerial Regulation", "parent": "Alberta Residential Tenancies Act"},
    {"province": "AB", "citation": "Alta Reg 14/97", "name": "Alta. Reg. 14/97", "title": "Employment Standards Regulation",
     "parent": "Alberta Employment Standards Code"},
    {"province": "AB", "citation": "Alta Reg 81/2001", "name": "Alta. Reg. 81/2001", "title": "Internet Sales Contract Regulation",
     "parent": "Alberta Consumer Protection Act"},
    {"province": "AB", "citation": "Alta Reg 191/99", "name": "Alta. Reg. 191/99",
     "title": "Direct Sales Cancellation and Exemption Regulation", "parent": "Alberta Consumer Protection Act"},
    {"province": "SK", "citation": "RRS c R-22.0001 Reg 1", "name": "Sask. Residential Tenancies Regulations, 2007",
     "title": "Residential Tenancies Regulations", "parent": "Sask. Residential Tenancies Act, 2006"},
    {"province": "SK", "citation": "RRS c S-15.1 Reg 15", "name": "Sask. Employment Standards Regulations, 2025",
     "title": "Employment Standards Regulations", "parent": "Sask. Saskatchewan Employment Act"},
    {"province": "SK", "citation": "RRS c C-30.2 Reg 1", "name": "Sask. Consumer Protection and Business Practices Regulations",
     "title": "Consumer Protection and Business Practices Regulations",
     "parent": "Sask. Consumer Protection and Business Practices Act"},
    {"province": "MB", "citation": "Man Reg 71/2010", "name": "Man. Reg. 71/2010", "title": "Residential Tenancies Regulation",
     "parent": "Manitoba Residential Tenancies Act"},
    {"province": "MB", "citation": "Man Reg 6/2007", "name": "Man. Reg. 6/2007", "title": "Employment Standards Regulation",
     "parent": "Manitoba Employment Standards Code"},
    {"province": "MB", "citation": "Man Reg 227/2006", "name": "Man. Reg. 227/2006", "title": "Consumer Protection Regulation",
     "parent": "Manitoba Consumer Protection Act"},
    {"province": "NS", "citation": "NS Reg 190/1989", "name": "N.S. Reg. 190/1989", "title": "Residential Tenancies Regulations",
     "parent": "N.S. Residential Tenancies Act"},
    {"province": "NS", "citation": "NS Reg 298/1990", "name": "N.S. Reg. 298/1990", "title": "General Labour Standards Code Regulations",
     "parent": "N.S. Labour Standards Code"},
    {"province": "NS", "citation": "NS Reg 5/1999", "name": "N.S. Reg. 5/1999", "title": "Minimum Wage Order (General)",
     "parent": "N.S. Labour Standards Code"},
    {"province": "NS", "citation": "NS Reg 160/2000", "name": "N.S. Reg. 160/2000", "title": "Consumer Protection Act Regulations",
     "parent": "N.S. Consumer Protection Act"},
    {"province": "NB", "citation": "NB Reg 2022-15", "name": "N.B. Reg. 2022-15", "title": "Minimum Wage",
     "parent": "N.B. Employment Standards Act"},
    {"province": "NL", "citation": "NLR 121/18", "name": "N.L.R. 121/18", "title": "Residential Tenancies Regulations",
     "parent": "N.L. Residential Tenancies Act, 2018"},
    {"province": "NL", "citation": "CNLR 781/96", "name": "C.N.L.R. 781/96", "title": "Labour Standards Regulations",
     "parent": "N.L. Labour Standards Act"},
    {"province": "PE", "citation": "PEI Reg EC269/23", "name": "P.E.I. Reg. EC269/23", "title": "Residential Tenancy Regulations",
     "parent": "P.E.I. Residential Tenancy Act"},
    {"province": "PE", "citation": "PEI Reg EC653/26", "name": "P.E.I. Reg. EC653/26", "title": "Employment Standards Regulations",
     "parent": "P.E.I. Employment Standards Act"},
    {"province": "PE", "citation": "PEI Reg EC379/26", "name": "P.E.I. Reg. EC379/26", "title": "Minimum Wage Order",
     "parent": "P.E.I. Employment Standards Act"},
    {"province": "QC", "citation": "CQLR c N-1.1, r 3", "name": "CQLR c N-1.1, r. 3", "title": "Regulation respecting labour standards",
     "parent": "Que. Act respecting labour standards"},
    {"province": "QC", "citation": "CQLR c P-40.1, r 3", "name": "CQLR c P-40.1, r. 3",
     "title": "Regulation respecting the application of the Consumer Protection Act", "parent": "Que. Consumer Protection Act"},
    {"province": "YT", "citation": "YOIC 2025/160", "name": "Y.O.I.C. 2025/160", "title": "Residential Tenancies Regulation",
     "parent": "Yukon Residential Tenancies Act"},
    {"province": "NT", "citation": "NWT Reg 020-2008", "name": "N.W.T. Reg. 020-2008", "title": "Employment Standards Regulations",
     "parent": "N.W.T. Employment Standards Act"},
    {"province": "NT", "citation": "NWT Reg 052-2010", "name": "N.W.T. Reg. 052-2010", "title": "Residential Tenancies Regulations",
     "parent": "N.W.T. Residential Tenancies Act"},
]

CIVIL_CODE = "Civil Code of Québec"


def cite(law, number):
    """How a section is cited: 'Residential Tenancies Act, 2006, s. 116', but the
    Civil Code is numbered by article: 'Civil Code of Québec, art. 1896'."""
    return f"{law}, {'art.' if law == CIVIL_CODE else 's.'} {number}"


def in_range(number, first, last):
    """Whether a section/article number like '1892.1' is between first and last."""
    import re as _re
    match = _re.match(r"\d+", str(number))
    return bool(match) and first <= int(match.group()) <= last


def laws_in(province):
    """The Act names covered in one province."""
    if province == "ON":
        return list(LAWS)
    return [law["name"] for law in PROVINCE_LAWS if law["province"] == province]


def regulations_in(province):
    if province == "ON":
        return list(REGULATIONS)
    return [r for r in PROVINCE_REGULATIONS if r["province"] == province]


# Every document in the database: the Acts, then the regulations.
ALL_NAMES = (LAWS + [r["name"] for r in REGULATIONS]
             + [law["name"] for law in PROVINCE_LAWS] + [r["name"] for r in PROVINCE_REGULATIONS])


def download_ontario(kind="LEGISLATION", province="ON"):
    """Download one province's LEGISLATION (Acts) or REGULATIONS file as a table."""
    path = hf_hub_download(
        "a2aj/canadian-laws",
        f"{kind}-{province}/train.parquet",
        repo_type="dataset",
        force_download=True,  # always fetch the latest version
    )
    df = pd.read_parquet(path)
    return df[df["dataset"] == f"{kind}-{province}"]


def official_url(api_url, province):
    """The public page for a law: ontario.ca/laws for Ontario, BC Laws without the
    '/xml' ending for B.C., and the Alberta King's Printer page as given."""
    if province == "ON":
        return public_url(api_url)
    if province == "BC":
        return api_url.removesuffix("/xml")
    return api_url


def public_url(api_url):
    """Turn the dataset's API link into the normal ontario.ca/laws page link.

    e.g. .../api/v2/legislation/en/doc-search/statute/06r17
      -> https://www.ontario.ca/laws/statute/06r17
    (and .../regulation/060516 -> https://www.ontario.ca/laws/regulation/060516)
    """
    kind, code = api_url.rstrip("/").split("/")[-2:]
    return f"https://www.ontario.ca/laws/{kind}/{code}"


def file_name(law_name):
    """'Residential Tenancies Act, 2006' -> 'residential_tenancies_act_2006.json',
    'O. Reg. 516/06' -> 'o_reg_516_06.json'"""
    return re.sub(r"[^a-z0-9]+", "_", law_name.lower()).strip("_") + ".json"


def law_record(row, name, province="ON"):
    """One law or regulation from the dataset, as a dict."""
    return {
        "name": name,
        "province": province,
        "citation": row["citation_en"],
        "url": official_url(row["source_url_en"], province),
        "source_api_url": row["source_url_en"],
        "scraped_timestamp": row["scraped_timestamp_en"].isoformat(),
        "num_sections": int(row["num_sections_en"]),
        "full_text": row["unofficial_text_en"],
        # The dataset also gives the law already split by section number,
        # e.g. {"1": "...", "2": "..."}. We'll use this in Stage 2.
        "sections": json.loads(row["unofficial_sections_en"]),
    }


def fetch_laws():
    """Download the datasets and return our Acts and regulations as a list of dicts."""
    laws = []
    acts = download_ontario("LEGISLATION")
    for name in LAWS:
        rows = acts[acts["name_en"] == name]
        if rows.empty:
            print(f"!! Could not find '{name}' in the dataset")
            continue
        laws.append(law_record(rows.iloc[0], name))

    regulations = download_ontario("REGULATIONS")
    for reg in REGULATIONS:
        rows = regulations[regulations["citation_en"] == reg["citation"]]
        if rows.empty:
            print(f"!! Could not find '{reg['citation']}' in the dataset")
            continue
        law = law_record(rows.iloc[0], reg["name"])
        law["kind"] = "regulation"
        law["title"], law["parent"] = reg["title"], reg["parent"]
        # How the regulation is labelled in search results and for the AI.
        law["display"] = f"{reg['name']} ({reg['title']}), a regulation under the {reg['parent']}"
        if reg.get("skip_schedules"):
            law["sections"] = {k: v for k, v in law["sections"].items() if not k.startswith("Schedule")}
        laws.append(law)

    for province in [code for code in PROVINCES if code != "ON"]:
        acts = download_ontario("LEGISLATION", province)
        for item in [x for x in PROVINCE_LAWS if x["province"] == province]:
            rows = (acts[acts["citation_en"] == item["citation"]] if "citation" in item
                    else acts[acts["name_en"] == item["dataset"]])
            if rows.empty:
                print(f"!! Could not find '{item.get('citation') or item['dataset']}' ({province}) in the dataset")
                continue
            law = law_record(rows.iloc[0], item["name"], province)
            law["display"] = f"{item['name']} ({PROVINCES[province]})"
            if "articles" in item:
                law["sections"] = {k: v for k, v in law["sections"].items() if in_range(k, *item["articles"])}
                law["num_sections"] = len(law["sections"])
                law["display"] = f"{item['name']}, articles on leases ({PROVINCES[province]})"
            laws.append(law)
        regulations = download_ontario("REGULATIONS", province)
        for reg in [r for r in PROVINCE_REGULATIONS if r["province"] == province]:
            rows = regulations[regulations["citation_en"] == reg["citation"]]
            if rows.empty:
                print(f"!! Could not find '{reg['citation']}' in the dataset")
                continue
            law = law_record(rows.iloc[0], reg["name"], province)
            law["kind"] = "regulation"
            law["title"], law["parent"] = reg["title"], reg["parent"]
            law["display"] = f"{reg['name']} ({reg['title']}), a regulation under the {reg['parent']}"
            laws.append(law)
    return laws


def save_law(law):
    """Save one law to data/<law name>.json and return the file path."""
    DATA_DIR.mkdir(exist_ok=True)
    out = DATA_DIR / file_name(law["name"])
    out.write_text(json.dumps(law, indent=2, ensure_ascii=False))
    return out


def load_saved_laws():
    """Read back the laws currently saved in data/."""
    return [json.loads((DATA_DIR / file_name(name)).read_text()) for name in ALL_NAMES]


def main():
    for law in fetch_laws():
        out = save_law(law)

        print("=" * 70)
        print(f"{law['name']}  ({law['citation']})")
        print(f"Saved to:      {out.relative_to(Path(__file__).parent)}")
        print(f"Official page: {law['url']}")
        print(f"Collected:     {law['scraped_timestamp']}")
        print(f"Sections:      {law['num_sections']}")
        print("-" * 70)
        print(law["full_text"][:500])
        print()


if __name__ == "__main__":
    main()
