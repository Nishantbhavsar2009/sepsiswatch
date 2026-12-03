"""Human-readable feature names for the explanation panel."""
BASE = {
    "HR": "Heart rate", "O2Sat": "O2 saturation", "Temp": "Temperature", "SBP": "Systolic BP", "MAP": "Mean arterial pressure",
    "DBP": "Diastolic BP", "Resp": "Respiratory rate", "EtCO2": "End-tidal CO2", "BaseExcess": "Base excess", "HCO3": "Bicarbonate",
    "FiO2": "FiO2", "pH": "Blood pH", "PaCO2": "PaCO2", "SaO2": "SaO2", "AST": "AST", "BUN": "BUN", "Alkalinephos": "Alk. phosphatase",
    "Calcium": "Calcium", "Chloride": "Chloride", "Creatinine": "Creatinine", "Bilirubin_direct": "Direct bilirubin", "Glucose": "Glucose",
    "Lactate": "Lactate", "Magnesium": "Magnesium", "Phosphate": "Phosphate", "Potassium": "Potassium", "Bilirubin_total": "Total bilirubin",
    "TroponinI": "Troponin I", "Hct": "Hematocrit", "Hgb": "Hemoglobin", "PTT": "PTT", "WBC": "White cell count", "Fibrinogen": "Fibrinogen",
    "Platelets": "Platelets", "Age": "Age", "Gender": "Sex", "HospAdmTime": "Hours hospital->ICU", "ICULOS": "Hours in ICU",
    "shock_index": "Shock index (HR/SBP)", "n_labs_measured": "Lab values recorded so far",
}


def pretty(name: str) -> str:
    if name in BASE:
        return BASE[name]
    for suf, fmt in (("_age", "Hours since {} measured"), ("_mean6", "{} (6 h mean)"), ("_min6", "{} (6 h min)"),
                     ("_max6", "{} (6 h max)"), ("_d6", "{} change over 6 h")):
        if name.endswith(suf):
            return fmt.format(BASE.get(name[: -len(suf)], name[: -len(suf)]))
    return name
