# Data notice for `patients.json`

`patients.json` is a **derived, de-identified subset of 20 ICU stays** from hospital B of the
PhysioNet/Computing in Cardiology Challenge 2019 training data:

> Reyna MA, Josef CS, Jeter R, et al. Early Prediction of Sepsis From Clinical Data: The PhysioNet/Computing
> in Cardiology Challenge 2019. *Critical Care Medicine* 48(2):210-217, 2020.
> Data: https://physionet.org/content/challenge-2019/1.0.0/

**Source notices and scope.** The PhysioNet project page links
[CC BY 4.0](https://physionet.org/content/challenge-2019/view-license/1.0.0/).
The source distribution's [LICENSE.txt](https://physionet.org/content/challenge-2019/1.0.0/LICENSE.txt)
contains the [Open Database License (ODbL) v1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Both source notices are retained here; neither is described as superseding the other.
The derived database `patients.json` is made available under **ODbL v1.0**; the source-content
attribution and CC BY notice remain attached to the reused records. This is separate from the
repository's MIT code license. Original raw `.psv` files are excluded; the derivative is redistributed.
No endorsement by the source authors or PhysioNet is implied. Data are supplied without warranties;
see the linked license texts for their full terms and disclaimers.

**Transformations.** Patients chosen by a seeded random draw (seed 7, filtered to 30-120 h stays; see
`scripts/export_demo.py`; 12 septic and 8 non-septic stays, septic inferred onset >=24 h);
the opening case is selected separately to illustrate a successful warning. Record IDs, age and sex
are kept as in the source; eight vitals/labs carried forward hour by hour and rounded;
qSOFA/NEWS2 computed from carried-forward source vitals before display rounding; model scores (rounded to 4 decimals) and TreeSHAP
drivers added. No attempt was made to re-identify anyone. `results.json` contains only aggregate statistics.

Not for clinical use.

A copy of the ODbL v1.0 text as distributed with the dataset is in `ODbL-LICENSE.txt` (this folder) and `licenses/`.
