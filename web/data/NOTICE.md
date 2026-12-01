# Data notice for `patients.json`

`patients.json` is a **derived, de-identified subset of 20 ICU stays** from hospital B of the
PhysioNet/Computing in Cardiology Challenge 2019 training data:

> Reyna MA, Josef CS, Jeter R, et al. Early Prediction of Sepsis From Clinical Data: The PhysioNet/Computing
> in Cardiology Challenge 2019. *Critical Care Medicine* 48(2):210-217, 2020.
> Data: https://physionet.org/content/challenge-2019/1.0.0/

**Licence.** The PhysioNet project page lists CC BY 4.0; the distributed data files include the Open Database
License (ODbL) v1.0 (https://opendatacommons.org/licenses/odbl/1-0/). To satisfy both, this derived file is
attributed to the source above and is itself made available under **ODbL v1.0**. Original raw `.psv` files are
not included in this repository.

**Transformations.** Patients chosen by a seeded random draw (seed 7, filtered to 30-120 h stays; see
`scripts/export_demo.py`); record IDs, age and sex kept as in the source; eight vitals/labs carried forward
hour by hour and rounded; qSOFA/NEWS2 computed from them; model scores (rounded to 4 decimals) and TreeSHAP
drivers added. No attempt was made to re-identify anyone. `results.json` contains only aggregate statistics.

Not for clinical use.

A copy of the ODbL v1.0 text as distributed with the dataset is in `ODbL-LICENSE.txt` (this folder) and `licenses/`.
