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
    # Added Dec 7, 2026: car insurance and accident benefits, wills and estates, deadlines to sue, accessibility.
    "Insurance Act",
    "Succession Law Reform Act",
    "Limitations Act, 2002",
    "Accessibility for Ontarians with Disabilities Act, 2005",
    # Added Dec 8, 2026: powers of attorney, substitute decisions and handling an estate.
    "Substitute Decisions Act, 1992",
    "Powers of Attorney Act",
    "Estates Administration Act",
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
    {"citation": "O Reg 34/10", "title": "Statutory Accident Benefits Schedule", "parent": "Insurance Act"},
    {"citation": "O Reg 191/11", "title": "Integrated Accessibility Standards",
     "parent": "Accessibility for Ontarians with Disabilities Act, 2005"},
]


def short_name(citation):
    """'O Reg 516/06' -> 'O. Reg. 516/06'; 'RRO 1990, Reg 619' -> 'R.R.O. 1990, Reg. 619'"""
    return citation.replace("RRO", "R.R.O.").replace("O Reg", "O. Reg.").replace(", Reg ", ", Reg. ")


for regulation in REGULATIONS:
    regulation["name"] = short_name(regulation["citation"])

# ---- Other provinces (core laws: renting, work, buying things, human rights; Alberta, B.C. and
# Quebec also cover the other areas Ontario does) ----
PROVINCES = {"ON": "Ontario", "BC": "British Columbia", "AB": "Alberta", "SK": "Saskatchewan", "MB": "Manitoba",
             "NS": "Nova Scotia", "NB": "New Brunswick", "NL": "Newfoundland and Labrador", "PE": "Prince Edward Island",
             "QC": "Quebec", "YT": "Yukon", "NT": "Northwest Territories"}
SHORT = {"ON": "Ontario", "BC": "B.C.", "AB": "Alberta", "SK": "Sask.", "MB": "Manitoba", "NS": "N.S.", "NB": "N.B.",
         "NL": "N.L.", "PE": "P.E.I.", "QC": "Quebec", "YT": "Yukon", "NT": "N.W.T."}

# "dataset" is the exact name in the A2AJ dataset; "name" is how answers cite it.
# Names start with the province so they never clash with Ontario's (both have a
# "Human Rights Code").
PROVINCE_LAWS = [
    # British Columbia: the four core laws, then the other areas Ontario covers ("group" matches the
    # Ontario groups on the How it works page). B.C. has no dog owners' liability Act (dogs are city
    # bylaws), and its payday loan and debt collection rules are regulations under its consumer law.
    {"province": "BC", "dataset": "Residential Tenancy Act", "name": "B.C. Residential Tenancy Act", "topic": "Renting",
     "group": "Housing"},
    {"province": "BC", "dataset": "Employment Standards Act", "name": "B.C. Employment Standards Act", "topic": "Work",
     "group": "Work"},
    {"province": "BC", "dataset": "Business Practices and Consumer Protection Act",
     "name": "B.C. Business Practices and Consumer Protection Act", "topic": "Buying things, payday loans and debt collectors",
     "group": "Money"},
    {"province": "BC", "dataset": "Human Rights Code", "name": "B.C. Human Rights Code", "topic": "Human rights",
     "group": "Rights and school"},
    {"province": "BC", "citation": "SBC 1998, c 43", "name": "B.C. Strata Property Act", "topic": "Condos (strata)",
     "group": "Housing"},
    {"province": "BC", "citation": "RSBC 2018, c 3", "name": "B.C. Trespass Act", "topic": "Trespassing", "group": "Housing"},
    {"province": "BC", "citation": "RSBC 2019, c 1", "name": "B.C. Workers Compensation Act",
     "topic": "Workplace safety and injuries", "group": "Work"},
    {"province": "BC", "citation": "SBC 2011, c 25", "name": "B.C. Family Law Act",
     "topic": "Family law, parenting and support", "group": "Family"},
    {"province": "BC", "citation": "RSBC 1996, c 46", "name": "B.C. Child, Family and Community Service Act",
     "topic": "Child protection", "group": "Family"},
    {"province": "BC", "citation": "RSBC 1996, c 181", "name": "B.C. Health Care (Consent) and Care Facility (Admission) Act",
     "topic": "Consent to treatment", "group": "Health"},
    {"province": "BC", "citation": "RSBC 1996, c 288", "name": "B.C. Mental Health Act", "topic": "Mental health",
     "group": "Health"},
    {"province": "BC", "citation": "SBC 2003, c 63", "name": "B.C. Personal Information Protection Act",
     "topic": "Personal information, including at private clinics", "group": "Health"},
    {"province": "BC", "citation": "SBC 2002, c 75", "name": "B.C. Community Care and Assisted Living Act",
     "topic": "Long-term care and assisted living", "group": "Health"},
    {"province": "BC", "citation": "SBC 2002, c 40", "name": "B.C. Employment and Assistance Act",
     "topic": "Income assistance", "group": "Benefits"},
    {"province": "BC", "citation": "SBC 2002, c 41", "name": "B.C. Employment and Assistance for Persons with Disabilities Act",
     "topic": "Disability assistance", "group": "Benefits"},
    {"province": "BC", "citation": "RSBC 1996, c 412", "name": "B.C. School Act", "topic": "School",
     "group": "Rights and school"},
    {"province": "BC", "citation": "RSBC 1996, c 318", "name": "B.C. Motor Vehicle Act", "topic": "Driving",
     "group": "Driving and court"},
    {"province": "BC", "citation": "RSBC 1996, c 338", "name": "B.C. Offence Act", "topic": "Tickets and fines",
     "group": "Driving and court"},
    {"province": "BC", "citation": "RSBC 1996, c 430", "name": "B.C. Small Claims Act", "topic": "Small claims court",
     "group": "Driving and court"},
    {"province": "BC", "citation": "SBC 2012, c 25", "name": "B.C. Civil Resolution Tribunal Act",
     "topic": "Small claims and strata disputes online", "group": "Driving and court"},
    {"province": "BC", "citation": "SBC 2015, c 19", "name": "B.C. Liquor Control and Licensing Act", "topic": "Alcohol",
     "group": "Everyday rules"},
    {"province": "BC", "citation": "SBC 2018, c 29", "name": "B.C. Cannabis Control and Licensing Act", "topic": "Cannabis",
     "group": "Everyday rules"},
    {"province": "BC", "citation": "RSBC 1996, c 451", "name": "B.C. Tobacco and Vapour Products Control Act",
     "topic": "Smoking and vaping", "group": "Everyday rules"},
    # Alberta. It has no general health care consent Act like Ontario's; payday loans, high-cost
    # credit and debt collection are regulations under its Consumer Protection Act.
    {"province": "AB", "dataset": "Residential Tenancies Act", "name": "Alberta Residential Tenancies Act", "topic": "Renting",
     "group": "Housing"},
    {"province": "AB", "dataset": "Employment Standards Code", "name": "Alberta Employment Standards Code", "topic": "Work",
     "group": "Work"},
    {"province": "AB", "dataset": "Consumer Protection Act", "name": "Alberta Consumer Protection Act",
     "topic": "Buying things, payday loans and debt collectors", "group": "Money"},
    {"province": "AB", "dataset": "Alberta Human Rights Act", "name": "Alberta Human Rights Act", "topic": "Human rights",
     "group": "Rights and school"},
    {"province": "AB", "citation": "RSA 2000, c C-22", "name": "Alberta Condominium Property Act", "topic": "Condos",
     "group": "Housing"},
    {"province": "AB", "citation": "RSA 2000, c T-7", "name": "Alberta Trespass to Premises Act", "topic": "Trespassing",
     "group": "Housing"},
    {"province": "AB", "citation": "RSA 2000, c P-11", "name": "Alberta Petty Trespass Act", "topic": "Trespassing",
     "group": "Housing"},
    {"province": "AB", "citation": "SA 2020, c O-2.2", "name": "Alberta Occupational Health and Safety Act",
     "topic": "Workplace safety", "group": "Work"},
    {"province": "AB", "citation": "RSA 2000, c W-15", "name": "Alberta Workers' Compensation Act",
     "topic": "Workplace injuries", "group": "Work"},
    {"province": "AB", "citation": "SA 2003, c F-4.5", "name": "Alberta Family Law Act",
     "topic": "Family law, parenting and support", "group": "Family"},
    {"province": "AB", "citation": "RSA 2000, c F-4.7", "name": "Alberta Family Property Act",
     "topic": "Dividing property when a couple splits", "group": "Family"},
    {"province": "AB", "citation": "RSA 2000, c C-12", "name": "Alberta Child, Youth and Family Enhancement Act",
     "topic": "Child protection", "group": "Family"},
    {"province": "AB", "citation": "RSA 2000, c M-13", "name": "Alberta Mental Health Act", "topic": "Mental health",
     "group": "Health"},
    {"province": "AB", "citation": "RSA 2000, c H-5", "name": "Alberta Health Information Act", "topic": "Health records",
     "group": "Health"},
    {"province": "AB", "citation": "SA 2022, c C-26.7", "name": "Alberta Continuing Care Act", "topic": "Long-term care",
     "group": "Health"},
    {"province": "AB", "citation": "SA 2003, c I-0.5", "name": "Alberta Income and Employment Supports Act",
     "topic": "Income support", "group": "Benefits"},
    {"province": "AB", "citation": "SA 2006, c A-45.1", "name": "Alberta Assured Income for the Severely Handicapped Act",
     "topic": "Disability support (AISH)", "group": "Benefits"},
    {"province": "AB", "citation": "SA 2012, c E-0.3", "name": "Alberta Education Act", "topic": "School",
     "group": "Rights and school"},
    {"province": "AB", "citation": "RSA 2000, c T-6", "name": "Alberta Traffic Safety Act", "topic": "Driving",
     "group": "Driving and court"},
    {"province": "AB", "citation": "RSA 2000, c P-34", "name": "Alberta Provincial Offences Procedure Act",
     "topic": "Tickets and fines", "group": "Driving and court"},
    {"province": "AB", "citation": "RSA 2000, c C-30.5", "name": "Alberta Court of Justice Act", "topic": "Small claims court",
     "group": "Driving and court"},
    {"province": "AB", "citation": "RSA 2000, c G-1", "name": "Alberta Gaming, Liquor and Cannabis Act",
     "topic": "Alcohol and cannabis", "group": "Everyday rules"},
    {"province": "AB", "citation": "SA 2005, c T-3.8", "name": "Alberta Tobacco, Smoking and Vaping Reduction Act",
     "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "AB", "citation": "RSA 2000, c D-3", "name": "Alberta Dangerous Dogs Act", "topic": "Dangerous dogs",
     "group": "Everyday rules"},
    # Saskatchewan
    {"province": "SK", "citation": "SS 2006, c R-22.0001", "name": "Sask. Residential Tenancies Act, 2006", "topic": "Renting", "group": "Housing"},
    {"province": "SK", "citation": "SS 2013, c S-15.1", "name": "Sask. Saskatchewan Employment Act", "topic": "Work", "group": "Work"},
    {"province": "SK", "citation": "SS 2013, c C-30.2", "name": "Sask. Consumer Protection and Business Practices Act",
     "topic": "Buying things", "group": "Money"},
    {"province": "SK", "citation": "SS 2018, c S-24.2", "name": "Sask. Saskatchewan Human Rights Code, 2018", "topic": "Human rights", "group": "Rights and school"},
    # Manitoba
    {"province": "MB", "citation": "CCSM c R119", "name": "Manitoba Residential Tenancies Act", "topic": "Renting", "group": "Housing"},
    {"province": "MB", "citation": "CCSM c E110", "name": "Manitoba Employment Standards Code", "topic": "Work", "group": "Work"},
    {"province": "MB", "citation": "CCSM c C200", "name": "Manitoba Consumer Protection Act", "topic": "Buying things", "group": "Money"},
    {"province": "MB", "citation": "CCSM c H175", "name": "Manitoba Human Rights Code", "topic": "Human rights", "group": "Rights and school"},
    # Nova Scotia
    {"province": "NS", "citation": "RSNS 1989, c 401", "name": "N.S. Residential Tenancies Act", "topic": "Renting", "group": "Housing"},
    {"province": "NS", "citation": "RSNS 1989, c 246", "name": "N.S. Labour Standards Code", "topic": "Work", "group": "Work"},
    {"province": "NS", "citation": "RSNS 1989, c 92", "name": "N.S. Consumer Protection Act", "topic": "Buying things", "group": "Money"},
    {"province": "NS", "citation": "RSNS 1989, c 214", "name": "N.S. Human Rights Act", "topic": "Human rights", "group": "Rights and school"},
    # New Brunswick (its 2024 Consumer Protection Act comes into force by proclamation, which we can't
    # confirm from the data, so the long-standing Consumer Product Warranty and Liability Act is used)
    {"province": "NB", "citation": "SNB 1975, c R-10.2", "name": "N.B. Residential Tenancies Act", "topic": "Renting", "group": "Housing"},
    {"province": "NB", "citation": "SNB 1982, c E-7.2", "name": "N.B. Employment Standards Act", "topic": "Work", "group": "Work"},
    {"province": "NB", "citation": "SNB 1978, c C-18.1", "name": "N.B. Consumer Product Warranty and Liability Act",
     "topic": "Buying things", "group": "Money"},
    {"province": "NB", "citation": "RSNB 2011, c 171", "name": "N.B. Human Rights Act", "topic": "Human rights", "group": "Rights and school"},
    # Newfoundland and Labrador
    {"province": "NL", "citation": "SNL 2018, c R-14.2", "name": "N.L. Residential Tenancies Act, 2018", "topic": "Renting", "group": "Housing"},
    {"province": "NL", "citation": "RSNL 1990, c L-2", "name": "N.L. Labour Standards Act", "topic": "Work", "group": "Work"},
    {"province": "NL", "citation": "SNL 2009, c C-31.1", "name": "N.L. Consumer Protection and Business Practices Act",
     "topic": "Buying things", "group": "Money"},
    {"province": "NL", "citation": "SNL 2010, c H-13.1", "name": "N.L. Human Rights Act, 2010", "topic": "Human rights", "group": "Rights and school"},
    # Prince Edward Island
    {"province": "PE", "citation": "RSPEI 1988, c R-13.11", "name": "P.E.I. Residential Tenancy Act", "topic": "Renting", "group": "Housing"},
    {"province": "PE", "citation": "RSPEI 1988, c E-6.3", "name": "P.E.I. Employment Standards Act", "topic": "Work", "group": "Work"},
    {"province": "PE", "citation": "RSPEI 1988, c C-19", "name": "P.E.I. Consumer Protection Act", "topic": "Buying things", "group": "Money"},
    {"province": "PE", "citation": "RSPEI 1988, c H-12", "name": "P.E.I. Human Rights Act", "topic": "Human rights", "group": "Rights and school"},
    # Quebec. Several areas are in the Civil Code, so only its articles on those areas are used:
    # consent to care (10-31), protecting adults who can't decide for themselves (256-297), the family
    # (365-612), wills and estates (613-898), condominiums, called divided co-ownership (1038-1109),
    # leases (1851-2000), mandates, including protection mandates (2130-2185), and time limits to sue,
    # called prescription (2875-2933). Small claims are the Code of Civil Procedure's articles
    # 536-570. Quebec has no payday loan Act (its Consumer Protection Act sets the credit rules), no
    # trespass Act, and no separate long-term care Act in the data.
    {"province": "QC", "citation": "CQLR c CCQ-1991", "name": "Civil Code of Québec",
     "topic": "Renting, condos, family, parenting, consent to care, wills and estates, protection mandates and time limits",
     "group": "Housing",
     "articles": [(10, 31), (256, 297), (365, 612), (613, 898), (1038, 1109), (1851, 2000), (2130, 2185), (2875, 2933)],
     "about": "articles on consent to care, protecting adults, the family, wills and estates (successions), "
              "condominiums (divided co-ownership), leases, mandates (including protection mandates) and "
              "time limits (prescription)"},
    {"province": "QC", "citation": "CQLR c N-1.1", "name": "Que. Act respecting labour standards", "topic": "Work",
     "group": "Work"},
    {"province": "QC", "citation": "CQLR c P-40.1", "name": "Que. Consumer Protection Act", "topic": "Buying things and credit",
     "group": "Money"},
    {"province": "QC", "citation": "CQLR c C-12", "name": "Que. Charter of human rights and freedoms", "topic": "Human rights",
     "group": "Rights and school"},
    {"province": "QC", "citation": "CQLR c S-2.1", "name": "Que. Act respecting occupational health and safety",
     "topic": "Workplace safety", "group": "Work"},
    {"province": "QC", "citation": "CQLR c A-3.001", "name": "Que. Act respecting industrial accidents and occupational diseases",
     "topic": "Workplace injuries", "group": "Work"},
    {"province": "QC", "citation": "CQLR c R-2.2", "name": "Que. Act respecting the collection of certain debts",
     "topic": "Debt collectors", "group": "Money"},
    {"province": "QC", "citation": "CQLR c P-34.1", "name": "Que. Youth Protection Act", "topic": "Child protection",
     "group": "Family"},
    {"province": "QC", "citation": "CQLR c P-38.001",
     "name": "Que. Act respecting the protection of persons whose mental state presents a danger to themselves or to others",
     "topic": "Mental health", "group": "Health"},
    {"province": "QC", "citation": "CQLR c R-22.1", "name": "Que. Act respecting health and social services information",
     "topic": "Health records", "group": "Health"},
    {"province": "QC", "citation": "CQLR c A-13.1.1", "name": "Que. Individual and Family Assistance Act",
     "topic": "Social assistance and solidarity (disability) programs", "group": "Benefits"},
    {"province": "QC", "citation": "CQLR c I-13.3", "name": "Que. Education Act", "topic": "School",
     "group": "Rights and school"},
    {"province": "QC", "citation": "CQLR c C-24.2", "name": "Que. Highway Safety Code", "topic": "Driving",
     "group": "Driving and court"},
    {"province": "QC", "citation": "CQLR c C-25.1", "name": "Que. Code of Penal Procedure", "topic": "Tickets and fines",
     "group": "Driving and court"},
    {"province": "QC", "citation": "CQLR c C-25.01", "name": "Que. Code of Civil Procedure", "topic": "Small claims court",
     "group": "Driving and court", "articles": [(536, 570)], "about": "articles on small claims"},
    {"province": "QC", "citation": "CQLR c P-9.1", "name": "Que. Act respecting liquor permits", "topic": "Alcohol",
     "group": "Everyday rules"},
    {"province": "QC", "citation": "CQLR c C-5.3", "name": "Que. Cannabis Regulation Act", "topic": "Cannabis",
     "group": "Everyday rules"},
    {"province": "QC", "citation": "CQLR c L-6.2", "name": "Que. Tobacco Control Act", "topic": "Smoking and vaping",
     "group": "Everyday rules"},
    {"province": "QC", "citation": "CQLR c P-38.002",
     "name": "Que. Act to promote the protection of persons by establishing a framework with regard to dogs",
     "topic": "Dangerous dogs", "group": "Everyday rules"},
    # Yukon (the Residential Tenancies Act, 2025 replaced the Residential Landlord and Tenant Act on Sept 1, 2025)
    {"province": "YT", "citation": "SY 2025, c 7", "name": "Yukon Residential Tenancies Act", "topic": "Renting", "group": "Housing"},
    {"province": "YT", "citation": "RSY 2002, c 72", "name": "Yukon Employment Standards Act", "topic": "Work", "group": "Work"},
    {"province": "YT", "citation": "RSY 2002, c 40", "name": "Yukon Consumers Protection Act", "topic": "Buying things", "group": "Money"},
    {"province": "YT", "citation": "RSY 2002, c 116", "name": "Yukon Human Rights Act", "topic": "Human rights", "group": "Rights and school"},
    # Northwest Territories
    {"province": "NT", "citation": "RSNWT 1988, c R-5", "name": "N.W.T. Residential Tenancies Act", "topic": "Renting", "group": "Housing"},
    {"province": "NT", "citation": "SNWT 2007, c 13", "name": "N.W.T. Employment Standards Act", "topic": "Work", "group": "Work"},
    {"province": "NT", "citation": "RSNWT 1988, c C-17", "name": "N.W.T. Consumer Protection Act", "topic": "Buying things", "group": "Money"},
    {"province": "NT", "citation": "SNWT 2002, c 18", "name": "N.W.T. Human Rights Act", "topic": "Human rights", "group": "Rights and school"},
]

# Saskatchewan, Manitoba, the Atlantic provinces, Yukon and the N.W.T.: their own law for the other areas
# Ontario covers, wherever the data has a matching one. Not in the data: Saskatchewan's tickets procedure Act,
# disability support Acts in Sask., N.B. and N.L., long-term care Acts in Manitoba, N.L., Yukon and the N.W.T.,
# a P.E.I. small claims Act, and dog owners' laws outside Manitoba, P.E.I., Yukon and the N.W.T. Yukon's
# Traffic Safety Act (SY 2024, c 10) is in the data too, but its start date isn't, so the Motor Vehicles Act is used.
PROVINCE_LAWS += [
    {"province": "SK", "citation": "SS 1993, c C-26.1", "name": "Sask. Condominium Property Act, 1993", "topic": "Condos", "group": "Housing"},
    {"province": "SK", "citation": "SS 2009, c T-20.2", "name": "Sask. Trespass to Property Act", "topic": "Trespassing", "group": "Housing"},
    {"province": "SK", "citation": "SS 2013, c W-17.11", "name": "Sask. Workers' Compensation Act, 2013", "topic": "Workplace injuries", "group": "Work"},
    {"province": "SK", "citation": "SS 2007, c P-4.3", "name": "Sask. Payday Loans Act", "topic": "Payday loans", "group": "Money"},
    {"province": "SK", "citation": "RSS 1978, c C-15", "name": "Sask. Collection Agents Act", "topic": "Debt collectors", "group": "Money"},
    {"province": "SK", "citation": "SS 2020, c 2", "name": "Sask. Children's Law Act, 2020", "topic": "Parenting and custody", "group": "Family"},
    {"province": "SK", "citation": "SS 1997, c F-6.2", "name": "Sask. Family Maintenance Act, 1997", "topic": "Child and spousal support", "group": "Family"},
    {"province": "SK", "citation": "SS 1997, c F-6.3", "name": "Sask. Family Property Act", "topic": "Dividing property when a couple splits", "group": "Family"},
    {"province": "SK", "citation": "SS 1989-90, c C-7.2", "name": "Sask. Child and Family Services Act", "topic": "Child protection", "group": "Family"},
    {"province": "SK", "citation": "SS 2015, c H-0.002", "name": "Sask. Health Care Directives and Substitute Health Care Decision Makers Act, 2015", "topic": "Health care decisions", "group": "Health"},
    {"province": "SK", "citation": "SS 1984-85-86, c M-13.1", "name": "Sask. Mental Health Services Act", "topic": "Mental health", "group": "Health"},
    {"province": "SK", "citation": "SS 1999, c H-0.021", "name": "Sask. Health Information Protection Act", "topic": "Health records", "group": "Health"},
    {"province": "SK", "citation": "SS 1989-90, c P-6.01", "name": "Sask. Personal Care Homes Act", "topic": "Personal care homes", "group": "Health"},
    {"province": "SK", "citation": "RSS 1978, c S-8", "name": "Sask. Saskatchewan Assistance Act", "topic": "Social assistance", "group": "Benefits"},
    {"province": "SK", "citation": "SS 1995, c E-0.2", "name": "Sask. Education Act, 1995", "topic": "School", "group": "Rights and school"},
    {"province": "SK", "citation": "SS 2004, c T-18.1", "name": "Sask. Traffic Safety Act", "topic": "Driving", "group": "Driving and court"},
    {"province": "SK", "citation": "SS 2016, c S-50.12", "name": "Sask. Small Claims Act, 2016", "topic": "Small claims court", "group": "Driving and court"},
    {"province": "SK", "citation": "SS 1997, c A-18.011", "name": "Sask. Alcohol and Gaming Regulation Act, 1997", "topic": "Alcohol", "group": "Everyday rules"},
    {"province": "SK", "citation": "SS 2018, c C-2.111", "name": "Sask. Cannabis Control (Saskatchewan) Act", "topic": "Cannabis", "group": "Everyday rules"},
    {"province": "SK", "citation": "SS 2001, c T-14.1", "name": "Sask. Tobacco and Vapour Products Control Act", "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "MB", "citation": "CCSM c C170", "name": "Manitoba Condominium Act", "topic": "Condos", "group": "Housing"},
    {"province": "MB", "citation": "CCSM c T156", "name": "Manitoba Trespass Act", "topic": "Trespassing", "group": "Housing"},
    {"province": "MB", "citation": "CCSM c W210", "name": "Manitoba Workplace Safety and Health Act", "topic": "Workplace safety", "group": "Work"},
    {"province": "MB", "citation": "CCSM c W200", "name": "Manitoba Workers Compensation Act", "topic": "Workplace injuries", "group": "Work"},
    {"province": "MB", "citation": "CCSM c F20", "name": "Manitoba Family Law Act", "topic": "Family law, parenting and support", "group": "Family"},
    {"province": "MB", "citation": "CCSM c F25", "name": "Manitoba Family Property Act", "topic": "Dividing property when a couple splits", "group": "Family"},
    {"province": "MB", "citation": "CCSM c C80", "name": "Manitoba Child and Family Services Act", "topic": "Child protection", "group": "Family"},
    {"province": "MB", "citation": "CCSM c H27", "name": "Manitoba Health Care Directives Act", "topic": "Health care decisions", "group": "Health"},
    {"province": "MB", "citation": "CCSM c M110", "name": "Manitoba Mental Health Act", "topic": "Mental health", "group": "Health"},
    {"province": "MB", "citation": "CCSM c P33.5", "name": "Manitoba Personal Health Information Act", "topic": "Health records", "group": "Health"},
    {"province": "MB", "citation": "CCSM c A150", "name": "Manitoba Manitoba Assistance Act", "topic": "Income assistance", "group": "Benefits"},
    {"province": "MB", "citation": "CCSM c D76", "name": "Manitoba Disability Support Act", "topic": "Disability support", "group": "Benefits"},
    {"province": "MB", "citation": "CCSM c P250", "name": "Manitoba Public Schools Act", "topic": "School", "group": "Rights and school"},
    {"province": "MB", "citation": "CCSM c H60", "name": "Manitoba Highway Traffic Act", "topic": "Driving", "group": "Driving and court"},
    {"province": "MB", "citation": "CCSM c P160", "name": "Manitoba Provincial Offences Act", "topic": "Tickets and fines", "group": "Driving and court"},
    {"province": "MB", "citation": "CCSM c C285", "name": "Manitoba Court of King's Bench Small Claims Practices Act", "topic": "Small claims court", "group": "Driving and court"},
    {"province": "MB", "citation": "CCSM c L153", "name": "Manitoba Liquor, Gaming and Cannabis Control Act", "topic": "Alcohol and cannabis", "group": "Everyday rules"},
    {"province": "MB", "citation": "CCSM c S150", "name": "Manitoba Smoking and Vapour Products Control Act", "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "MB", "citation": "CCSM c A95", "name": "Manitoba Animal Liability Act", "topic": "Animal and dog owners' liability", "group": "Everyday rules"},
    {"province": "NS", "citation": "RSNS 1989, c 85", "name": "N.S. Condominium Act", "topic": "Condos", "group": "Housing"},
    {"province": "NS", "citation": "RSNS 1989, c 363", "name": "N.S. Protection of Property Act", "topic": "Trespassing", "group": "Housing"},
    {"province": "NS", "citation": "SNS 1996, c 7", "name": "N.S. Occupational Health and Safety Act", "topic": "Workplace safety", "group": "Work"},
    {"province": "NS", "citation": "SNS 1994-95, c 10", "name": "N.S. Workers' Compensation Act", "topic": "Workplace injuries", "group": "Work"},
    {"province": "NS", "citation": "RSNS 1989, c 77", "name": "N.S. Collection and Debt Management Agencies Act", "topic": "Debt collectors", "group": "Money"},
    {"province": "NS", "citation": "RSNS 1989, c 160", "name": "N.S. Parenting and Support Act", "topic": "Parenting and support", "group": "Family"},
    {"province": "NS", "citation": "RSNS 1989, c 275", "name": "N.S. Matrimonial Property Act", "topic": "Dividing property when a couple splits", "group": "Family"},
    {"province": "NS", "citation": "SNS 1990, c 5", "name": "N.S. Children and Family Services Act", "topic": "Child protection", "group": "Family"},
    {"province": "NS", "citation": "SNS 2008, c 8", "name": "N.S. Personal Directives Act", "topic": "Health care decisions", "group": "Health"},
    {"province": "NS", "citation": "SNS 2005, c 42", "name": "N.S. Involuntary Psychiatric Treatment Act", "topic": "Mental health", "group": "Health"},
    {"province": "NS", "citation": "SNS 2010, c 41", "name": "N.S. Personal Health Information Act", "topic": "Health records", "group": "Health"},
    {"province": "NS", "citation": "RSNS 1989, c 203", "name": "N.S. Homes for Special Care Act", "topic": "Long-term care", "group": "Health"},
    {"province": "NS", "citation": "SNS 2000, c 27", "name": "N.S. Employment Support and Income Assistance Act", "topic": "Income assistance", "group": "Benefits"},
    {"province": "NS", "citation": "SNS 2018, c 1, Sch A", "name": "N.S. Education Act", "topic": "School", "group": "Rights and school"},
    {"province": "NS", "citation": "SNS 2025, c 20", "name": "N.S. Traffic Safety Act", "topic": "Driving", "group": "Driving and court"},
    {"province": "NS", "citation": "RSNS 1989, c 450", "name": "N.S. Summary Proceedings Act", "topic": "Tickets and fines", "group": "Driving and court"},
    {"province": "NS", "citation": "RSNS 1989, c 430", "name": "N.S. Small Claims Court Act", "topic": "Small claims court", "group": "Driving and court"},
    {"province": "NS", "citation": "RSNS 1989, c 260", "name": "N.S. Liquor Control Act", "topic": "Alcohol", "group": "Everyday rules"},
    {"province": "NS", "citation": "SNS 2018, c 3", "name": "N.S. Cannabis Control Act", "topic": "Cannabis", "group": "Everyday rules"},
    {"province": "NS", "citation": "SNS 2002, c 12", "name": "N.S. Smoke-free Places Act", "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "NB", "citation": "SNB 2009, c C-16.05", "name": "N.B. Condominium Property Act", "topic": "Condos", "group": "Housing"},
    {"province": "NB", "citation": "RSNB 2012, c 117", "name": "N.B. Trespass Act", "topic": "Trespassing", "group": "Housing"},
    {"province": "NB", "citation": "SNB 1983, c O-0.2", "name": "N.B. Occupational Health and Safety Act", "topic": "Workplace safety", "group": "Work"},
    {"province": "NB", "citation": "RSNB 1973, c W-13", "name": "N.B. Workers' Compensation Act", "topic": "Workplace injuries", "group": "Work"},
    {"province": "NB", "citation": "SNB 2002, c C-28.3", "name": "N.B. Cost of Credit Disclosure and Payday Loans Act", "topic": "Credit and payday loans", "group": "Money"},
    {"province": "NB", "citation": "RSNB 2011, c 126", "name": "N.B. Collection and Debt Settlement Services Act", "topic": "Debt collectors", "group": "Money"},
    {"province": "NB", "citation": "SNB 2020, c 23", "name": "N.B. Family Law Act", "topic": "Family law, parenting and support", "group": "Family"},
    {"province": "NB", "citation": "RSNB 2012, c 107", "name": "N.B. Marital Property Act", "topic": "Dividing property when a couple splits", "group": "Family"},
    {"province": "NB", "citation": "SNB 2022, c 35", "name": "N.B. Child and Youth Well-Being Act", "topic": "Child protection", "group": "Family"},
    {"province": "NB", "citation": "SNB 1976, c M-6.1", "name": "N.B. Medical Consent of Minors Act", "topic": "Consent to treatment for young people", "group": "Health"},
    {"province": "NB", "citation": "RSNB 1973, c M-10", "name": "N.B. Mental Health Act", "topic": "Mental health", "group": "Health"},
    {"province": "NB", "citation": "SNB 2009, c P-7.05", "name": "N.B. Personal Health Information Privacy and Access Act", "topic": "Health records", "group": "Health"},
    {"province": "NB", "citation": "RSNB 2014, c 125", "name": "N.B. Nursing Homes Act", "topic": "Long-term care", "group": "Health"},
    {"province": "NB", "citation": "RSNB 2011, c 154", "name": "N.B. Family Income Security Act", "topic": "Social assistance", "group": "Benefits"},
    {"province": "NB", "citation": "SNB 1997, c E-1.12", "name": "N.B. Education Act", "topic": "School", "group": "Rights and school"},
    {"province": "NB", "citation": "RSNB 1973, c M-17", "name": "N.B. Motor Vehicle Act", "topic": "Driving", "group": "Driving and court"},
    {"province": "NB", "citation": "SNB 1987, c P-22.1", "name": "N.B. Provincial Offences Procedure Act", "topic": "Tickets and fines", "group": "Driving and court"},
    {"province": "NB", "citation": "SNB 2012, c 15", "name": "N.B. Small Claims Act", "topic": "Small claims court", "group": "Driving and court"},
    {"province": "NB", "citation": "RSNB 1973, c L-10", "name": "N.B. Liquor Control Act", "topic": "Alcohol", "group": "Everyday rules"},
    {"province": "NB", "citation": "SNB 2018, c 2", "name": "N.B. Cannabis Control Act", "topic": "Cannabis", "group": "Everyday rules"},
    {"province": "NB", "citation": "RSNB 2011, c 222", "name": "N.B. Smoke-free Places Act", "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "NL", "citation": "SNL 2009, c C-29.1", "name": "N.L. Condominium Act, 2009", "topic": "Condos", "group": "Housing"},
    {"province": "NL", "citation": "RSNL 1990, c P-11", "name": "N.L. Petty Trespass Act", "topic": "Trespassing", "group": "Housing"},
    {"province": "NL", "citation": "RSNL 1990, c O-3", "name": "N.L. Occupational Health and Safety Act", "topic": "Workplace safety", "group": "Work"},
    {"province": "NL", "citation": "SNL 2022, c W-11.1", "name": "N.L. Workplace Health, Safety and Compensation Act, 2022", "topic": "Workplace injuries", "group": "Work"},
    {"province": "NL", "citation": "RSNL 1990, c C-22", "name": "N.L. Collections Act", "topic": "Debt collectors", "group": "Money"},
    {"province": "NL", "citation": "RSNL 1990, c F-2", "name": "N.L. Family Law Act", "topic": "Family law and support", "group": "Family"},
    {"province": "NL", "citation": "RSNL 1990, c C-13", "name": "N.L. Children's Law Act", "topic": "Parenting and custody", "group": "Family"},
    {"province": "NL", "citation": "SNL 2018, c C-12.3", "name": "N.L. Children, Youth and Families Act", "topic": "Child protection", "group": "Family"},
    {"province": "NL", "citation": "SNL 1995, c A-4.1", "name": "N.L. Advance Health Care Directives Act", "topic": "Health care decisions", "group": "Health"},
    {"province": "NL", "citation": "SNL 2006, c M-9.1", "name": "N.L. Mental Health Care and Treatment Act", "topic": "Mental health", "group": "Health"},
    {"province": "NL", "citation": "SNL 2008, c P-7.01", "name": "N.L. Personal Health Information Act", "topic": "Health records", "group": "Health"},
    {"province": "NL", "citation": "SNL 2002, c I-0.1", "name": "N.L. Income and Employment Support Act", "topic": "Income support", "group": "Benefits"},
    {"province": "NL", "citation": "SNL 1997, c S-12.2", "name": "N.L. Schools Act, 1997", "topic": "School", "group": "Rights and school"},
    {"province": "NL", "citation": "RSNL 1990, c H-3", "name": "N.L. Highway Traffic Act", "topic": "Driving", "group": "Driving and court"},
    {"province": "NL", "citation": "SNL 1995, c P-31.1", "name": "N.L. Provincial Offences Act", "topic": "Tickets and fines", "group": "Driving and court"},
    {"province": "NL", "citation": "RSNL 1990, c S-16", "name": "N.L. Small Claims Act", "topic": "Small claims court", "group": "Driving and court"},
    {"province": "NL", "citation": "RSNL 1990, c L-18", "name": "N.L. Liquor Control Act", "topic": "Alcohol", "group": "Everyday rules"},
    {"province": "NL", "citation": "SNL 2018, c C-4.1", "name": "N.L. Cannabis Control Act", "topic": "Cannabis", "group": "Everyday rules"},
    {"province": "NL", "citation": "SNL 2005, c S-16.2", "name": "N.L. Smoke-free Environment Act, 2005", "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "PE", "citation": "RSPEI 1988, c C-16", "name": "P.E.I. Condominium Act", "topic": "Condos", "group": "Housing"},
    {"province": "PE", "citation": "RSPEI 1988, c T-6", "name": "P.E.I. Trespass to Property Act", "topic": "Trespassing", "group": "Housing"},
    {"province": "PE", "citation": "RSPEI 1988, c O-1.01", "name": "P.E.I. Occupational Health and Safety Act", "topic": "Workplace safety", "group": "Work"},
    {"province": "PE", "citation": "RSPEI 1988, c W-7.1", "name": "P.E.I. Workers Compensation Act", "topic": "Workplace injuries", "group": "Work"},
    {"province": "PE", "citation": "RSPEI 1988, c P-2.1", "name": "P.E.I. Payday Loans Act", "topic": "Payday loans", "group": "Money"},
    {"province": "PE", "citation": "RSPEI 1988, c C-11", "name": "P.E.I. Collection Agencies Act", "topic": "Debt collectors", "group": "Money"},
    {"province": "PE", "citation": "RSPEI 1988, c F-2.1", "name": "P.E.I. Family Law Act", "topic": "Family law and support", "group": "Family"},
    {"province": "PE", "citation": "RSPEI 1988, c C-6.1", "name": "P.E.I. Children's Law Act", "topic": "Parenting and custody", "group": "Family"},
    {"province": "PE", "citation": "RSPEI 1988, c C-6.01", "name": "P.E.I. Child, Youth and Family Services Act", "topic": "Child protection", "group": "Family"},
    {"province": "PE", "citation": "RSPEI 1988, c C-17.2", "name": "P.E.I. Consent to Treatment and Health Care Directives Act", "topic": "Consent to treatment", "group": "Health"},
    {"province": "PE", "citation": "RSPEI 1988, c M-6.2", "name": "P.E.I. Mental Health Act", "topic": "Mental health", "group": "Health"},
    {"province": "PE", "citation": "RSPEI 1988, c H-1.41", "name": "P.E.I. Health Information Act", "topic": "Health records", "group": "Health"},
    {"province": "PE", "citation": "RSPEI 1988, c C-13", "name": "P.E.I. Community Care Facilities and Nursing Homes Act", "topic": "Long-term care", "group": "Health"},
    {"province": "PE", "citation": "RSPEI 1988, c S-4.3", "name": "P.E.I. Social Assistance Act", "topic": "Social assistance", "group": "Benefits"},
    {"province": "PE", "citation": "RSPEI 1988, c S-9.2", "name": "P.E.I. Supports for Persons with Disabilities Act", "topic": "Disability support", "group": "Benefits"},
    {"province": "PE", "citation": "RSPEI 1988, c E-.02", "name": "P.E.I. Education Act", "topic": "School", "group": "Rights and school"},
    {"province": "PE", "citation": "RSPEI 1988, c H-5", "name": "P.E.I. Highway Traffic Act", "topic": "Driving", "group": "Driving and court"},
    {"province": "PE", "citation": "RSPEI 1988, c S-9", "name": "P.E.I. Summary Proceedings Act", "topic": "Tickets and fines", "group": "Driving and court"},
    {"province": "PE", "citation": "RSPEI 1988, c L-14", "name": "P.E.I. Liquor Control Act", "topic": "Alcohol", "group": "Everyday rules"},
    {"province": "PE", "citation": "RSPEI 1988, c C-1.2", "name": "P.E.I. Cannabis Control Act", "topic": "Cannabis", "group": "Everyday rules"},
    {"province": "PE", "citation": "RSPEI 1988, c S-4.2", "name": "P.E.I. Smoke-free Places Act", "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "PE", "citation": "RSPEI 1988, c D-13.01", "name": "P.E.I. Dog Owners Act", "topic": "Dog owners", "group": "Everyday rules"},
    {"province": "YT", "citation": "SY 2015, c 4", "name": "Yukon Condominium Act, 2015", "topic": "Condos", "group": "Housing"},
    {"province": "YT", "citation": "SY 2021, c 11", "name": "Yukon Workers' Safety and Compensation Act", "topic": "Workplace safety and injuries", "group": "Work"},
    {"province": "YT", "citation": "RSY 2002, c 35", "name": "Yukon Collection Act", "topic": "Debt collectors", "group": "Money"},
    {"province": "YT", "citation": "RSY 2002, c 31", "name": "Yukon Children's Law Act", "topic": "Parenting and custody", "group": "Family"},
    {"province": "YT", "citation": "RSY 2002, c 83", "name": "Yukon Family Property and Support Act", "topic": "Family property and support", "group": "Family"},
    {"province": "YT", "citation": "SY 2008, c 1", "name": "Yukon Child and Family Services Act", "topic": "Child protection", "group": "Family"},
    {"province": "YT", "citation": "SY 2003, c 21, Sch B", "name": "Yukon Care Consent Act", "topic": "Consent to treatment", "group": "Health"},
    {"province": "YT", "citation": "RSY 2002, c 150", "name": "Yukon Mental Health Act", "topic": "Mental health", "group": "Health"},
    {"province": "YT", "citation": "SY 2013, c 16", "name": "Yukon Health Information Privacy and Management Act", "topic": "Health records", "group": "Health"},
    {"province": "YT", "citation": "RSY 2002, c 205", "name": "Yukon Social Assistance Act", "topic": "Social assistance", "group": "Benefits"},
    {"province": "YT", "citation": "RSY 2002, c 61", "name": "Yukon Education Act", "topic": "School", "group": "Rights and school"},
    {"province": "YT", "citation": "RSY 2002, c 153", "name": "Yukon Motor Vehicles Act", "topic": "Driving", "group": "Driving and court"},
    {"province": "YT", "citation": "RSY 2002, c 210", "name": "Yukon Summary Convictions Act", "topic": "Tickets and fines", "group": "Driving and court"},
    {"province": "YT", "citation": "RSY 2002, c 204", "name": "Yukon Small Claims Court Act", "topic": "Small claims court", "group": "Driving and court"},
    {"province": "YT", "citation": "RSY 2002, c 140", "name": "Yukon Liquor Act", "topic": "Alcohol", "group": "Everyday rules"},
    {"province": "YT", "citation": "SY 2018, c 4", "name": "Yukon Cannabis Control and Regulation Act", "topic": "Cannabis", "group": "Everyday rules"},
    {"province": "YT", "citation": "SY 2019, c 14", "name": "Yukon Tobacco and Vaping Products Control and Regulation Act", "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "YT", "citation": "SY 2022, c 13", "name": "Yukon Animal Protection and Control Act", "topic": "Animals and dogs", "group": "Everyday rules"},
    {"province": "NT", "citation": "RSNWT 1988, c C-15", "name": "N.W.T. Condominium Act", "topic": "Condos", "group": "Housing"},
    {"province": "NT", "citation": "RSNWT 1988, c S-1", "name": "N.W.T. Safety Act", "topic": "Workplace safety", "group": "Work"},
    {"province": "NT", "citation": "SNWT 2007, c 21", "name": "N.W.T. Workers' Compensation Act", "topic": "Workplace injuries", "group": "Work"},
    {"province": "NT", "citation": "SNWT 2011, c 23", "name": "N.W.T. Cost of Credit Disclosure Act", "topic": "Credit and loans", "group": "Money"},
    {"province": "NT", "citation": "SNWT 1997, c 18", "name": "N.W.T. Family Law Act", "topic": "Family law and support", "group": "Family"},
    {"province": "NT", "citation": "SNWT 1997, c 14", "name": "N.W.T. Children's Law Act", "topic": "Parenting and custody", "group": "Family"},
    {"province": "NT", "citation": "SNWT 1997, c 13", "name": "N.W.T. Child and Family Services Act", "topic": "Child protection", "group": "Family"},
    {"province": "NT", "citation": "SNWT 2005, c 16", "name": "N.W.T. Personal Directives Act", "topic": "Health care decisions", "group": "Health"},
    {"province": "NT", "citation": "SNWT 2015, c 26", "name": "N.W.T. Mental Health Act", "topic": "Mental health", "group": "Health"},
    {"province": "NT", "citation": "SNWT 2014, c 2", "name": "N.W.T. Health Information Act", "topic": "Health records", "group": "Health"},
    {"province": "NT", "citation": "RSNWT 1988, c S-10", "name": "N.W.T. Social Assistance Act", "topic": "Social assistance", "group": "Benefits"},
    {"province": "NT", "citation": "SNWT 1995, c 28", "name": "N.W.T. Education Act", "topic": "School", "group": "Rights and school"},
    {"province": "NT", "citation": "RSNWT 1988, c M-16", "name": "N.W.T. Motor Vehicles Act", "topic": "Driving", "group": "Driving and court"},
    {"province": "NT", "citation": "RSNWT 1988, c S-15", "name": "N.W.T. Summary Conviction Procedures Act", "topic": "Tickets and fines", "group": "Driving and court"},
    {"province": "NT", "citation": "RSNWT 1988, c T-2", "name": "N.W.T. Territorial Court Act", "topic": "Small claims court", "group": "Driving and court"},
    {"province": "NT", "citation": "SNWT 2007, c 15", "name": "N.W.T. Liquor Act", "topic": "Alcohol", "group": "Everyday rules"},
    {"province": "NT", "citation": "SNWT 2018, c 6", "name": "N.W.T. Cannabis Products Act", "topic": "Cannabis", "group": "Everyday rules"},
    {"province": "NT", "citation": "SNWT 2019, c 31", "name": "N.W.T. Tobacco and Vapour Products Control Act", "topic": "Smoking and vaping", "group": "Everyday rules"},
    {"province": "NT", "citation": "RSNWT 1988, c D-7", "name": "N.W.T. Dog Act", "topic": "Dogs", "group": "Everyday rules"},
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
    {"province": "BC", "citation": "BC Reg 43/2000", "name": "B.C. Reg. 43/2000", "title": "Strata Property Regulation",
     "parent": "B.C. Strata Property Act"},
    {"province": "BC", "citation": "BC Reg 57/2009", "name": "B.C. Reg. 57/2009", "title": "Payday Loans Regulation",
     "parent": "B.C. Business Practices and Consumer Protection Act"},
    {"province": "BC", "citation": "BC Reg 290/2021", "name": "B.C. Reg. 290/2021", "title": "High-Cost Credit Products Regulation",
     "parent": "B.C. Business Practices and Consumer Protection Act"},
    {"province": "BC", "citation": "BC Reg 295/2004", "name": "B.C. Reg. 295/2004", "title": "Debt Collection and Repayment Regulation",
     "parent": "B.C. Business Practices and Consumer Protection Act"},
    {"province": "BC", "citation": "BC Reg 263/2002", "name": "B.C. Reg. 263/2002", "title": "Employment and Assistance Regulation",
     "parent": "B.C. Employment and Assistance Act"},
    {"province": "BC", "citation": "BC Reg 265/2002", "name": "B.C. Reg. 265/2002",
     "title": "Employment and Assistance for Persons with Disabilities Regulation",
     "parent": "B.C. Employment and Assistance for Persons with Disabilities Act"},
    {"province": "BC", "citation": "BC Reg 179/2005", "name": "B.C. Reg. 179/2005", "title": "Small Claims Court Monetary Limit Regulation",
     "parent": "B.C. Small Claims Act"},
    {"province": "BC", "citation": "BC Reg 232/2018", "name": "B.C. Reg. 232/2018", "title": "Tribunal Small Claims Regulation",
     "parent": "B.C. Civil Resolution Tribunal Act"},
    {"province": "AB", "citation": "Alta Reg 168/2000", "name": "Alta. Reg. 168/2000", "title": "Condominium Property Regulation",
     "parent": "Alberta Condominium Property Act"},
    {"province": "AB", "citation": "Alta Reg 157/2009", "name": "Alta. Reg. 157/2009", "title": "Payday Loans Regulation",
     "parent": "Alberta Consumer Protection Act"},
    {"province": "AB", "citation": "Alta Reg 132/2018", "name": "Alta. Reg. 132/2018", "title": "High-cost Credit Regulation",
     "parent": "Alberta Consumer Protection Act"},
    {"province": "AB", "citation": "Alta Reg 194/99", "name": "Alta. Reg. 194/99",
     "title": "Collection and Debt Repayment Practices Regulation", "parent": "Alberta Consumer Protection Act"},
    {"province": "AB", "citation": "Alta Reg 304/2002", "name": "Alta. Reg. 304/2002",
     "title": "Use of Highway and Rules of the Road Regulation", "parent": "Alberta Traffic Safety Act"},
    {"province": "AB", "citation": "Alta Reg 320/2002", "name": "Alta. Reg. 320/2002",
     "title": "Operator Licensing and Vehicle Control Regulation", "parent": "Alberta Traffic Safety Act"},
    {"province": "AB", "citation": "Alta Reg 331/2002", "name": "Alta. Reg. 331/2002",
     "title": "Demerit Point Program and Service of Documents Regulation", "parent": "Alberta Traffic Safety Act"},
    {"province": "AB", "citation": "Alta Reg 122/2011", "name": "Alta. Reg. 122/2011",
     "title": "Income Support, Training and Health Benefits Regulation", "parent": "Alberta Income and Employment Supports Act"},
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
    {"province": "QC", "citation": "CQLR c C-24.2, r 37", "name": "CQLR c C-24.2, r. 37", "title": "Regulation respecting demerit points",
     "parent": "Que. Highway Safety Code"},
    {"province": "QC", "citation": "CQLR c A-13.1.1, r 1", "name": "CQLR c A-13.1.1, r. 1",
     "title": "Individual and Family Assistance Regulation", "parent": "Que. Individual and Family Assistance Act"},
    {"province": "QC", "citation": "CQLR c P-38.002, r 1", "name": "CQLR c P-38.002, r. 1",
     "title": "Regulation respecting the application of the Act to promote the protection of persons by establishing a framework with regard to dogs",
     "parent": "Que. Act to promote the protection of persons by establishing a framework with regard to dogs"},
    {"province": "YT", "citation": "YOIC 2025/160", "name": "Y.O.I.C. 2025/160", "title": "Residential Tenancies Regulation",
     "parent": "Yukon Residential Tenancies Act"},
    {"province": "NT", "citation": "NWT Reg 020-2008", "name": "N.W.T. Reg. 020-2008", "title": "Employment Standards Regulations",
     "parent": "N.W.T. Employment Standards Act"},
    {"province": "NT", "citation": "NWT Reg 052-2010", "name": "N.W.T. Reg. 052-2010", "title": "Residential Tenancies Regulations",
     "parent": "N.W.T. Residential Tenancies Act"},
    # Key regulations for the other eight provinces and territories (Dec 7, 2026).
    {"province": "SK", "citation": "RRS c S-50.12 Reg 1", "name": "Sask. Small Claims Regulations, 2017", "title": "Small Claims Regulations, 2017",
     "parent": "Sask. Small Claims Act, 2016"},
    {"province": "SK", "citation": "RRS c P-4.3 Reg 1", "name": "Sask. Payday Loans Regulations", "title": "Payday Loans Regulations",
     "parent": "Sask. Payday Loans Act"},
    {"province": "SK", "citation": "RRS c C-15 Reg 1", "name": "Sask. Collection Agents Regulations", "title": "Collection Agents Regulations",
     "parent": "Sask. Collection Agents Act"},
    {"province": "SK", "citation": "RRS c C-26.1 Reg 2", "name": "Sask. Condominium Property Regulations, 2001", "title": "Condominium Property Regulations, 2001",
     "parent": "Sask. Condominium Property Act, 1993"},
    {"province": "SK", "citation": "RRS c S-8 Reg 13", "name": "Sask. Saskatchewan Income Support Regulations", "title": "Saskatchewan Income Support Regulations",
     "parent": "Sask. Saskatchewan Assistance Act"},
    {"province": "SK", "citation": "RRS c S-8 Reg 11", "name": "Sask. Saskatchewan Assured Income for Disability Regulations, 2012", "title": "Saskatchewan Assured Income for Disability Regulations, 2012",
     "parent": "Sask. Saskatchewan Assistance Act"},
    {"province": "MB", "citation": "Man Reg 99/2007", "name": "Man. Reg. 99/2007", "title": "Payday Loans Regulation",
     "parent": "Manitoba Consumer Protection Act"},
    {"province": "MB", "citation": "Man Reg 52/2023", "name": "Man. Reg. 52/2023", "title": "Manitoba Child Support Guidelines Regulation",
     "parent": "Manitoba Family Law Act"},
    {"province": "MB", "citation": "Man Reg 164/2014", "name": "Man. Reg. 164/2014", "title": "Condominium Regulation",
     "parent": "Manitoba Condominium Act"},
    {"province": "MB", "citation": "Man Reg 404/88 R", "name": "Man. Reg. 404/88 R", "title": "Assistance Regulation",
     "parent": "Manitoba Manitoba Assistance Act"},
    {"province": "MB", "citation": "Man Reg 164/2022", "name": "Man. Reg. 164/2022", "title": "Disability Support Regulation",
     "parent": "Manitoba Disability Support Act"},
    {"province": "MB", "citation": "Man Reg 283/2014", "name": "Man. Reg. 283/2014", "title": "Court of King's Bench Small Claims Practices Regulation",
     "parent": "Manitoba Court of King's Bench Small Claims Practices Act"},
    {"province": "MB", "citation": "Man Reg 96/2017", "name": "Man. Reg. 96/2017", "title": "Preset Fines and Offence Descriptions Regulation",
     "parent": "Manitoba Provincial Offences Act"},
    {"province": "NS", "citation": "NS Reg 248/2009", "name": "N.S. Reg. 248/2009", "title": "Payday Lenders Regulations",
     "parent": "N.S. Consumer Protection Act"},
    {"province": "NS", "citation": "NS Reg 5/2021", "name": "N.S. Reg. 5/2021", "title": "Collection and Debt Management Agencies Regulations",
     "parent": "N.S. Collection and Debt Management Agencies Act"},
    {"province": "NS", "citation": "NS Reg 60/1971", "name": "N.S. Reg. 60/1971", "title": "Condominium Regulations",
     "parent": "N.S. Condominium Act"},
    {"province": "NS", "citation": "NS Reg 195/2019", "name": "N.S. Reg. 195/2019", "title": "Employment Support and Income Assistance Regulations",
     "parent": "N.S. Employment Support and Income Assistance Act"},
    {"province": "NS", "citation": "NS Reg 53/1998", "name": "N.S. Reg. 53/1998", "title": "Provincial Child Support Guidelines",
     "parent": "N.S. Parenting and Support Act"},
    {"province": "NS", "citation": "NS Reg 17/93", "name": "N.S. Reg. 17/93", "title": "Small Claims Court Forms and Procedures Regulations",
     "parent": "N.S. Small Claims Court Act"},
    {"province": "NB", "citation": "NB Reg 2017-23", "name": "N.B. Reg. 2017-23", "title": "Payday Lending",
     "parent": "N.B. Cost of Credit Disclosure and Payday Loans Act"},
    {"province": "NB", "citation": "NB Reg 2021-19", "name": "N.B. Reg. 2021-19", "title": "Child Support Guidelines",
     "parent": "N.B. Family Law Act"},
    {"province": "NB", "citation": "NB Reg 2009-51", "name": "N.B. Reg. 2009-51", "title": "Young Driver",
     "parent": "N.B. Motor Vehicle Act"},
    {"province": "NL", "citation": "NLR 10/19", "name": "N.L.R. 10/19", "title": "Payday Loans Regulations",
     "parent": "N.L. Consumer Protection and Business Practices Act"},
    {"province": "NL", "citation": "CNLR 986/96", "name": "C.N.L.R. 986/96", "title": "Collections Regulations",
     "parent": "N.L. Collections Act"},
    {"province": "NL", "citation": "NLR 80/11", "name": "N.L.R. 80/11", "title": "Condominium Regulations, 2011",
     "parent": "N.L. Condominium Act, 2009"},
    {"province": "NL", "citation": "NLR 40/98", "name": "N.L.R. 40/98", "title": "Child Support Guidelines Regulations",
     "parent": "N.L. Family Law Act"},
    {"province": "NL", "citation": "CNLR 753/96", "name": "C.N.L.R. 753/96", "title": "Highway Traffic Demerit Point System Regulations",
     "parent": "N.L. Highway Traffic Act"},
    {"province": "NL", "citation": "NLR 144/04", "name": "N.L.R. 144/04", "title": "Income and Employment Support Regulations",
     "parent": "N.L. Income and Employment Support Act"},
    {"province": "NL", "citation": "NLR 102/24", "name": "N.L.R. 102/24", "title": "Disability Benefit Regulations",
     "parent": "N.L. Income and Employment Support Act"},
    {"province": "NL", "citation": "NLR 69/04", "name": "N.L.R. 69/04", "title": "Small Claims Regulations",
     "parent": "N.L. Small Claims Act"},
    {"province": "PE", "citation": "PEI Reg EC67/13", "name": "P.E.I. Reg. EC67/13", "title": "Payday Loans Act Regulations",
     "parent": "P.E.I. Payday Loans Act"},
    {"province": "PE", "citation": "PEI Reg EC450/95", "name": "P.E.I. Reg. EC450/95", "title": "Collection Agencies Act Regulations",
     "parent": "P.E.I. Collection Agencies Act"},
    {"province": "PE", "citation": "PEI Reg EC10/78", "name": "P.E.I. Reg. EC10/78", "title": "Condominium Act Regulations",
     "parent": "P.E.I. Condominium Act"},
    {"province": "PE", "citation": "PEI Reg EC1216/80", "name": "P.E.I. Reg. EC1216/80", "title": "Demerit Point System Regulations",
     "parent": "P.E.I. Highway Traffic Act"},
    {"province": "PE", "citation": "PEI Reg EC225/07", "name": "P.E.I. Reg. EC225/07", "title": "Graduated Driver Licensing Regulations",
     "parent": "P.E.I. Highway Traffic Act"},
    {"province": "PE", "citation": "PEI Reg EC98/21", "name": "P.E.I. Reg. EC98/21", "title": "Child Support Regulations",
     "parent": "P.E.I. Children's Law Act"},
    {"province": "PE", "citation": "PEI Reg EC737/21", "name": "P.E.I. Reg. EC737/21", "title": "Supports for Persons with Disabilities Act General Regulations",
     "parent": "P.E.I. Supports for Persons with Disabilities Act"},
    {"province": "YT", "citation": "YOIC 1995/152", "name": "Y.O.I.C. 1995/152", "title": "Small Claims Court Regulations",
     "parent": "Yukon Small Claims Court Act"},
    {"province": "YT", "citation": "YOIC 2000/63", "name": "Y.O.I.C. 2000/63", "title": "Yukon Child Support Guidelines",
     "parent": "Yukon Family Property and Support Act"},
    {"province": "YT", "citation": "YOIC 2012/83", "name": "Y.O.I.C. 2012/83", "title": "Social Assistance Regulation",
     "parent": "Yukon Social Assistance Act"},
    {"province": "YT", "citation": "YOIC 2022/22", "name": "Y.O.I.C. 2022/22", "title": "Condominium General Regulation",
     "parent": "Yukon Condominium Act, 2015"},
    {"province": "YT", "citation": "YOIC 2025/135", "name": "Y.O.I.C. 2025/135", "title": "Collection Agents Regulation",
     "parent": "Yukon Collection Act"},
    {"province": "NT", "citation": "NWT Reg 138-98", "name": "N.W.T. Reg. 138-98", "title": "Child Support Guidelines",
     "parent": "N.W.T. Children's Law Act"},
    {"province": "NT", "citation": "NWT Reg 098-2008", "name": "N.W.T. Reg. 098-2008", "title": "Condominium Regulations",
     "parent": "N.W.T. Condominium Act"},
    {"province": "NT", "citation": "NWT Reg 049-2003", "name": "N.W.T. Reg. 049-2003", "title": "Debt Collection Practice Regulations",
     "parent": "N.W.T. Consumer Protection Act"},
    {"province": "NT", "citation": "NWT Reg 093-93", "name": "N.W.T. Reg. 093-93", "title": "Driver's Licence Demerit Point Regulations",
     "parent": "N.W.T. Motor Vehicles Act"},
    {"province": "NT", "citation": "NWT Reg 038-2024", "name": "N.W.T. Reg. 038-2024", "title": "Income Assistance Regulations",
     "parent": "N.W.T. Social Assistance Act"},
    {"province": "NT", "citation": "NWT Reg 037-2024", "name": "N.W.T. Reg. 037-2024", "title": "Income Assistance for Seniors and Persons With Disabilities Regulations",
     "parent": "N.W.T. Social Assistance Act"},
]

# Added Dec 8, 2026: Ontario's newest areas everywhere else (car insurance and accident benefits, wills
# and estates, deadlines to sue, accessibility), plus powers of attorney and substitute decisions. Not in the
# data: accessibility Acts for Alberta, P.E.I., Yukon and the N.W.T.; a separate wills Act for P.E.I. (its
# Probate Act has the wills rules); an adult guardianship Act for N.L. and Manitoba (Manitoba's is about
# vulnerable persons with a mental disability, left out). Quebec's wills, estates, protection mandates and
# time limits are Civil Code articles (see the Civil Code entry above).
PROVINCE_LAWS += [
    {"province": "AB", "citation": "RSA 2000, c I-3", "name": "Alberta Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "AB", "citation": "SA 2010, c W-12.2", "name": "Alberta Wills and Succession Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "AB", "citation": "SA 2014, c E-12.5", "name": "Alberta Estate Administration Act", "topic": "Handling an estate (probate)", "group": "Family"},
    {"province": "AB", "citation": "RSA 2000, c L-12", "name": "Alberta Limitations Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "AB", "citation": "RSA 2000, c P-20", "name": "Alberta Powers of Attorney Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "AB", "citation": "SA 2008, c A-4.2", "name": "Alberta Adult Guardianship and Trusteeship Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "AB", "citation": "RSA 2000, c P-6", "name": "Alberta Personal Directives Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "BC", "citation": "RSBC 1996, c 231", "name": "B.C. Insurance (Vehicle) Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "BC", "citation": "SBC 2009, c 13", "name": "B.C. Wills, Estates and Succession Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "BC", "citation": "SBC 2012, c 13", "name": "B.C. Limitation Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "BC", "citation": "SBC 2021, c 19", "name": "B.C. Accessible British Columbia Act", "topic": "Accessibility", "group": "Rights and school"},
    {"province": "BC", "citation": "RSBC 1996, c 370", "name": "B.C. Power of Attorney Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "BC", "citation": "RSBC 1996, c 405", "name": "B.C. Representation Agreement Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "BC", "citation": "RSBC 1996, c 6", "name": "B.C. Adult Guardianship Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "SK", "citation": "RSS 1978, c A-35", "name": "Sask. Automobile Accident Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "SK", "citation": "SS 1996, c W-14.1", "name": "Sask. Wills Act, 1996", "topic": "Wills and estates", "group": "Family"},
    {"province": "SK", "citation": "SS 2019, c I-13.2", "name": "Sask. Intestate Succession Act, 2019", "topic": "Wills and estates", "group": "Family"},
    {"province": "SK", "citation": "SS 1998, c A-4.1", "name": "Sask. Administration of Estates Act", "topic": "Handling an estate (probate)", "group": "Family"},
    {"province": "SK", "citation": "SS 2004, c L-16.1", "name": "Sask. Limitations Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "SK", "citation": "SS 2023, c 19", "name": "Sask. Accessible Saskatchewan Act", "topic": "Accessibility", "group": "Rights and school"},
    {"province": "SK", "citation": "SS 2002, c P-20.3", "name": "Sask. Powers of Attorney Act, 2002", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "SK", "citation": "SS 2000, c A-5.3", "name": "Sask. Adult Guardianship and Co-decision-making Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "MB", "citation": "CCSM c P215", "name": "Manitoba Public Insurance Corporation Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "MB", "citation": "CCSM c W150", "name": "Manitoba Wills Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "MB", "citation": "CCSM c I85", "name": "Manitoba Intestate Succession Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "MB", "citation": "CCSM c L150", "name": "Manitoba Limitations Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "MB", "citation": "CCSM c A1.7", "name": "Manitoba Accessibility for Manitobans Act", "topic": "Accessibility", "group": "Rights and school"},
    {"province": "MB", "citation": "CCSM c P97", "name": "Manitoba Powers of Attorney Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "NS", "citation": "RSNS 1989, c 231", "name": "N.S. Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "NS", "citation": "RSNS 1989, c 505", "name": "N.S. Wills Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "NS", "citation": "RSNS 1989, c 236", "name": "N.S. Intestate Succession Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "NS", "citation": "SNS 2000, c 31", "name": "N.S. Probate Act", "topic": "Handling an estate (probate)", "group": "Family"},
    {"province": "NS", "citation": "SNS 2014, c 35", "name": "N.S. Limitation of Actions Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "NS", "citation": "SNS 2017, c 2", "name": "N.S. Accessibility Act", "topic": "Accessibility", "group": "Rights and school"},
    {"province": "NS", "citation": "RSNS 1989, c 352", "name": "N.S. Powers of Attorney Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "NS", "citation": "SNS 2017, c 4", "name": "N.S. Adult Capacity and Decision-making Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "NB", "citation": "RSNB 1973, c I-12", "name": "N.B. Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "NB", "citation": "RSNB 1973, c W-9", "name": "N.B. Wills Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "NB", "citation": "RSNB 1973, c D-9", "name": "N.B. Devolution of Estates Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "NB", "citation": "SNB 1982, c P-17.1", "name": "N.B. Probate Court Act", "topic": "Handling an estate (probate)", "group": "Family"},
    {"province": "NB", "citation": "SNB 2009, c L-8.5", "name": "N.B. Limitation of Actions Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "NB", "citation": "SNB 2024, c 27", "name": "N.B. Accessibility Act", "topic": "Accessibility", "group": "Rights and school"},
    {"province": "NB", "citation": "SNB 2019, c 30", "name": "N.B. Enduring Powers of Attorney Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "NB", "citation": "SNB 2022, c 60", "name": "N.B. Supported Decision-Making and Representation Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "NL", "citation": "RSNL 1990, c A-22", "name": "N.L. Automobile Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "NL", "citation": "RSNL 1990, c W-10", "name": "N.L. Wills Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "NL", "citation": "RSNL 1990, c I-21", "name": "N.L. Intestate Succession Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "NL", "citation": "SNL 1995, c L-16.1", "name": "N.L. Limitations Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "NL", "citation": "SNL 2021, c A-1.001", "name": "N.L. Accessibility Act", "topic": "Accessibility", "group": "Rights and school"},
    {"province": "NL", "citation": "RSNL 1990, c E-11", "name": "N.L. Enduring Powers of Attorney Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "PE", "citation": "RSPEI 1988, c I-4", "name": "P.E.I. Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "PE", "citation": "RSPEI 1988, c P-21", "name": "P.E.I. Probate Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "PE", "citation": "RSPEI 1988, c S-7", "name": "P.E.I. Statute of Limitations", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "PE", "citation": "RSPEI 1988, c P-16.1", "name": "P.E.I. Powers of Attorney and Personal Directives Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "PE", "citation": "RSPEI 1988, c A-4.2", "name": "P.E.I. Adult Guardianship and Trusteeship Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "YT", "citation": "RSY 2002, c 119", "name": "Yukon Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "YT", "citation": "RSY 2002, c 230", "name": "Yukon Wills Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "YT", "citation": "RSY 2002, c 77", "name": "Yukon Estate Administration Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "YT", "citation": "RSY 2002, c 139", "name": "Yukon Limitation of Actions Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "YT", "citation": "RSY 2002, c 73", "name": "Yukon Enduring Power of Attorney Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "YT", "citation": "SY 2003, c 21, Sch A", "name": "Yukon Adult Protection and Decision Making Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "NT", "citation": "RSNWT 1988, c I-4", "name": "N.W.T. Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "NT", "citation": "RSNWT 1988, c W-5", "name": "N.W.T. Wills Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "NT", "citation": "RSNWT 1988, c I-10", "name": "N.W.T. Intestate Succession Act", "topic": "Wills and estates", "group": "Family"},
    {"province": "NT", "citation": "RSNWT 1988, c L-8", "name": "N.W.T. Limitation of Actions Act", "topic": "Deadlines to sue", "group": "Driving and court"},
    {"province": "NT", "citation": "SNWT 2001, c 15", "name": "N.W.T. Powers of Attorney Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "NT", "citation": "SNWT 1994, c 29", "name": "N.W.T. Guardianship and Trusteeship Act", "topic": "Powers of attorney and substitute decisions", "group": "Family"},
    {"province": "QC", "citation": "CQLR c A-25", "name": "Que. Automobile Insurance Act", "topic": "Car insurance and accident benefits", "group": "Driving and court"},
    {"province": "QC", "citation": "CQLR c E-20.1", "name": "Que. Act to secure handicapped persons in the exercise of their rights", "topic": "Accessibility", "group": "Rights and school"},
]
PROVINCE_REGULATIONS += [
    {"province": "AB", "citation": "Alta Reg 123/2004", "name": "Alta. Reg. 123/2004", "title": "Minor Injury Regulation", "parent": "Alberta Insurance Act"},
    {"province": "AB", "citation": "Alta Reg 352/72", "name": "Alta. Reg. 352/72", "title": "Automobile Accident Insurance Benefits Regulation", "parent": "Alberta Insurance Act"},
    {"province": "BC", "citation": "BC Reg 59/2021", "name": "B.C. Reg. 59/2021", "title": "Enhanced Accident Benefits Regulation", "parent": "B.C. Insurance (Vehicle) Act"},
    {"province": "BC", "citation": "BC Reg 447/83", "name": "B.C. Reg. 447/83", "title": "Insurance (Vehicle) Regulation", "parent": "B.C. Insurance (Vehicle) Act"},
    {"province": "SK", "citation": "RRS c A-35 Reg 5", "name": "Sask. Automobile Accident Insurance (Injury) Regulations", "title": "Automobile Accident Insurance (Injury) Regulations", "parent": "Sask. Automobile Accident Insurance Act"},
    {"province": "MB", "citation": "Man Reg 40/94", "name": "Man. Reg. 40/94", "title": "Reimbursement of Expenses (Universal Bodily Injury Compensation) Regulation", "parent": "Manitoba Public Insurance Corporation Act"},
    {"province": "MB", "citation": "Man Reg 171/2015", "name": "Man. Reg. 171/2015", "title": "Accessible Customer Service Standard Regulation", "parent": "Manitoba Accessibility for Manitobans Act"},
    {"province": "NB", "citation": "NB Reg 2003-20", "name": "N.B. Reg. 2003-20", "title": "Injury Regulation", "parent": "N.B. Insurance Act"},
    {"province": "NL", "citation": "NLR 56/19", "name": "N.L.R. 56/19", "title": "Automobile Insurance Regulations, 2019", "parent": "N.L. Automobile Insurance Act"},
    {"province": "QC", "citation": "CQLR c A-25, r 12", "name": "CQLR c A-25, r. 12", "title": "Regulation respecting indemnities payable under Title II of the Automobile Insurance Act", "parent": "Que. Automobile Insurance Act"},
]

# ---- Federal laws: they apply in every province and territory, so search adds them to every
# province's own laws (their chunks are tagged with the province code "FED"). Only the Criminal
# Code's everyday sections are used ("articles" ranges, by section number).
FEDERAL = "FED"
FEDERAL_LAWS = [
    {"citation": "RSC 1985, c 3 (2nd Supp)", "name": "Divorce Act", "topic": "Divorce, custody and support"},
    {"citation": "SC 1996, c 23", "name": "Employment Insurance Act", "topic": "Employment Insurance (EI)"},
    {"citation": "RSC 1985, c L-2", "name": "Canada Labour Code",
     "topic": "Federally regulated work (banks, airlines, telecoms, trucking between provinces)"},
    {"citation": "RSC 1985, c C-46", "name": "Criminal Code",
     "about": "self-defence, harassment, threats, assault, sexual assault, intimate images, impaired driving, theft, "
              "extortion, break-ins, fraud, identity theft, mischief and citizen's arrest",
     "articles": [(34, 35), (162, 162), (264, 268), (271, 273), (320, 320), (322, 322), (334, 334), (346, 346),
                  (348, 348), (380, 380), (402, 402), (430, 430), (494, 494)],
     # In 320, keep only impaired driving (320.11 to 320.39), not hate propaganda or conversion therapy.
     "skip": ["320", "320.1", "320.2", "320.3", "320.4", "320.101", "320.102", "320.103", "320.104", "320.1001"],
     "topic": "Crimes in everyday life"},
    {"citation": "SC 2000, c 5", "name": "Personal Information Protection and Electronic Documents Act",
     "topic": "Privacy with businesses (PIPEDA)"},
    {"citation": "RSC 1985, c O-9", "name": "Old Age Security Act", "topic": "Old Age Security"},
    {"citation": "RSC 1985, c C-8", "name": "Canada Pension Plan", "topic": "Canada Pension Plan"},
    {"citation": "RSC 1985, c B-3", "name": "Bankruptcy and Insolvency Act",
     "about": "personal bankruptcy, consumer proposals, what you can keep, collection stops, discharge and debts "
              "that survive bankruptcy",
     # Definitions, assignments, consumer proposals (66.x), property and stays (67 to 71),
     # claims (121) and discharge (168 to 182). The rest is mostly about companies and trustees.
     "articles": [(2, 2), (49, 49), (66, 71), (121, 121), (168, 182)],
     "topic": "Debt, bankruptcy and consumer proposals"},
    {"citation": "SC 2001, c 27", "name": "Immigration and Refugee Protection Act",
     "topic": "Immigration and refugees"},
    {"citation": "RSC 1985, c H-6", "name": "Canadian Human Rights Act",
     "topic": "Discrimination by federal employers and services"},
    {"citation": "SC 2002, c 1", "name": "Youth Criminal Justice Act", "topic": "Young people and crime"},
    {"citation": "SC 2018, c 16", "name": "Cannabis Act",
     "about": "how much cannabis adults may carry, share and grow at home, and giving or selling it to young people",
     "articles": [(2, 2), (8, 12)],
     "topic": "Cannabis"},
    {"citation": "SC 1996, c 19", "name": "Controlled Drugs and Substances Act",
     "topic": "Drugs (including the Good Samaritan overdose rule)"},
    {"citation": "RSC 1985, c C-29", "name": "Citizenship Act", "topic": "Canadian citizenship"},
    {"citation": "SC 1994, c 28", "name": "Canada Student Financial Assistance Act", "topic": "Student loans and grants"},
    {"citation": "SC 2023, c 17", "name": "Canada Disability Benefit Act", "topic": "Canada Disability Benefit"},
    {"citation": "RSC 1985, c I-15", "name": "Interest Act", "topic": "Interest rates on loans and mortgages"},
    {"citation": "SC 2005, c 47, s 1", "name": "Wage Earner Protection Program Act",
     "topic": "Unpaid wages when an employer goes bankrupt"},
    {"citation": "RSC 1985, c 1 (5th Supp)", "name": "Income Tax Act",
     "about": "the medical expense and disability tax credits, the GST/HST credit, the Canada Child Benefit "
              "and the Canada Workers Benefit",
     # Only these sections; the GST/HST credit is in the Income Tax Act (s. 122.5), not the Excise Tax Act.
     "only": ["118.2", "118.3", "118.4", "122.5", "122.51", "122.6", "122.61", "122.62", "122.63", "122.64",
              "122.7", "122.71", "122.72"],
     "topic": "Tax credits and benefits"},
]
FEDERAL_REGULATIONS = [
    {"citation": "SOR/97-175", "name": "SOR/97-175", "title": "Federal Child Support Guidelines", "parent": "Divorce Act"},
    {"citation": "SOR/96-332", "name": "SOR/96-332", "title": "Employment Insurance Regulations",
     "parent": "Employment Insurance Act"},
    {"citation": "CRC, c 986", "name": "C.R.C., c. 986", "title": "Canada Labour Standards Regulations",
     "parent": "Canada Labour Code"},
    {"citation": "CRC, c 1246", "name": "C.R.C., c. 1246", "title": "Old Age Security Regulations",
     "parent": "Old Age Security Act"},
    {"citation": "CRC, c 385", "name": "C.R.C., c. 385", "title": "Canada Pension Plan Regulations",
     "parent": "Canada Pension Plan"},
    {"citation": "SOR/2025-35", "name": "SOR/2025-35", "title": "Canada Disability Benefit Regulations",
     "parent": "Canada Disability Benefit Act"},
    {"citation": "SOR/2008-222", "name": "SOR/2008-222", "title": "Wage Earner Protection Program Regulations",
     "parent": "Wage Earner Protection Program Act"},
    {"citation": "SOR/95-329", "name": "SOR/95-329", "title": "Canada Student Financial Assistance Regulations",
     "parent": "Canada Student Financial Assistance Act"},
]

CIVIL_CODE = "Civil Code of Québec"
# Quebec's codes are numbered by article, not section.
BY_ARTICLE = {CIVIL_CODE, "Que. Code of Civil Procedure", "Que. Code of Penal Procedure"}


def cite(law, number):
    """How a section is cited: 'Residential Tenancies Act, 2006, s. 116', but
    Quebec's codes are numbered by article: 'Civil Code of Québec, art. 1896'."""
    return f"{law}, {'art.' if law in BY_ARTICLE else 's.'} {number}"


def in_range(number, first, last):
    """Whether a section/article number like '1892.1' is between first and last."""
    import re as _re
    match = _re.match(r"\d+", str(number))
    return bool(match) and first <= int(match.group()) <= last


def in_ranges(number, ranges):
    """Whether a section/article number is inside any of (first, last) ranges."""
    return any(in_range(number, first, last) for first, last in ranges)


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
             + [law["name"] for law in PROVINCE_LAWS] + [r["name"] for r in PROVINCE_REGULATIONS]
             + [law["name"] for law in FEDERAL_LAWS] + [r["name"] for r in FEDERAL_REGULATIONS])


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
    if province == FEDERAL:
        # .../eng/XML/D-3.4.xml -> https://laws-lois.justice.gc.ca/eng/acts/D-3.4/ (regulations: /eng/regulations/)
        from urllib.parse import unquote
        code = unquote(api_url.rsplit("/", 1)[-1]).removesuffix(".xml")
        kind = "regulations" if code.startswith(("SOR", "SI", "C.R.C")) else "acts"
        return f"https://laws-lois.justice.gc.ca/eng/{kind}/{code.replace(', ', ',_')}/"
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
                law["sections"] = {k: v for k, v in law["sections"].items() if in_ranges(k, item["articles"])}
                law["num_sections"] = len(law["sections"])
                law["display"] = f"{item['name']}, {item['about']} ({PROVINCES[province]})"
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
    laws += fetch_federal()
    return laws


def fetch_federal():
    """The federal Acts and regulations in FEDERAL_LAWS / FEDERAL_REGULATIONS."""
    laws = []
    everywhere = "federal law, applies in every province and territory"
    acts = download_ontario("LEGISLATION", FEDERAL)
    for item in FEDERAL_LAWS:
        rows = acts[acts["citation_en"] == item["citation"]]
        if rows.empty:
            print(f"!! Could not find '{item['citation']}' (federal) in the dataset")
            continue
        law = law_record(rows.iloc[0], item["name"], FEDERAL)
        law["display"] = f"{item['name']} ({everywhere})"
        if "articles" in item or "only" in item:
            law["sections"] = {k: v for k, v in law["sections"].items()
                               if (k in item["only"] if "only" in item else in_ranges(k, item["articles"]))
                               and k not in item.get("skip", [])}
            law["num_sections"] = len(law["sections"])
            law["display"] = f"{item['name']}, {item['about']} ({everywhere})"
        laws.append(law)
    regulations = download_ontario("REGULATIONS", FEDERAL)
    for reg in FEDERAL_REGULATIONS:
        rows = regulations[regulations["citation_en"] == reg["citation"]]
        if rows.empty:
            print(f"!! Could not find '{reg['citation']}' (federal) in the dataset")
            continue
        law = law_record(rows.iloc[0], reg["name"], FEDERAL)
        law["kind"] = "regulation"
        law["title"], law["parent"] = reg["title"], reg["parent"]
        law["display"] = (f"{reg['name']} ({reg['title']}), a regulation under the {reg['parent']} "
                          f"({everywhere})")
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
