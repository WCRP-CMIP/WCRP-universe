"""
Generate CMIP7 experiment entries

Not actually all experiments,
rather just those listed in
[Dunne et al., 2025](https://doi.org/10.5194/gmd-18-6671-2025)
for the CMIP7 fast-track
(plus a few extras that have been requested since).

Each experiment is made up of:

- a `UniverseExperiment`: the fields written to `experiment/` in this repository
- a `CMIP7Experiment`: the fields written to `experiment/` in the CMIP7-CVs repository

Fields set to `NOT_WRITTEN` are left out of the written file
(unlike `None`, which is written as `null`).

The activities (written to the CMIP7-CVs repository)
and their references (written to this repository)
are written at the end,
with each activity's experiments derived from the experiments' `activity` field.
"""

import copy
import dataclasses
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from ascii_latex import to_ascii_latex_recursive

REPO_ROOT = Path(__file__).parents[1]
UNIVERSE_ROOT = REPO_ROOT
PROJECT_ROOT = REPO_ROOT / ".." / "CMIP7-CVs"


class NotWritten(Enum):
    """Type of the sentinel for fields that should not be written"""

    NOT_WRITTEN = "NOT_WRITTEN"


NOT_WRITTEN = NotWritten.NOT_WRITTEN


@dataclass(frozen=True, kw_only=True)
class UniverseExperiment:
    """
    Experiment fields written to the universe

    Optional fields default to `NOT_WRITTEN`.
    These are generally fields that are defined in the CMIP7 CVs instead.
    """

    drs_name: str
    description: str
    activity: str
    required_model_components: list[str]
    additional_allowed_model_components: list[str]
    min_ensemble_size: int
    tier: int
    branch_information: str | None | NotWritten = NOT_WRITTEN
    parent_activity: str | None | NotWritten = NOT_WRITTEN
    parent_experiment: str | None | NotWritten = NOT_WRITTEN
    parent_mip_era: str | None | NotWritten = NOT_WRITTEN
    start_timestamp: str | None | NotWritten = NOT_WRITTEN
    end_timestamp: str | None | NotWritten = NOT_WRITTEN
    min_number_yrs_per_sim: float | None | NotWritten = NOT_WRITTEN


@dataclass(frozen=True, kw_only=True)
class CMIP7Experiment:
    """
    Experiment fields written to the CMIP7 CVs

    Optional fields default to `NOT_WRITTEN`.
    These are generally fields that are already defined in the universe.
    """

    tier: int
    description: str | NotWritten = NOT_WRITTEN
    branch_information: str | None | NotWritten = NOT_WRITTEN
    parent_activity: str | None | NotWritten = NOT_WRITTEN
    parent_experiment: str | None | NotWritten = NOT_WRITTEN
    parent_mip_era: str | None | NotWritten = NOT_WRITTEN
    start_timestamp: str | None | NotWritten = NOT_WRITTEN
    end_timestamp: str | None | NotWritten = NOT_WRITTEN
    min_number_yrs_per_sim: float | None | NotWritten = NOT_WRITTEN
    min_ensemble_size: int | NotWritten = NOT_WRITTEN


@dataclass(frozen=True)
class Experiment:
    universe: UniverseExperiment
    cmip7: CMIP7Experiment


@dataclass(frozen=True, kw_only=True)
class Activity:
    """Activity, written to the CMIP7 CVs"""

    id: str
    references: list[str]
    """DOIs (or URLs if there is no DOI) of the activity's references"""

    description: str | NotWritten = NOT_WRITTEN


@dataclass(frozen=True, kw_only=True)
class Reference:
    """Reference, written to the universe"""

    id: str
    citation: str
    doi: str


ACTIVITIES: dict[str, Activity] = {
    activity.id: activity
    for activity in (
        Activity(
            id="aerchemmip",
            references=[
                "https://doi.org/10.5194/gmd-10-585-2017",
            ],
        ),
        Activity(
            id="c4mip",
            references=[
                "https://doi.org/10.5194/gmd-17-8141-2024",
                "https://doi.org/10.5194/gmd-18-5699-2025",
                "https://doi.org/10.5194/gmd-9-2853-2016",
            ],
        ),
        Activity(
            id="cfmip",
            references=[
                # "https://doi.org/10.5194/gmd-10-359-2017",
                "https://doi.org/10.5194/gmd-19-8693-2026",
                "https://doi.org/10.1029/2023GL104786",
                # # CMIP6 version ref
                # "https://doi.org/10.1007/s00382-016-3488-6",
                # "https://doi.org/10.5194/gmd-10-359-2017",
            ],
        ),
        Activity(
            id="cmip",
            references=["https://doi.org/10.5194/gmd-18-6671-2025"],
            description=(
                # If you were doing this for CMIP6, you would write DECK and historical
                # as historical was separate from the DECK in CMIP6, but isn't in CMIP7,
                # see https://github.com/WCRP-CMIP/CMIP7-CVs/issues/327
                "CMIP core common experiments i.e. the DECK (Diagnostic, Evaluation and Characterization of Klima)."
            ),
        ),
        Activity(
            id="damip",
            references=["https://doi.org/10.5194/gmd-18-4399-2025"],
        ),
        Activity(
            id="dcpp",
            references=[
                "https://doi.org/10.5194/gmd-9-3751-2016",
            ],
        ),
        Activity(
            id="geomip",
            references=[
                "https://doi.org/10.5194/gmd-17-2583-2024",
                "https://doi.org/10.1175/BAMS-D-25-0191.1",
            ],
        ),
        Activity(
            id="lmip",
            references=["https://doi.org/10.5194/gmd-9-2809-2016"],
        ),
        Activity(
            id="pmip",
            references=[
                "https://doi.org/10.5194/gmd-10-3979-2017",
                "https://doi.org/10.5194/cp-19-883-2023",
            ],
        ),
        Activity(
            id="rfmip",
            references=[
                "https://doi.org/10.5194/gmd-9-3447-2016",
                "https://doi.org/10.5194/acp-20-9591-2020",
                "https://doi.org/10.5194/gmd-19-4447-2026",
            ],
        ),
        Activity(
            id="polmip",
            references=[
                "https://doi.org/10.1038/s41467-025-62983-5",
                "https://doi.org/10.1016/j.eng.2024.11.023",
                "https://doi.org/10.1016/j.accre.2023.11.004",
                "https://dx.doi.org/10.1088/1748-9326/adfbfb",
                "https://doi.org/10.5281/zenodo.21487424",
            ],
            description=(
                "Policy-Aligned Model Intercomparison Project (PolMIP). PolMIP is designed as a complementary effort "
                "to existing MIPs. While ScenarioMIP explores the breadth of future forcing levels under idealized "
                "assumptions, PolMIP focuses on the depth of policy-driven pathways, offering higher fidelity for "
                "regions where specific mitigation strategies and timelines are defined. By providing a coordinated "
                "infrastructure for policy-driven scenario simulations, PolMIP aims to deliver actionable science for "
                "national climate assessments, enhance the policy relevance of CMIP, and foster closer collaboration "
                "between the climate modeling community and policymakers. Ultimately, PolMIP seeks to ensure that the "
                "next generation of climate projections is not only scientifically robust but also deeply rooted in "
                "the real-world decisions shaping our collective future. The project has completed phase 1: "
                "demonstration and proof of concept, starting from the SSP2-com scenario that was developed by Chinese "
                "scientists that aligns with China's carbon neutrality pledge (peaking carbon emissions before 2030 "
                "and achieving carbon neutrality before 2060) within the SSP2 socioeconomic framework and the NDC data "
                "of countries worldwide. The next phase will expand the framework to include policy-aligned scenarios "
                "from other nations and regions, creating a multi-country ensemble that enables consistent "
                "cross-comparison of national climate action strategies under a unified protocol."
            ),
        ),
        Activity(
            id="scenariomip",
            references=["https://doi.org/10.5194/egusphere-2024-3765"],
            description=(
                "Future scenario experiments. Exploration of the future climate under a (selected) range of possible "
                "boundary conditions. In CMIP7, the priority tier for experiments is conditional on whether you are "
                "doing emissions- or concentration-driven simulations. There is no way to express this in the CVs (nor "
                "time to implement something to handle this conditionality). This means that, for your particular "
                "situation, some experiments may be at a lower tier than is listed in the CVs. For example, the `vl` "
                "scenario is tier 1 for concentration-driven models and tier 2 for emissions-driven models. However, "
                "in the CVs, we have used the highest priority tier (across all the possible conditionalities). Hence "
                "`vl` is listed as tier 1 in the CVs (even though it is actually tier 2 for emissions-driven models). "
                "For details, please see the full description in the ScenarioMIP description papers."
            ),
        ),
        Activity(
            id="firemip",
            references=[
                "https://gmd.copernicus.org/articles/19/3989/2026/",
            ],
            description=(
                "Fire Model Intercomparison Project. In CMIP7, FireMIP expands into the fully coupled Earth system "
                "modeling framework to: (1) evaluate fire simulations in state-of-the-art fully coupled Earth system "
                "models (ESMs); (2) assess fire regime changes in the past, present, and future, and identify their "
                "primary natural and anthropogenic forcings and causal pathways within the Earth system, including the "
                "associated uncertainties; and (3) quantify the impacts of fires and fire changes on climate, "
                "ecosystems, and society across Earth system components, regions, and timescales, and elucidate the "
                "underlying mechanisms. FireMIP in CMIP7 will advance fire and fire-related modeling in fully coupled "
                "ESMs, and provide a quantitative, comprehensive, and process-based understanding of fire's role in "
                "the Earth system by using models that incorporate critical climate feedbacks and CMIP7 multi-model, "
                "multi-initial-condition, and multi-scenario ensembles."
            ),
        ),
        Activity(
            id="tipmip",
            references=[
                "https://doi.org/10.5194/egusphere-2025-1899",
                "https://doi.org/10.5194/gmd-19-6941-2026",
                "https://doi.org/10.5194/egusphere-2026-1698",
            ],
        ),
        Activity(
            id="wiemip",
            # No DOI yet, the protocol paper is in preparation
            references=[
                "https://wiemip.github.io/",
                "https://www.sparkclimate.org/warming-induced-emissions/wie-mip",
            ],
            description=(
                "Warming-Induced Emissions Model Intercomparison Project (WIEMIP). WIEMIP uses offline land models to "
                "investigate the response of Earth system processes affected by warming (including fire, wetlands and "
                "wetland methane, nitrogen cycling, soil nitrous oxide, biogenic volatile organic compounds, "
                "permafrost emissions and vegetation demography) using idealized and future scenarios. The idealized "
                "experiments are land-only versions of the 1pctCO2 experiments, repeated with individual "
                "warming-induced processes turned off to quantify the impact of each process on the land carbon "
                "feedback factors (beta and gamma). The future experiments are driven by CMIP7 ScenarioMIP scenarios "
                "along with custom constant-temperature-after-peak (CTAP) scenarios to understand the effects of "
                "overshoot, stabilization and non-overshoot."
            ),
        ),
    )
}

# Commonly used model component combinations
AOGCM = dict(
    required_model_components=["aogcm"],
    additional_allowed_model_components=["aer", "chem", "bgc"],
)
ESM = dict(
    required_model_components=["aogcm", "bgc"],
    additional_allowed_model_components=["aer", "chem"],
)
AGCM = dict(
    required_model_components=["agcm"],
    additional_allowed_model_components=["aer", "chem", "bgc"],
)
AGCM_AER = dict(
    required_model_components=["agcm", "aer"],
    additional_allowed_model_components=["chem", "bgc"],
)
AGCM_AER_CHEM = dict(
    required_model_components=["agcm", "aer", "chem"],
    additional_allowed_model_components=["bgc"],
)
AOGCM_AER = dict(
    required_model_components=["aogcm", "aer"],
    additional_allowed_model_components=["bgc", "chem"],
)
AOGCM_AER_CHEM = dict(
    required_model_components=["aogcm", "aer", "chem"],
    additional_allowed_model_components=["bgc"],
)
# AerChemMIP model component conventions
# (confirmed by the AerChemMIP co-chairs in https://github.com/WCRP-CMIP/WCRP-universe/pull/459#issuecomment-6810556476):
# - experiments that need chemistry (CHEM in the AerChemMIP2 paper, https://doi.org/10.5194/gmd-19-3477-2026)
#   require `aer` as well as `chem` because CHEM is defined as "trace gas chemistry and aerosols",
#   i.e. interactive chemistry on top of AER.
#   Hence there is no chemistry-only (`chem` without `aer`) component combination.
# - the reference experiments (`histSST`, `pdClim-control`, `(esm-)scen7-h-SST`) require `aer`,
#   matching their perturbation experiments.
#   The deliberate exception is `(esm-)scen7-vl-SST`, which only requires `agcm`.
#   It is also the reference for the afforestation/reforestation experiments,
#   which models with minimal capability are invited to run (alongside `(esm-)scen7-vl-SST-pdLU`).

# `pdClim-control` has similar branching advice to `piClim-control`
# (branch at a time of your choosing, ideally from within the period used for the climatology),
# as confirmed by the AerChemMIP co-chairs in
# https://github.com/WCRP-CMIP/WCRP-universe/pull/459#issuecomment-6810556476.
# Unlike `piClim-control` (parent `piControl`), the `pdClim-*` experiments have no fixed parent.
# Groups can branch from either `historical` or `esm-hist`
# (https://github.com/WCRP-CMIP/WCRP-universe/pull/459#issuecomment-6869503458)
# and only a single parent can be specified, so the branch information explains this instead.
# Every `pdClim-*` and `piClim-*` experiment is "Same as" its control.

# Universe fields for experiments that branch from piControl
FROM_PICONTROL = dict(
    branch_information="Branch from `piControl` at a time of your choosing",
    parent_activity="cmip",
    parent_experiment="picontrol",
)


@dataclass(frozen=True)
class Holder:
    """
    Holder of the experiments generated so far

    The holder is never modified in place.
    Instead, `add` returns a new holder with the added experiment.
    """

    activities: dict[str, Activity]
    experiments: dict[str, Experiment] = dataclasses.field(default_factory=dict)

    def add(self, universe: UniverseExperiment, cmip7: CMIP7Experiment) -> "Holder":
        """Get a new holder, with the given experiment added"""
        id = universe.drs_name.lower()
        if id in self.experiments:
            raise AssertionError(f"{id} is already registered")

        if universe.activity not in self.activities:
            raise AssertionError(f"Unknown activity for {id}: {universe.activity}")

        experiment = Experiment(
            universe=copy.deepcopy(universe), cmip7=copy.deepcopy(cmip7)
        )

        return dataclasses.replace(
            self, experiments={**self.experiments, id: experiment}
        )

    def get(self, id_or_drs_name: str) -> Experiment:
        """Get a registered experiment from its id or its DRS name"""
        # Ids are always the lowercase version of the DRS name
        id = id_or_drs_name.lower()
        try:
            return self.experiments[id]
        except KeyError:
            msg = (
                f"{id} is not registered (yet?). Registered: {sorted(self.experiments)}"
            )
            raise KeyError(msg)


def pick(obj: Any, *fields: str) -> dict[str, Any]:
    """Grab some fields from a dataclass, e.g. a parent's universe fields"""
    return {k: getattr(obj, k) for k in fields}


def year(timestamp: str) -> int:
    return int(timestamp.split("-")[0])


def esm_name(name: str | None | NotWritten) -> str | None | NotWritten:
    """
    Get the name of the emissions-driven equivalent of a concentration-driven experiment

    Works for both ids and DRS names.
    `None` and `NOT_WRITTEN` are passed through unchanged.
    """
    if name is None or name is NOT_WRITTEN:
        return name

    if name.lower() == "historical":
        return "esm-hist"

    return f"esm-{name}"


def esm_backticks(text: str) -> str:
    """Switch every experiment named in backticks to its emissions-driven equivalent"""
    return re.sub(r"`([^`]+)`", lambda m: f"`{esm_name(m.group(1))}`", text)


def esm_variant(
    concentration_driven: UniverseExperiment,
    *,
    description: str | None = None,
    **overrides: Any,
) -> UniverseExperiment:
    """
    Get the emissions-driven equivalent of a concentration-driven experiment

    Parameters
    ----------
    concentration_driven
        Concentration-driven experiment

    description
        Description of the emissions-driven experiment.
        If not supplied, the concentration-driven experiment's description must say
        that it uses prescribed carbon dioxide concentrations
        and point to the emissions-driven experiment.
        This is then swapped around.

    **overrides
        Any other fields to override, e.g. the model components
        (by default, `ESM`) or the tier

    Returns
    -------
    :
        Emissions-driven experiment
    """
    drs_name = esm_name(concentration_driven.drs_name)
    if description is None:
        concentration_driven_info = (
            "prescribed carbon dioxide concentrations (for prescribed "
            f"carbon dioxide emissions, see `{drs_name}`)"
        )
        if concentration_driven.description.count(concentration_driven_info) != 1:
            raise AssertionError(concentration_driven.description)

        description = concentration_driven.description.replace(
            concentration_driven_info,
            (
                "prescribed carbon dioxide emissions (for prescribed carbon dioxide concentrations, see "
                f"`{concentration_driven.drs_name}`)"
            ),
        )

    branch_information = concentration_driven.branch_information
    if isinstance(branch_information, str):
        branch_information = esm_backticks(branch_information)

    return dataclasses.replace(
        concentration_driven,
        **{
            "drs_name": drs_name,
            "description": description,
            "branch_information": branch_information,
            "parent_experiment": esm_name(concentration_driven.parent_experiment),
            **ESM,
            **overrides,
        },
    )


# Scenario-style experiments (ScenarioMIP, PolMIP) duplicate their timing info
# in the project so that the info doesn't need to be looked up from the universe.
def scenario_cmip7(universe: UniverseExperiment) -> CMIP7Experiment:
    return CMIP7Experiment(
        **pick(
            universe,
            "start_timestamp",
            "end_timestamp",
            "min_number_yrs_per_sim",
            "tier",
        ),
        parent_mip_era="cmip7",
    )


def scenario_description(description_base: str, drs_name: str) -> str:
    return (
        f"{description_base} Run with prescribed carbon dioxide concentrations (for prescribed carbon dioxide "
        f"emissions, see `{esm_name(drs_name)}`)."
    )


def scenario_extension(
    base: UniverseExperiment, min_number_yrs_per_sim: float = 50.0, tier: int = 1
) -> UniverseExperiment:
    """Get the extension of a scenario"""
    end_year = year(base.end_timestamp)

    return dataclasses.replace(
        base,
        drs_name=f"{base.drs_name}-ext",
        description=f"Extension of `{base.drs_name}` beyond {end_year}.",
        # Unclear to me how this is meant to work.
        # scenario ends at 2100-12-31, extensions starts at 2101-01-01.
        # Is it an implied join rather than a true overlap
        # (like we have for piControl to historical)?
        branch_information=f"Branch from `{base.drs_name}` at {base.end_timestamp}",
        start_timestamp=f"{end_year + 1}-01-01",
        end_timestamp="2500-12-31",
        min_number_yrs_per_sim=min_number_yrs_per_sim,
        parent_activity=base.activity,
        parent_experiment=base.drs_name.lower(),
        tier=tier,
    )


def add_scenario(holder: Holder, universe: UniverseExperiment) -> Holder:
    return holder.add(universe, scenario_cmip7(universe))


def add_deck_and_friends(holder: Holder) -> Holder:
    for (
        drs_name,
        description_start,
        activity,
        components,
    ) in (
        ("1pctCO2", "", "cmip", AOGCM),
        (
            "1pctCO2-bgc",
            (
                "Biogeochemically coupled simulation (i.e. the carbon cycle only 'sees' the increase in atmospheric "
                "carbon dioxide, not any change in temperature) of a "
            ),
            "c4mip",
            ESM,
        ),
        (
            "1pctCO2-rad",
            (
                "Radiatively coupled simulation (i.e. the carbon cycle only 'sees' the increase in temperature, not "
                "any change in atmospheric carbon dioxide) of a "
            ),
            "c4mip",
            ESM,
        ),
    ):
        holder = holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=(
                    f"{description_start}1% per year increase in atmospheric carbon dioxide levels. All other "
                    "conditions are kept the same as piControl."
                ),
                activity=activity,
                **components,
                **FROM_PICONTROL,
                start_timestamp=None,
                end_timestamp=None,
                min_ensemble_size=1,
                tier=1,
            ),
            CMIP7Experiment(
                min_number_yrs_per_sim=150.0, parent_mip_era="cmip7", tier=1
            ),
        )

    for drs_name, description_start, activity in (
        (
            "abrupt-4xCO2",
            "Abrupt quadrupling of atmospheric carbon dioxide levels.",
            "cmip",
        ),
        (
            "abrupt-2xCO2",
            "Abrupt doubling of atmospheric carbon dioxide levels.",
            "cfmip",
        ),
        (
            "abrupt-0p5xCO2",
            "Abrupt halving of atmospheric carbon dioxide levels.",
            "cfmip",
        ),
    ):
        holder = holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=f"{description_start} All other conditions are kept the same as piControl.",
                activity=activity,
                **AOGCM,
                **FROM_PICONTROL,
                start_timestamp=None,
                end_timestamp=None,
                min_ensemble_size=1,
                tier=1,
            ),
            CMIP7Experiment(
                min_number_yrs_per_sim=300.0, parent_mip_era="cmip7", tier=1
            ),
        )

    amip_sst_p4k = (
        "sea surface temperatures are increased by 4K in ice-free regions (sea ice and SSTs in grid boxes containing "
        "sea ice remain the same as in the `amip` experiment)"
    )
    for drs_name, description, activity, start_timestamp, tier in (
        (
            "amip",
            (
                "Simulation of the climate of the recent past with prescribed sea surface temperatures and sea ice "
                "concentrations."
            ),
            "cmip",
            "1979-01-01",
            1,
        ),
        (
            "amip-p4K",
            f"Same as the `amip` simulation, except {amip_sst_p4k}.",
            "cfmip",
            "1979-01-01",
            1,
        ),
        (
            "amip-m4K",
            (
                f"Same as the `amip` simulation, except {amip_sst_p4k.replace('increased', 'decreased')}."
            ),
            "cfmip",
            "1979-01-01",
            1,
        ),
        (
            "amip-p4K-SST-rad",
            (
                f"Same as the `amip` simulation, except {amip_sst_p4k} when calculating the upward longwave radiation "
                "from the sea surface using the Planck function (see Ogura et al., 2023, "
                "https://doi.org/10.1029/2023GL104786)."
            ),
            "cfmip",
            "1979-01-01",
            2,
        ),
        (
            "amip-p4K-SST-turb",
            (
                f"Same as the `amip` simulation, except {amip_sst_p4k} when calculating the turbulent transport of the "
                "latent and sensible heat fluxes at the air-sea interface using bulk aerodynamic formulae (see Ogura "
                "et al., 2023, https://doi.org/10.1029/2023GL104786)."
            ),
            "cfmip",
            "1979-01-01",
            2,
        ),
        (
            "amip-piForcing",
            (
                "Same as `amip` simulation, except it starts in 1870 and all forcings are set to pre-industrial levels "
                "rather than time-varying forcings."
            ),
            "cfmip",
            "1870-01-01",
            1,
        ),
    ):
        end_timestamp = "2021-12-31"
        holder = holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=description,
                activity=activity,
                **AGCM,
                branch_information=None,
                parent_activity=None,
                parent_experiment=None,
                parent_mip_era=None,
                start_timestamp=None,
                end_timestamp=None,
                min_ensemble_size=1,
                tier=tier,
            ),
            CMIP7Experiment(
                start_timestamp=start_timestamp,
                end_timestamp=end_timestamp,
                min_number_yrs_per_sim=float(
                    year(end_timestamp) - year(start_timestamp) + 1
                ),
                # Not the same as the universe tier for some experiments
                tier=1,
            ),
        )

    holder = holder.add(
        UniverseExperiment(
            drs_name="dcppB-forecast-cmip6",
            description=(
                "Simulation to examine forced climate change and variability up to 10 years into the future. This "
                "forecast is initialised from observations with forcing from ssp245 applied over its extent."
            ),
            activity="dcpp",
            # "ism" not included
            **AOGCM,
            branch_information=None,
            parent_activity=None,
            parent_experiment=None,
            parent_mip_era=None,
            # Not perfect, but the best we can do right now.
            # See https://github.com/ESGF/esgf-vocab/issues/241
            start_timestamp=None,
            end_timestamp="2035-12-31",
            min_number_yrs_per_sim=10.0,
            min_ensemble_size=10,
            tier=1,
        ),
        CMIP7Experiment(tier=1),
    )

    # The control and historical experiments,
    # each alongside its emissions-driven equivalent
    picontrol_spinup = UniverseExperiment(
        drs_name="piControl-spinup",
        description=(
            "Spin-up simulation. Used to get the model into a state of approximate radiative equilibrium before "
            "starting the `piControl` simulation."
        ),
        activity="cmip",
        **AOGCM,
        branch_information=None,
        parent_activity=None,
        parent_experiment=None,
        parent_mip_era=None,
        start_timestamp=None,
        end_timestamp=None,
        min_ensemble_size=1,
        tier=1,
    )
    picontrol_spinup_cmip7 = CMIP7Experiment(min_number_yrs_per_sim=None, tier=3)
    holder = holder.add(picontrol_spinup, picontrol_spinup_cmip7).add(
        esm_variant(
            picontrol_spinup,
            description=esm_backticks(picontrol_spinup.description),
        ),
        picontrol_spinup_cmip7,
    )

    picontrol = UniverseExperiment(
        drs_name="piControl",
        description=(
            "Pre-industrial control simulation with prescribed carbon dioxide concentrations (for prescribed carbon "
            "dioxide emissions, see `esm-piControl`). Used to characterise natural variability and unforced behaviour."
        ),
        activity="cmip",
        **AOGCM,
        branch_information="Branch from `piControl-spinup` at a time of your choosing",
        parent_activity="cmip",
        parent_experiment="picontrol-spinup",
        # Defined in project
        parent_mip_era=NOT_WRITTEN,
        start_timestamp=None,
        end_timestamp=None,
        min_ensemble_size=1,
        tier=1,
    )
    picontrol_cmip7 = CMIP7Experiment(
        min_number_yrs_per_sim=400.0, parent_mip_era="cmip7", tier=1
    )
    holder = holder.add(picontrol, picontrol_cmip7).add(
        esm_variant(picontrol), picontrol_cmip7
    )

    historical = UniverseExperiment(
        drs_name="historical",
        description=(
            "Simulation of the climate of the recent past (typically meaning 1850 to present-day) with prescribed "
            "carbon dioxide concentrations (for prescribed carbon dioxide emissions, see `esm-hist`)."
        ),
        activity="cmip",
        **AOGCM,
        **FROM_PICONTROL,
        start_timestamp="1850-01-01",
        min_ensemble_size=1,
        tier=1,
    )
    historical_cmip7 = CMIP7Experiment(
        start_timestamp="1850-01-01",
        end_timestamp="2021-12-31",
        min_number_yrs_per_sim=172.0,
        parent_mip_era="cmip7",
        tier=1,
    )
    holder = holder.add(historical, historical_cmip7).add(
        esm_variant(historical), historical_cmip7
    )

    return holder


def add_flat10(holder: Holder) -> Holder:
    # Emissions-driven only, so there is no concentration-driven equivalent
    flat10 = UniverseExperiment(
        drs_name="esm-flat10",
        description="10 PgC / yr constant carbon dioxide emissions.",
        activity="c4mip",
        **ESM,
        branch_information="Branch from `esm-piControl` at a time of your choosing",
        parent_activity="cmip",
        parent_experiment="esm-picontrol",
        start_timestamp=None,
        end_timestamp=None,
        min_number_yrs_per_sim=100.0,
        min_ensemble_size=1,
        tier=1,
    )
    flat10_cmip7 = CMIP7Experiment(parent_mip_era="cmip7", tier=1)
    holder = holder.add(flat10, flat10_cmip7)

    definitions = (
        ("flat10-bgc", "Biogeochemically coupled (BGC)"),
        ("flat10-rad", "Radiatively coupled (RAD)"),
    )
    for drs_name, flat10_version in definitions:
        other_experiments_l = [d[0] for d in definitions if d[0] != drs_name]
        if len(other_experiments_l) > 1:
            raise NotImplementedError
        else:
            other_experiments = f"`{other_experiments_l[0]}`"

        description = (
            f"{flat10_version} version of `esm-flat10`. "
            "Driven by prescribed CO2 concentration taken from the `esm-flat10` simulation of the ESM. "
            "All other conditions are kept the same as `piControl`. "
            "This provides the opportunity to diagnose climate-carbon cycle feedbacks "
            "from the `esm-flat10` simulations because it uses identical CO2 concentration. "
            f"Complements {other_experiments}."
        )
        holder = holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=description,
                activity=flat10.activity,
                **ESM,
                min_ensemble_size=1,
                tier=1,
                branch_information=(
                    "Run exactly parallel to the esm-flat10 simulations. "
                    "Branch from the same point of `esm-piControl`."
                ),
                parent_activity=flat10.parent_activity,
                parent_experiment=flat10.parent_experiment,
                # parent_mip_era=,
                start_timestamp=None,
                end_timestamp=None,
                # min_number_yrs_per_sim=
            ),
            CMIP7Experiment(
                tier=1,
                parent_mip_era="cmip7",
                min_number_yrs_per_sim=150.0,
                min_ensemble_size=1,
            ),
        )

    for drs_name, description, min_number_yrs_per_sim in (
        (
            "esm-flat10-cdr",
            (
                "Extension of `esm-flat10` where emissions decline linearly to -10 PgC / yr then stay constant until "
                "cumulative emissions (including the emissions in `esm-flat10`) reach zero. An extra 20 years is "
                "included at the end to allow for calculating averages over different time windows."
            ),
            220.0,
        ),
        (
            "esm-flat10-zec",
            "Extension of `esm-flat10` with zero emissions.",
            100.0,
        ),
    ):
        holder = holder.add(
            dataclasses.replace(
                flat10,
                drs_name=drs_name,
                description=description,
                branch_information="Branch from `esm-flat10` at the end of year 100.",
                min_number_yrs_per_sim=min_number_yrs_per_sim,
                parent_activity=flat10.activity,
                parent_experiment=flat10.drs_name.lower(),
            ),
            flat10_cmip7,
        )

    return holder


def add_damip(holder: Holder) -> Holder:
    def esm_description(description: str) -> str:
        return esm_backticks(description).replace("piControl", "esm-piControl")

    def add_with_esm_equivalent(
        holder: Holder,
        universe: UniverseExperiment,
        cmip7: CMIP7Experiment,
        esm_tier: int,
    ) -> Holder:
        return holder.add(universe, cmip7).add(
            esm_variant(
                universe,
                description=esm_description(universe.description),
                tier=esm_tier,
            ),
            dataclasses.replace(
                cmip7,
                description=esm_description(cmip7.description),
                tier=esm_tier,
            ),
        )

    def cmip7_experiment(
        description: str,
        start_timestamp: str,
        end_timestamp: str,
        min_ensemble_size: int,
        tier: int,
    ) -> CMIP7Experiment:
        return CMIP7Experiment(
            description=description,
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            min_number_yrs_per_sim=float(
                year(end_timestamp) - year(start_timestamp) + 1
            ),
            min_ensemble_size=min_ensemble_size,
            parent_mip_era="cmip7",
            tier=tier,
        )

    hist_forcings = {}
    # The emissions-driven equivalents have their own tiers
    for drs_name, forcing, tier, esm_tier in (
        ("hist-aer", "aerosol", 1, 2),
        ("hist-GHG", "greenhouse gas", 1, 2),
        ("hist-nat", "natural", 1, 2),
        ("hist-lu", "land-use and land-cover", 2, 2),
        (
            "hist-O3",
            (
                "tropospheric and stratospheric ozone concentration changes "
                "(these are prescribed throughout the atmospheric column)"
            ),
            2,
            2,
        ),
        ("hist-volc", "volcanic stratospheric aerosol", 3, 3),
    ):
        hist_forcings[drs_name] = forcing
        description_template = (
            f"Response to historical {forcing} forcing ({{extension}}). All "
            "other conditions are kept the same as piControl."
        )
        holder = add_with_esm_equivalent(
            holder,
            UniverseExperiment(
                drs_name=drs_name,
                description=description_template.format(
                    extension=(
                        "often with extension using forcings from a scenario simulation specific to the CMIP "
                        "phase"
                    ),
                ),
                activity="damip",
                **AOGCM,
                **FROM_PICONTROL,
                start_timestamp="1850-01-01",
                min_ensemble_size=1,
                tier=tier,
            ),
            cmip7_experiment(
                description=description_template.format(
                    extension="with extension using forcings from the `scen7-m` scenario simulation",
                ),
                start_timestamp="1850-01-01",
                end_timestamp="2035-12-31",
                min_ensemble_size=3,
                tier=tier,
            ),
            esm_tier=esm_tier,
        )

    for drs_name, parent_drs_name, tier in (
        ("scen7-m-aer", "hist-aer", 3),
        ("scen7-m-GHG", "hist-GHG", 3),
        ("scen7-m-O3", "hist-O3", 3),
    ):
        description_template = (
            f"Response to {hist_forcings[parent_drs_name]} forcing in the {{scenario}} scenario. All "
            "other conditions are kept the same as piControl."
        )
        holder = add_with_esm_equivalent(
            holder,
            UniverseExperiment(
                drs_name=drs_name,
                description=description_template.format(scenario="CMIP7 `scen7-m`"),
                activity="damip",
                **AOGCM,
                branch_information=f"Branch from the end of `{parent_drs_name}`",
                parent_activity="damip",
                parent_experiment=parent_drs_name.lower(),
                start_timestamp="2036-01-01",
                min_ensemble_size=1,
                tier=tier,
            ),
            cmip7_experiment(
                description=description_template.format(scenario="`scen7-m`"),
                start_timestamp="2036-01-01",
                end_timestamp="2100-12-31",
                min_ensemble_size=1,
                tier=tier,
            ),
            esm_tier=tier,
        )

    return holder


def add_lmip(holder: Holder) -> Holder:
    start_timestamp = "1850-01-01"
    end_timestamp = holder.get("historical").cmip7.end_timestamp
    holder = holder.add(
        UniverseExperiment(
            drs_name="land-hist",
            description=(
                "Land-only version of `historical` with prescribed climate and weather inputs required to "
                "drive land models. "
                "The land model setup should be "
                "the same as that used in the equivalent coupled model historical experiment (`historical` or `esm-hist`), "
                "other than minor parameter tunings to adjust to the differences in coupled model runs versus prescribed climate runs."
            ),
            activity="lmip",
            required_model_components=["land"],
            additional_allowed_model_components=[],
            branch_information=None,
            parent_activity=None,
            parent_experiment=None,
            parent_mip_era=None,
            min_ensemble_size=1,
            tier=1,
        ),
        CMIP7Experiment(
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            min_number_yrs_per_sim=float(
                year(end_timestamp) - year(start_timestamp) + 1
            ),
            tier=1,
        ),
    )

    return holder


def add_pmip(holder: Holder) -> Holder:
    holder = holder.add(
        UniverseExperiment(
            drs_name="abrupt-127k",
            description=(
                "Simulation to examine the response to orbital and greenhouse gas concentration changes associated "
                "with the last interglacial (127 000 years before present)."
            ),
            activity="pmip",
            **AOGCM,
            **FROM_PICONTROL,
            start_timestamp=None,
            end_timestamp=None,
            min_number_yrs_per_sim=100.0,
            min_ensemble_size=1,
            tier=1,
        ),
        CMIP7Experiment(min_number_yrs_per_sim=100.0, parent_mip_era="cmip7", tier=1),
    )

    return holder


# Emissions used to define the AerChemMIP experiments
AQ_EMISSIONS = (
    "anthropogenic non-CH4 tropospheric O3 precursor (NMVOCs, CO, NOx) and aerosol and aerosol precursor "
    "(BC, OC, NH3, SO2) emissions"
)
AER_EMISSIONS = (
    "anthropogenic aerosol and aerosol precursor (BC, OC, NH3, SO2) emissions"
)
O3_EMISSIONS = (
    "anthropogenic non-CH4 tropospheric O3 precursor (NMVOCs, CO, NOx) emissions"
)
CH4 = "methane concentrations or emissions (as appropriate for the model)"
DUST_HISTORICAL = (
    "dust follows the historical dust emission dataset of Leung et al. (2025), which captures the observed "
    "increase in dust since pre-industrial times"
)
DUST_FUTURE = (
    "dust emissions follow the future extension of the Leung et al. (2025) dataset (a linear increase on the "
    "present-day pattern of sources)"
)


def add_piclim(holder: Holder) -> Holder:
    def present_day_description(
        quantifies: str, forcing_diff: str, extra: str = ""
    ) -> str:
        return (
            f"In combination with `piClim-control`, quantifies present-day {quantifies} effective radiative forcing "
            f"(ERF). Same as `piClim-control`, except {forcing_diff} use present-day values (typically the last year "
            "of the `historical` simulation within the same CMIP era e.g. 2014 values for CMIP6, 2021 values for "
            f"CMIP7).{extra}"
        )

    def doubled_description(natural_emissions: str, forcing_diff: str) -> str:
        return (
            f"In combination with `piClim-control`, quantifies the radiative effect of natural {natural_emissions} "
            "emissions, to estimate the strength of the associated climate feedback. Same as `piClim-control`, "
            f"except {forcing_diff} doubled."
        )

    def co2_description(quantifies: str, factor: str) -> str:
        return (
            f"In combination with `piClim-control`, quantifies {quantifies} effective radiative forcing (ERF). Same as "
            f"`piClim-control`, except atmospheric carbon dioxide concentrations are set to {factor} `piControl` "
            "levels."
        )

    def co2_single_component_description(component: str, other: str) -> str:
        return (
            # What this is for?
            "Same as `piClim-control`, except atmospheric carbon dioxide concentrations are set to four times "
            f"`piControl` levels, but only for the {component} component of the model. For any other model "
            f"component that directly uses CO2 concentration, including {other}, the CO2 concentration should be "
            "set to the value used in `piClim-control`."
        )

    hist_end_year = year(holder.get("historical").cmip7.end_timestamp)
    for drs_name, description, activity, components, tier in (
        (
            "piClim-control",
            (
                "Baseline for effective radiative forcing (ERF) calculations. `piControl` with prescribed sea-surface "
                "temperatures and sea-ice concentrations from a climatology of the model's `piControl` simulation."
            ),
            "cmip",
            AGCM,
            1,
        ),
        (
            "piClim-anthro",
            present_day_description(
                "total anthropogenic",
                "all anthropogenic forcings",
            ),
            "cmip",
            AGCM,
            1,
        ),
        (
            "piClim-ghg",
            present_day_description(
                "total well-mixed (non-ozone) greenhouse gas",
                "well-mixed (non-ozone) greenhouse gas concentrations",
            ),
            "rfmip",
            AGCM,
            1,
        ),
        (
            "piClim-4xCO2",
            co2_description(
                "a quadrupling of atmospheric carbon dioxide's (4xCO2's)", "four times"
            ),
            "cmip",
            AGCM,
            1,
        ),
        (
            "piClim-4xCO2-bgc",
            co2_single_component_description("biogeochemical", "radiation"),
            "rfmip",
            AGCM,
            3,
        ),
        (
            "piClim-4xCO2-rad",
            co2_single_component_description(
                "radiation", "the biogeochemical component"
            ),
            "rfmip",
            AGCM,
            3,
        ),
        (
            "piClim-2xCO2",
            co2_description(
                "a doubling of atmospheric carbon dioxide's (2xCO2's)", "two times"
            ),
            "rfmip",
            AGCM,
            3,
        ),
        (
            "piClim-0p5xCO2",
            co2_description(
                "a halving of atmospheric carbon dioxide's (0.5xCO2's)", "half of"
            ),
            "rfmip",
            AGCM,
            3,
        ),
        (
            "piClim-CH4",
            present_day_description(
                "methane",
                "methane concentrations or emissions (as appropriate for the model)",
            ),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piClim-N2O",
            present_day_description(
                "nitrous oxide",
                "nitrous oxide concentrations or emissions (as appropriate for the model)",
            ),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piClim-NOx",
            present_day_description(
                "nitrous oxide (NOx)",
                "nitrous oxide (NOx) emissions",
            ),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piClim-ODS",
            present_day_description(
                "ozone-depleting substances'",
                "ozone-depleting substances concentrations",
            ),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piClim-SO2",
            present_day_description(
                "sulfur (dioxide)",
                "sulfur emissions",
            ),
            "aerchemmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-aer",
            present_day_description(
                "aerosol",
                "anthropogenic aerosol emissions",
            ),
            "rfmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-lu",
            present_day_description(
                "land-use change",
                "land states",
            ),
            "rfmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-p4K",
            (
                "Baseline for effective radiative forcing (ERF) calculations with a warmer background state. Same as "
                "`piClim-control`, except sea surface temperatures are increased by 4K in ice-free regions (sea ice "
                "and SSTs in grid boxes containing sea ice remain the same as in the `piClim-control` experiment)."
            ),
            "aerchemmip",
            AGCM,
            1,
        ),
        (
            "piClim-p4K-4xCO2",
            (
                "In combination with `piClim-p4K`, `piClim-control` and `piClim-4xCO2`, this experiment can be used to "
                "evaluate the sensitivity of 4xCO2 radiative forcing to a warmer background state. Same as "
                "`piClim-p4K`, except atmospheric carbon dioxide concentrations are set to four times `piControl` "
                "levels."
            ),
            "rfmip",
            AGCM,
            3,
        ),
        (
            "piClim-p4K-aer",
            (
                "In combination with `piClim-p4K`, `piClim-control` and `piClim-aer`, this experiment can be used to "
                "evaluate the sensitivity of aerosol radiative forcing to a warmer background state. Same as "
                "`piClim-control`, except anthropogenic aerosol emissions use present-day values (typically the last "
                "year of the `historical` simulation within the same CMIP era e.g. 2014 values for CMIP6, 2021 values "
                "for CMIP7)."
            ),
            "rfmip",
            AGCM,
            3,
        ),
        (
            "piClim-AQ",
            present_day_description(
                "non-CH4 tropospheric ozone and aerosol",
                AQ_EMISSIONS,
            ),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piClim-BC",
            present_day_description(
                "black carbon (BC) aerosol",
                "anthropogenic BC emissions",
                " All other aerosol precursor emissions remain at 1850 values.",
            ),
            "aerchemmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-OC",
            present_day_description(
                "organic carbon (OC) aerosol",
                "anthropogenic OC emissions",
                " All other aerosol precursor emissions remain at 1850 values.",
            ),
            "aerchemmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-NH3",
            present_day_description(
                "ammonia (NH3)",
                "anthropogenic NH3 emissions",
                " All other aerosol precursor emissions remain at 1850 values.",
            ),
            "aerchemmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-O3",
            present_day_description(
                "tropospheric ozone",
                O3_EMISSIONS,
                (
                    " Methane uses present-day values in the chemistry scheme only (to capture CH4-driven O3 "
                    "production) and remains at 1850 values in the radiation scheme."
                ),
            ),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piClim-2xdust",
            doubled_description("mineral dust", "mineral dust emissions are"),
            "aerchemmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-2xss",
            doubled_description("sea salt", "sea salt emissions are"),
            "aerchemmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-2xfire",
            doubled_description(
                "fire", "fire emissions of all species (e.g. NOx, BC, OC, CO, VOCs) are"
            ),
            "aerchemmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-2xBVOC",
            doubled_description(
                "biogenic volatile organic compound (BVOC)", "BVOC emissions are"
            ),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piClim-2xWet",
            doubled_description("wetland methane (CH4)", "wetland CH4 emissions are"),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piClim-2xPOApDMS",
            doubled_description(
                "primary marine organic aerosol (POA) and dimethyl sulphide (DMS)",
                "emissions of primary marine organic compounds and of DMS are both",
            ),
            "aerchemmip",
            AGCM_AER,
            1,
        ),
        (
            "piClim-2xflash",
            (
                f"{doubled_description('lightning', 'the lightning flash rate is')} Unlike CMIP6 `piClim-2xNOx`, "
                "which doubled NOx produced per flash, this also affects natural fire ignitions in models with "
                "interactive fire."
            ),
            "aerchemmip",
            AGCM_AER_CHEM,
            1,
        ),
    ):
        # The `pdClim-control` branching advice (see `add_aerchemmip_pdclim`) mirrors this
        if drs_name == "piClim-control":
            branch_information = (
                "Branch from `piControl` at a time of your choosing. Given that you are using a climatology from your "
                "own model as boundary conditions, we recommend branching from the mid-point of the period over "
                "which you calculated the climatology (but this recommendation may not be appropriate for all models, "
                "so ultimately it is up to you to decide what introduces the smallest 'shock'/'jump' at the branch "
                "time)."
            )
        else:
            branch_information = (
                "Use the same branch point as you used for `piClim-control`"
            )

        holder = holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=description,
                activity=activity,
                **components,
                min_ensemble_size=1,
                tier=tier,
                parent_activity="cmip",
                parent_experiment="picontrol",
                # parent_mip_era=,
                start_timestamp=None,
                end_timestamp=None,
                min_number_yrs_per_sim=30.0,
            ),
            CMIP7Experiment(
                tier=tier,
                description=re.sub(
                    # Non-greedy so that any later brackets in the description are left alone
                    r"\(typically[^)]*\)",
                    f"({hist_end_year} values for CMIP7)",
                    description,
                ),
                branch_information=branch_information,
                # parent_activity="cmip",
                # parent_experiment="picontrol",
                parent_mip_era="cmip7",
                # start_timestamp=None,
                # end_timestamp=None,
                # min_number_yrs_per_sim=30.0,
                # https://github.com/WCRP-CMIP/CMIP7-CVs/issues/382
                min_ensemble_size=1,
            ),
        )

    for drs_name, description, future_experiment_cmip7, tier in (
        (
            "piClim-histaer",
            (
                "In combination with `piClim-control`, quantifies transient aerosol effective radiative forcing (ERF) "
                "over the historical period and a future experiment. This can be compared with `piClim-aer` which "
                "provides a more precise quantification of present-day aerosol ERF."
            ),
            "the `scen7-m` or `esm-scen7-m` experiment (whichever is relevant to your model setup)",
            1,
        ),
        (
            "piClim-histall",
            (
                "In combination with `piClim-control`, quantifies transient effective radiative forcing (ERF) over the "
                "historical period and a future experiment. This complements the `piClim-*` experiments which provide "
                "a more precise quantification of present-day ERF for various forcing components."
            ),
            "the `scen7-m` or `esm-scen7-m` experiment (whichever is relevant to your model setup)",
            1,
        ),
        (
            "piClim-histghg",
            (
                "In combination with `piClim-control`, quantifies transient well-mixed (non-ozone) greenhouse gas "
                "effective radiative forcing (ERF) due to changes in concentrations of these gases (not emissions) "
                "over the historical period and a future experiment. This complements the `piClim-*` experiments which "
                "provide a more precise quantification of present-day ERF for various greenhouse gas components."
            ),
            "the `scen7-m` experiment",
            2,
        ),
        (
            "piClim-histnat",
            (
                "In combination with `piClim-control`, quantifies transient natural effective radiative forcing (ERF) "
                "over the historical period and a future experiment. "
            ),
            "the `scen7-m` experiment",
            2,
        ),
    ):
        holder = holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=description,
                activity="rfmip",
                **AGCM,
                branch_information=None,
                start_timestamp="1850-01-01",
                min_ensemble_size=1,
                tier=tier,
            ),
            CMIP7Experiment(
                description=description.replace(
                    "a future experiment", future_experiment_cmip7
                ),
                start_timestamp="1850-01-01",
                end_timestamp="2100-12-31",
                min_number_yrs_per_sim=251.0,
                parent_activity="cmip",
                parent_experiment="picontrol",
                parent_mip_era="cmip7",
                tier=tier,
            ),
        )

    return holder


def add_scenariomip(holder: Holder) -> Holder:
    # In CMIP7, the tier depends on whether you are running
    # emissions- or concentration-driven.
    # We can't express this so everything gets the highest tier
    # (i.e. tier 1, see the ScenarioMIP activity description).
    # Similarly, extensions are tier 1 up to 2150 and tier 2 beyond that,
    # which we express via min_number_yrs_per_sim instead.
    for acronym, description_base in (
        (
            "vl",
            (
                "CMIP7 ScenarioMIP Very Low emission scenario - The Very Low emission scenario is designed to keep the "
                "temperature level as low as plausible given feasibility constraints. This scenario is thus relevant "
                "for the low end of the Paris range (staying as close as plausible to 1.5C at the time of peak warming "
                "and limiting warming to 1.5C by the end of the century)."
            ),
        ),
        (
            "ln",
            (
                "CMIP7 ScenarioMIP Low-to-Negative emission scenario - A scenario with a higher overshoot of the 1.5C "
                "goal, followed by stringent climate policies resulting in net-negative greenhouse gas emissions to "
                "return to lower warming levels, thus supporting research into the reversibility of climate outcomes "
                "and their impacts."
            ),
        ),
        (
            "l",
            (
                "CMIP7 ScenarioMIP Low emission scenario - The Low emission scenario is designed to be consistent with "
                "the pursuit of holding warming to a level likely below 2C, without returning to 1.5C before the end "
                "of the century. "
            ),
        ),
        (
            "ml",
            (
                "CMIP7 ScenarioMIP Medium-to-Low emission scenario - A scenario exploring a delayed increase in "
                "mitigation efforts, short of the Paris temperature goal but achieving net-zero CO2 emissions by the "
                "end of the century."
            ),
        ),
        (
            "m",
            (
                "CMIP7 ScenarioMIP Medium emission scenario - A middle scenario exploring consequences of extending "
                "current policies and trends into the future."
            ),
        ),
        (
            "hl",
            (
                "CMIP7 ScenarioMIP High-to-Low emission scenario - A scenario that follows approximately the same "
                "emissions pathway as the High, but changes course in the second half of the century, applying strong "
                "mitigation measures to reach net zero CO2 emissions by 2100."
            ),
        ),
        (
            "h",
            (
                "CMIP7 ScenarioMIP High emission scenario - A scenario with emissions as high as judged to be "
                "plausible, based on assuming developments that include a rollback of current mitigation policies. "
                "This scenario is expected to result in forcings below SSP5-8.5."
            ),
        ),
    ):
        drs_name = f"scen7-{acronym}"
        scenario = UniverseExperiment(
            drs_name=drs_name,
            description=scenario_description(description_base, drs_name),
            activity="scenariomip",
            **AOGCM,
            branch_information="Branch from `historical` at 2022-01-01.",
            parent_activity="cmip",
            parent_experiment="historical",
            parent_mip_era="cmip7",
            start_timestamp="2022-01-01",
            end_timestamp="2100-12-31",
            min_number_yrs_per_sim=79.0,
            min_ensemble_size=1,
            tier=1,
        )
        scenario_esm = esm_variant(scenario)
        for universe in (
            scenario,
            scenario_extension(scenario),
            scenario_esm,
            scenario_extension(scenario_esm),
        ):
            holder = add_scenario(holder, universe)

    return holder


def add_polmip(holder: Holder) -> Holder:
    for (
        drs_name,
        description_base,
        branch_year,
        tier_concentration_driven,
        tier_emissions_driven,
        has_extension,
    ) in (
        (
            "vl-cf",
            (
                "Counterfactual emissions pathway that is as physically consistent as possible, while aiming for "
                "global surface air temperature to peak at 1.5C and stabilise or slowly decline."
            ),
            2016,
            2,
            1,
            True,
        ),
        (
            "SSP2-com-CMIP7",
            (
                "SSP2-com-CMIP7 is a global emissions pathway developed within the SSP2 socioeconomic framework, "
                "building on the original CGEM-based SSP2-com scenario. "
                "The CMIP7 update harmonises emissions with the historical inventories used for CMIP7. "
                "National and regional emissions trajectories "
                "are constructed to align with 2030 and 2035 NDC targets and longer-term net-zero commitments, "
                "while maintaining consistency with global NDC benchmarks and global net-zero emissions objectives. "
                "Sectoral emissions are provided for 17 CGEM regions."
            ),
            2022,
            1,
            1,
            True,
        ),
    ):
        scenario = UniverseExperiment(
            drs_name=drs_name,
            description=scenario_description(description_base, drs_name),
            activity="polmip",
            **AOGCM,
            branch_information=f"Branch from `historical` at {branch_year}-01-01.",
            parent_activity="cmip",
            parent_experiment="historical",
            parent_mip_era="cmip7",
            start_timestamp=f"{branch_year}-01-01",
            end_timestamp="2100-12-31",
            min_number_yrs_per_sim=float(2100 - branch_year + 1),
            min_ensemble_size=1,
            tier=tier_concentration_driven,
        )
        scenario_esm = esm_variant(scenario, tier=tier_emissions_driven)
        universes = [scenario, scenario_esm]
        if has_extension:
            universes.extend(
                [
                    scenario_extension(
                        scenario,
                        min_number_yrs_per_sim=100.0,
                        tier=tier_concentration_driven,
                    ),
                    scenario_extension(scenario_esm, min_number_yrs_per_sim=100.0),
                ]
            )

        for universe in universes:
            holder = add_scenario(holder, universe)

    return holder


def add_firemip(holder: Holder) -> Holder:
    # # Requested not to have lists, see https://github.com/WCRP-CMIP/WCRP-universe/pull/399#discussion_r4203053542
    # aerosol_fire_emissions = ["BC", "OC", "SO2", "CO", "NOx"]
    # full_fire_emissions = [*aerosol_fire_emissions, "CO2", "CH4", "N2O"]
    hist = holder.get("historical")
    scen7_h = holder.get("scen7-h")

    for (
        drs_name,
        description,
        branch_information,
        start_timestamp,
        end_timestamp,
        parent_activity,
        parent_experiment,
        tier,
    ) in (
        (
            "hist-nofire",
            (
                "Historical coupled simulations with fires set to zero. In models that use prescribed fire emissions "
                "(known as open biomass burning emissions in the forcings), both burned area in the model code and "
                "prescribed fire emissions in the forcing dataset should be set to zero. In models with interactive "
                "fire modules, set burned area to zero so that fire emissions are therefore diagnosed as zero. We "
                "encourage modeling groups to perform `piControl-nofire` to generate the initial state."
            ),
            "Branch from `piControl-nofire` or (as a fallback) `piControl` at a time of your choosing",
            hist.cmip7.start_timestamp,
            hist.cmip7.end_timestamp,
            None,  # Multiple options, which is not supported
            None,  # Multiple options, which is not supported
            1,
        ),
        (
            "piControl-nofire",
            (
                "Pre-industrial control simulation with no fire emissions. In models that use prescribed fire "
                "emissions (known as open biomass burning emissions in the forcings), both burned area in the model "
                "code and prescribed fire aerosol emissions in the forcing dataset should be set to zero. In models "
                "with interactive fire modules, set burned area to zero so that fire emissions are therefore diagnosed "
                "as zero."
            ),
            "Branch from `piControl-spinup` at a time of your choosing",
            None,
            None,
            "cmip",
            "picontrol-spinup",
            2,
        ),
        (
            "hist-nofireaer",
            (
                "Historical coupled simulations with fire aerosol emissions set to zero. In models that use prescribed "
                "fire emissions (known as open biomass burning emissions in the forcings), prescribed fire aerosol "
                "emissions in the forcing dataset should be set to zero."
            ),
            "Branch from `historical` no later than 1920",
            None,  # undefined so not written
            hist.cmip7.end_timestamp,
            "cmip",
            "historical",
            2,
        ),
        (
            "scen7-h-ca2010fire",
            (
                "The same as `scen7-h`, but with burned area and fire emissions fixed at their 2001-2020 averages. "
                "Burned area should be prescribed as an input field, using each model's own 2001-2020 average derived "
                "from its historical simulations. For models without interactive fire emission modules, all fire "
                "emissions (known as open biomass burning emissions in the forcings) should be replaced with the "
                "corresponding 2001-2020 average."
            ),
            scen7_h.universe.branch_information,
            scen7_h.cmip7.start_timestamp,
            "2060-12-31",
            scen7_h.universe.parent_activity,
            scen7_h.universe.parent_experiment,
            2,
        ),
        (
            "scen7-h-ca2010fireaer",
            (
                "The same as `scen7-h`, but with fire aerosol emissions fixed at their 2001-2020 averages. This does "
                "not apply to models that have interactive fire-emissions."
            ),
            scen7_h.universe.branch_information,
            scen7_h.cmip7.start_timestamp,
            "2060-12-31",
            scen7_h.universe.parent_activity,
            scen7_h.universe.parent_experiment,
            2,
        ),
    ):
        if start_timestamp is None or end_timestamp is None:
            min_number_yrs_per_sim = None
        else:
            min_number_yrs_per_sim = float(
                year(end_timestamp) - year(start_timestamp) + 1
            )

        cmip7 = CMIP7Experiment(
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            min_number_yrs_per_sim=min_number_yrs_per_sim,
            parent_mip_era="cmip7" if parent_activity else None,
            tier=tier,
        )
        universe = UniverseExperiment(
            drs_name=drs_name,
            description=description,
            activity="firemip",
            **AOGCM,
            branch_information=branch_information,
            parent_activity=parent_activity,
            parent_experiment=parent_experiment,
            start_timestamp=start_timestamp,
            min_ensemble_size=3,
            tier=tier,
        )
        universe_esm = esm_variant(
            universe,
            description=(
                f"{description} Here run with prescribed carbon dioxide emissions, rather than prescribed carbon "
                "dioxide concentrations (for the equivalent prescribed carbon dioxide concentrations experiment, see "
                f"`{drs_name}`)."
            ),
        )
        holder = holder.add(universe, cmip7).add(universe_esm, cmip7)

    return holder


def add_aerchemmip(holder: Holder) -> Holder:
    aq_description_template = (
        "Used to diagnose climate and air quality responses to the regionally heterogeneous evolution of anthropogenic "
        "non-CH4 SLCF emissions. Anthropogenic non-CH4 tropospheric O3 precursor emissions (NMVOCs, CO, NOx), "
        "aerosols, and aerosol precursor emissions (BC, OC, NH3, SO2) {focus_forcings_evolution}. All other forcings "
        "evolve as in `{other_forcings_experiment}`. Requires interactive chemistry. Models without interactive "
        "chemistry should run `{pair_experiment}` instead."
    )
    aq_components = dict(
        required_model_components=["aogcm", "aer", "chem"],
        additional_allowed_model_components=["bgc"],
    )
    aer_description_template = (
        "Used to diagnose climate responses to the regionally heterogeneous evolution of anthropogenic aerosol "
        "emissions. Anthropogenic aerosols and aerosol precursor emissions (BC, OC, NH3, SO2) "
        "{focus_forcings_evolution}. All other forcings evolve as in `{other_forcings_experiment}`. Intended for "
        "models without interactive chemistry. Models with interactive chemistry should run `{pair_experiment}` "
        "instead."
    )
    aer_components = dict(
        required_model_components=["aogcm", "aer"],
        additional_allowed_model_components=["bgc", "chem"],
    )

    hist_universe_fields = pick(
        holder.get("historical").universe,
        "branch_information",
        "parent_activity",
        "parent_experiment",
        "start_timestamp",
    )
    for drs_name, pair_drs_name, description_template, components, note in (
        (
            "hist-piAQ",
            "hist-piAer",
            aq_description_template,
            aq_components,
            "(Renamed from `hist-piNTCF` in AerChemMIP phase 1.)",
        ),
        (
            "hist-piAer",
            "hist-piAQ",
            aer_description_template,
            aer_components,
            "(Identical to `hist-piAer` in AerChemMIP phase 1.)",
        ),
    ):
        description = description_template.format(
            focus_forcings_evolution="evolve as in `piControl`",
            other_forcings_experiment="historical",
            pair_experiment=pair_drs_name,
        )
        holder = holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=f"{description} {note}",
                activity="aerchemmip",
                **components,
                **hist_universe_fields,
                min_ensemble_size=1,
                tier=1,
            ),
            CMIP7Experiment(
                start_timestamp=hist_universe_fields["start_timestamp"],
                **pick(
                    holder.get("historical").cmip7,
                    "end_timestamp",
                    "min_number_yrs_per_sim",
                ),
                # https://github.com/WCRP-CMIP/CMIP7-CVs/issues/382
                min_ensemble_size=1,
                parent_mip_era="cmip7",
                tier=1,
            ),
        )

    hist_end_year = year(holder.get("historical").cmip7.end_timestamp)
    for base_experiment, focus_forcings_evolution in (
        # vl gets replaced with h stuff
        ("scen7-vl", "evolve as in `scen7-h`"),
        # h gets replaced with present-day stuff
        ("scen7-h", f"are held constant at present-day ({hist_end_year}) levels"),
    ):
        base = holder.get(base_experiment).universe
        for suffix, pair_suffix, description_template, components in (
            ("-AQ", "-Aer", aq_description_template, aq_components),
            ("-Aer", "-AQ", aer_description_template, aer_components),
        ):
            universe = UniverseExperiment(
                drs_name=f"{base.drs_name}{suffix}",
                description=description_template.format(
                    focus_forcings_evolution=focus_forcings_evolution,
                    other_forcings_experiment=base.drs_name,
                    pair_experiment=f"{base.drs_name}{pair_suffix}",
                ),
                activity="aerchemmip",
                **components,
                **pick(
                    base,
                    "branch_information",
                    "start_timestamp",
                    "end_timestamp",
                    "min_number_yrs_per_sim",
                    "parent_activity",
                    "parent_experiment",
                    "parent_mip_era",
                ),
                # https://github.com/WCRP-CMIP/CMIP7-CVs/issues/382
                min_ensemble_size=1,
                tier=1,
            )
            cmip7 = CMIP7Experiment(
                **pick(
                    universe,
                    "start_timestamp",
                    "end_timestamp",
                    "min_number_yrs_per_sim",
                ),
                parent_mip_era="cmip7",
                tier=1,
            )
            universe_esm = esm_variant(
                universe,
                description=esm_backticks(universe.description),
                # Unlike the other emissions-driven experiments,
                # bgc is not required (as in the existing CVs)
                **components,
            )
            holder = holder.add(universe, cmip7).add(universe_esm, cmip7)

    return holder


def add_aerchemmip_historical(holder: Holder) -> Holder:
    """Add the AerChemMIP historical experiments (coupled and with prescribed SSTs)"""
    historical = holder.get("historical")
    historical_cmip7_fields = pick(
        historical.cmip7, "start_timestamp", "end_timestamp", "min_number_yrs_per_sim"
    )

    # Coupled experiments
    for drs_name, quantifies, forcing_diff, extra, components, has_esm_variant in (
        (
            "hist-Dust",
            "the climate response to historical changes in desert dust",
            DUST_HISTORICAL,
            "",
            AOGCM_AER,
            # `esm-hist-Dust` was not registered.
            # It is added so that `esm-scen7-vl-Dust` has an emissions-driven parent
            # (as for FireMIP's `hist-noFire`/`esm-hist-noFire`),
            # as agreed with the AerChemMIP co-chairs in
            # https://github.com/WCRP-CMIP/WCRP-universe/pull/459#issuecomment-6869503458.
            True,
        ),
        (
            "hist-piFire",
            "the climate and air quality response to fire emissions",
            "short-lived climate forcer emissions from fires are held at 1850 values",
            (
                " Models with interactive fire should prescribe monthly fire emissions from multiple decades of "
                "`piControl` (not a repeating climatology)."
            ),
            AOGCM_AER_CHEM,
            False,
        ),
        (
            "hist-piCH4",
            "the net effect of methane changes on atmospheric composition and climate",
            f"{CH4} are held at 1850 values",
            "",
            AOGCM_AER_CHEM,
            False,
        ),
        (
            "hist-piO3",
            "the climate response to tropospheric ozone changes from all precursors (CH4, NMVOCs, CO, NOx)",
            (
                f"{O3_EMISSIONS} are held at 1850 values, and methane is held at 1850 values in the chemistry scheme "
                "only (it evolves as in `historical` in the radiation scheme)"
            ),
            "",
            AOGCM_AER_CHEM,
            False,
        ),
    ):
        universe = UniverseExperiment(
            drs_name=drs_name,
            description=(
                f"In combination with `historical`, quantifies {quantifies}. Same as `historical`, except "
                f"{forcing_diff}.{extra}"
            ),
            activity="aerchemmip",
            **components,
            **pick(
                historical.universe,
                "branch_information",
                "parent_activity",
                "parent_experiment",
                "start_timestamp",
            ),
            min_ensemble_size=3,
            tier=2,
        )
        cmip7 = CMIP7Experiment(
            **historical_cmip7_fields,
            min_ensemble_size=3,
            parent_mip_era="cmip7",
            tier=2,
        )
        holder = holder.add(universe, cmip7)
        if has_esm_variant:
            holder = holder.add(
                esm_variant(
                    universe,
                    description=esm_backticks(universe.description),
                    # As for the other AerChemMIP experiments, bgc is not required
                    **components,
                ),
                cmip7,
            )

    # Prescribed SST experiments
    histsst = UniverseExperiment(
        drs_name="histSST",
        description=(
            "Reference for the `histSST-*` experiments. Atmosphere-only historical simulation with all forcings as "
            "in `historical`, and time-varying sea-surface temperatures and sea ice prescribed from the model's own "
            "`historical` simulation."
        ),
        activity="aerchemmip",
        **AGCM_AER,
        **FROM_PICONTROL,
        start_timestamp=historical.universe.start_timestamp,
        min_ensemble_size=1,
        tier=1,
    )
    histsst_cmip7 = CMIP7Experiment(
        **historical_cmip7_fields,
        min_ensemble_size=1,
        parent_mip_era="cmip7",
        tier=1,
    )
    holder = holder.add(histsst, histsst_cmip7)

    for suffix, quantifies, forcing_diff, extra, components, tier in (
        (
            "piAQ",
            (
                "the transient effective radiative forcing (ERF), composition and air quality changes from "
                "anthropogenic non-CH4 short-lived climate forcer emissions"
            ),
            f"{AQ_EMISSIONS} are held at 1850 values",
            "",
            AGCM_AER_CHEM,
            1,
        ),
        (
            "piAer",
            "the transient aerosol effective radiative forcing (ERF)",
            f"{AER_EMISSIONS} are held at 1850 values",
            "",
            AGCM_AER,
            1,
        ),
        (
            "Dust",
            "the transient effective radiative forcing (ERF) from historical changes in desert dust",
            DUST_HISTORICAL,
            "",
            AGCM_AER,
            2,
        ),
        (
            "piFire",
            (
                "the transient effective radiative forcing (ERF), composition and air quality changes from fire "
                "emissions"
            ),
            "short-lived climate forcer emissions from fires are held at 1850 values",
            (
                " Models with interactive fire should prescribe monthly fire emissions from multiple decades of "
                "`piControl` (not a repeating climatology)."
            ),
            AGCM_AER_CHEM,
            2,
        ),
        (
            "piCH4",
            "the transient methane effective radiative forcing (ERF) and composition changes",
            f"{CH4} are held at 1850 values",
            "",
            AGCM_AER_CHEM,
            2,
        ),
        (
            "piO3",
            "the transient tropospheric ozone effective radiative forcing (ERF)",
            (
                f"{O3_EMISSIONS} are held at 1850 values, and methane is held at 1850 values in the chemistry scheme "
                "only (it evolves as in `histSST` in the radiation scheme)"
            ),
            "",
            AGCM_AER_CHEM,
            2,
        ),
        (
            "piNOx",
            "the transient effective radiative forcing (ERF) and composition changes from anthropogenic NOx",
            "anthropogenic NOx emissions are held at 1850 values",
            "",
            AGCM_AER_CHEM,
            3,
        ),
    ):
        coupled_drs_name = f"hist-{suffix}"
        if coupled_drs_name.lower() in holder.experiments:
            extra = f"{extra} Atmosphere-only counterpart of `{coupled_drs_name}`."

        holder = holder.add(
            dataclasses.replace(
                histsst,
                drs_name=f"histSST-{suffix}",
                description=(
                    f"In combination with `histSST`, quantifies {quantifies} over the historical period. Same as "
                    f"`histSST`, except {forcing_diff}.{extra}"
                ),
                **components,
                tier=tier,
            ),
            dataclasses.replace(histsst_cmip7, tier=tier),
        )

    return holder


def add_aerchemmip_pdclim(holder: Holder) -> Holder:
    """Add the AerChemMIP present-day climatology (pdClim) experiments"""
    hist_end_year = year(holder.get("historical").cmip7.end_timestamp)
    climatology_start_year = hist_end_year - 30 + 1

    def add_pdclim(
        holder: Holder,
        drs_name: str,
        description: str,
        branch_information: str,
        components: dict[str, list[str]],
        tier: int,
    ) -> Holder:
        # Split between the universe and the project as for the piClim experiments
        return holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=description,
                activity="aerchemmip",
                **components,
                start_timestamp=None,
                end_timestamp=None,
                min_number_yrs_per_sim=30.0,
                min_ensemble_size=1,
                tier=tier,
            ),
            CMIP7Experiment(
                branch_information=branch_information,
                min_ensemble_size=1,
                # No fixed parent: either `historical` or `esm-hist` (see the branch information)
                parent_activity=None,
                parent_experiment=None,
                parent_mip_era=None,
                tier=tier,
            ),
        )

    holder = add_pdclim(
        holder,
        "pdClim-control",
        (
            "Baseline for effective radiative forcing (ERF) calculations relative to a present-day base state. "
            f"Atmosphere-only experiment with all forcings at present-day ({hist_end_year}) values, and sea-surface "
            "temperatures and sea-ice concentrations prescribed from a climatology of the last 30 years "
            f"({climatology_start_year}-{hist_end_year}) of the model's own `historical` (or `esm-hist`) simulation."
        ),
        # Mirrors the `piClim-control` advice (see `add_piclim`)
        (
            "Branch from `historical` (or `esm-hist`) at a time of your choosing. Given that you are using a "
            "climatology from your own model as boundary conditions, we recommend branching from within the period "
            f"over which you calculated the climatology ({climatology_start_year}-{hist_end_year})."
        ),
        AGCM_AER,
        2,
    )

    for suffix, quantifies, forcing_diff, extra, components, tier in (
        (
            "AQ",
            "non-CH4 tropospheric ozone and aerosol",
            AQ_EMISSIONS,
            "",
            AGCM_AER_CHEM,
            3,
        ),
        ("aer", "aerosol", AER_EMISSIONS, "", AGCM_AER, 3),
        (
            "BC",
            "black carbon (BC) aerosol",
            "anthropogenic BC emissions",
            f" All other emissions remain at {hist_end_year} values.",
            AGCM_AER,
            3,
        ),
        (
            "O3",
            "tropospheric ozone",
            O3_EMISSIONS,
            (
                " Methane uses 1850 values in the chemistry scheme only and remains at "
                f"{hist_end_year} values in the radiation scheme."
            ),
            AGCM_AER_CHEM,
            3,
        ),
        (
            "H2",
            "hydrogen (H2)",
            "the effects of H2 on CH4 and O3 chemistry",
            (
                " Requires models that include H2 emissions; the setup should be coordinated with the AerChemMIP2 "
                "co-chairs."
            ),
            AGCM_AER_CHEM,
            3,
        ),
        *(
            (
                suffix,
                f"anthropogenic {species}",
                f"anthropogenic {emissions} emissions",
                "",
                AGCM_AER_CHEM,
                tier,
            )
            for suffix, species, emissions, tier in (
                ("CO", "carbon monoxide (CO)", "CO", 2),
                ("NMVOC", "non-methane volatile organic compound (NMVOC)", "NMVOC", 2),
                ("C2H6", "ethane (C2H6)", "ethane (C2H6)", 3),
                ("C3H8", "propane (C3H8)", "propane (C3H8)", 3),
                ("C2H4", "ethene (C2H4)", "ethene (C2H4)", 3),
                ("C3H6", "propene (C3H6)", "propene (C3H6)", 3),
                ("C4H10", "butane (C4H10)", "butane (C4H10)", 3),
                ("alcohol", "alcohol", "alcohol", 3),
            )
        ),
    ):
        holder = add_pdclim(
            holder,
            f"pdClim-{suffix}",
            (
                f"In combination with `pdClim-control`, quantifies {quantifies} effective radiative forcing (ERF) "
                f"relative to a present-day base state. Same as `pdClim-control`, except {forcing_diff} use "
                f"pre-industrial (1850) values.{extra}"
            ),
            "Same as `pdClim-control`",
            components,
            tier,
        )

    return holder


def add_aerchemmip_scenarios(holder: Holder) -> Holder:
    """
    Add the AerChemMIP scenario experiments

    The coupled dust scenario and the experiments with prescribed SSTs,
    each alongside its emissions-driven equivalent.
    """
    hist_end_year = year(holder.get("historical").cmip7.end_timestamp)

    def add_with_esm_variant(holder: Holder, universe: UniverseExperiment) -> Holder:
        cmip7 = CMIP7Experiment(
            **pick(
                universe,
                "start_timestamp",
                "end_timestamp",
                "min_number_yrs_per_sim",
            ),
            parent_mip_era="cmip7",
            tier=universe.tier,
        )
        universe_esm = esm_variant(
            universe,
            description=esm_backticks(universe.description),
            # As for the other AerChemMIP experiments, bgc is not required
            required_model_components=universe.required_model_components,
            additional_allowed_model_components=universe.additional_allowed_model_components,
        )

        return holder.add(universe, cmip7).add(universe_esm, cmip7)

    scen7_vl = holder.get("scen7-vl").universe
    scenario_timing = pick(
        scen7_vl, "start_timestamp", "end_timestamp", "min_number_yrs_per_sim"
    )

    # Coupled dust scenario
    hist_dust = holder.get("hist-Dust").universe
    holder = add_with_esm_variant(
        holder,
        UniverseExperiment(
            drs_name="scen7-vl-Dust",
            description=(
                "In combination with `scen7-vl`, quantifies the climate and air quality response to a hypothetical "
                f"continued increase in desert dust. Same as `scen7-vl`, except {DUST_FUTURE}. Future continuation of "
                f"`{hist_dust.drs_name}`."
            ),
            activity="aerchemmip",
            **AOGCM_AER,
            branch_information=f"Branch from `{hist_dust.drs_name}` at {scen7_vl.start_timestamp}.",
            parent_activity=hist_dust.activity,
            parent_experiment=hist_dust.drs_name.lower(),
            parent_mip_era="cmip7",
            **scenario_timing,
            min_ensemble_size=3,
            tier=2,
        ),
    )

    # Prescribed SST experiments
    # (the AQ/Aer/Dust experiments are the atmosphere-only counterparts of coupled experiments)
    land_use_present_day = (
        f"land use is fixed at a present-day ({hist_end_year}) monthly climatology"
    )
    for (
        base_drs_name,
        sst_components,
        sst_extra,
        ar_world,
        ar_reference_suffix,
        ar_tier,
    ) in (
        (
            "scen7-h",
            AGCM_AER,
            "",
            " in a warmer world",
            "-SST-vlLU",
            3,
        ),
        (
            "scen7-vl",
            # Deliberately only requires agcm
            # (see the AerChemMIP model component conventions near the top of this file)
            AGCM,
            (
                " Also the reference for the afforestation/reforestation experiments, so BVOC, fire and dust "
                "emissions should be interactive where the model allows."
            ),
            "",
            "-SST",
            2,
        ),
    ):
        base = holder.get(base_drs_name).universe
        sst_drs_name = f"{base_drs_name}-SST"
        sst = UniverseExperiment(
            drs_name=sst_drs_name,
            description=(
                f"Reference for the `{sst_drs_name}-*` experiments and atmosphere-only counterpart of "
                f"`{base_drs_name}`. All forcings evolve as in `{base_drs_name}`, with time-evolving monthly "
                f"sea-surface temperatures and sea ice prescribed from the model's own `{base_drs_name}` simulation. "
                "Models with emissions that depend on the sea-surface state (e.g. DMS) should also prescribe these "
                f"from the same simulation.{sst_extra}"
            ),
            activity="aerchemmip",
            **sst_components,
            **pick(
                base,
                "branch_information",
                "start_timestamp",
                "end_timestamp",
                "min_number_yrs_per_sim",
                "parent_activity",
                "parent_experiment",
                "parent_mip_era",
            ),
            min_ensemble_size=1,
            tier=1,
        )
        holder = add_with_esm_variant(holder, sst)

        if base_drs_name == "scen7-h":
            # Held at present-day levels
            perturbations = (
                (
                    "AQ",
                    "future changes in anthropogenic non-CH4 short-lived climate forcer emissions",
                    f"{AQ_EMISSIONS} are held at present-day ({hist_end_year}) values",
                    AGCM_AER_CHEM,
                    1,
                ),
                (
                    "Aer",
                    "future changes in anthropogenic aerosols",
                    f"{AER_EMISSIONS} are held at present-day ({hist_end_year}) values",
                    AGCM_AER,
                    1,
                ),
            )
        else:
            # Follow the high scenario instead
            perturbations = (
                (
                    "AQ",
                    "a failure of air pollution mitigation",
                    f"{AQ_EMISSIONS} follow `scen7-h` instead of `scen7-vl`",
                    AGCM_AER_CHEM,
                    1,
                ),
                (
                    "Aer",
                    "a failure of aerosol mitigation",
                    f"{AER_EMISSIONS} follow `scen7-h` instead of `scen7-vl`",
                    AGCM_AER,
                    1,
                ),
                (
                    "Dust",
                    "a hypothetical continued increase in desert dust",
                    DUST_FUTURE,
                    AGCM_AER,
                    2,
                ),
                (
                    "CH4",
                    "a failure of methane mitigation",
                    f"{CH4} follow `scen7-h` instead of `scen7-vl`",
                    AGCM_AER_CHEM,
                    2,
                ),
                (
                    "O3",
                    "a failure of ozone precursor mitigation",
                    (
                        f"{O3_EMISSIONS} follow `scen7-h`, and methane follows `scen7-h` in the chemistry scheme "
                        "only (it follows `scen7-vl` in the radiation scheme)"
                    ),
                    AGCM_AER_CHEM,
                    3,
                ),
            )

        for suffix, quantifies, forcing_diff, components, tier in perturbations:
            extra = ""
            coupled_drs_name = f"{base_drs_name}-{suffix}"
            if coupled_drs_name.lower() in holder.experiments:
                extra = f" Atmosphere-only counterpart of `{coupled_drs_name}`."

            holder = add_with_esm_variant(
                holder,
                dataclasses.replace(
                    sst,
                    drs_name=f"{sst_drs_name}-{suffix}",
                    description=(
                        f"In combination with `{sst_drs_name}`, quantifies the effective radiative forcing (ERF) of "
                        f"{quantifies}. Same as `{sst_drs_name}`, except {forcing_diff}.{extra}"
                    ),
                    **components,
                    tier=tier,
                ),
            )

        # Afforestation/reforestation (A/R) experiments
        ar_reference = f"{base_drs_name}{ar_reference_suffix}"
        ar_start = f"Afforestation/reforestation (A/R) experiment{ar_world}. Same as `{sst_drs_name}`, except"
        ar_experiments = [
            (
                "pdLU-BFD",
                (
                    f"{ar_start} {land_use_present_day}. BVOC, fire and dust emissions are interactive, so they "
                    f"respond to climate but not to land-use change. Compare with `{ar_reference}` for the total "
                    "radiative effect of A/R. Requires interactive BVOC, fire and dust emissions."
                ),
                AGCM_AER,
            ),
            (
                "pdLU",
                (
                    f"{ar_start} {land_use_present_day}, and BVOC, fire and dust emissions are prescribed from "
                    f"`{ar_reference}`. Compare with `{ar_reference}` for the surface-albedo effect of A/R, and with "
                    f"`{sst_drs_name}-pdLU-BFD` for the effect via BVOC, fire and dust emissions."
                ),
                AGCM,
            ),
        ]
        if base_drs_name == "scen7-h":
            ar_experiments.insert(
                0,
                (
                    "vlLU",
                    (
                        f"{ar_start} land use follows `scen7-vl` (which includes A/R). BVOC, fire and dust emissions "
                        "are interactive where the model allows."
                    ),
                    AGCM,
                ),
            )

        for suffix, description, components in ar_experiments:
            holder = add_with_esm_variant(
                holder,
                dataclasses.replace(
                    sst,
                    drs_name=f"{sst_drs_name}-{suffix}",
                    description=description,
                    **components,
                    tier=ar_tier,
                ),
            )

    return holder


def add_geomip(holder: Holder) -> Holder:
    base_scenario = "scen7-ml"
    start_year = 2035
    holder = holder.add(
        UniverseExperiment(
            drs_name="G7-1p5K-SAI",
            description=(
                "Stablisation of global-mean temperature at 1.5C by increasing stratospheric sulfur forcing to "
                "whatever level is required to achieve stable temperatures. The simulation generally branches from a "
                "scenario simulation at some point in the future."
            ),
            activity="geomip",
            **AOGCM,
            min_ensemble_size=1,
            tier=1,
        ),
        CMIP7Experiment(
            description=(
                "Stablisation of global-mean temperature at 1.5C by increasing stratospheric sulfur forcing to "
                f"whatever level is required to achieve stable temperatures after following the `{base_scenario}` "
                f"scenario until {start_year}."
            ),
            branch_information=f"Branch from the `{base_scenario}` simulation at the start of {start_year}.",
            start_timestamp=f"{start_year}-01-01",
            end_timestamp=None,
            min_number_yrs_per_sim=50.0,
            min_ensemble_size=1,
            parent_activity=holder.get(base_scenario).universe.activity,
            parent_experiment=base_scenario,
            parent_mip_era="cmip7",
            tier=1,
        ),
    )

    return holder


def add_tipmip(holder: Holder) -> Holder:
    ramp_up = UniverseExperiment(
        drs_name="tip-esm-E-e",
        description="Ramp-up experiment with a constant warming rate of 2 degree C per century.",
        activity="tipmip",
        **ESM,
        min_ensemble_size=1,
        tier=1,
        branch_information="Branch from `esm-piControl` at a time of your choosing",
        parent_activity="cmip",
        parent_experiment="esm-picontrol",
        # parent_mip_era=,
        start_timestamp=None,
        end_timestamp=None,
    )
    ramp_up_cmip7 = CMIP7Experiment(
        parent_mip_era="cmip7", tier=1, min_number_yrs_per_sim=200.0
    )
    holder = holder.add(ramp_up, ramp_up_cmip7)

    universe_d = {}
    for drs_name, branch_warming in (
        ("tip-esm-E-ec", 1.5),
        ("tip-esm-E-ee", 2.0),
        ("tip-esm-E-eg", 3.0),
        ("tip-esm-E-ei", 4.0),
        ("tip-esm-E-ek", 5.0),
    ):
        description = (
            f"Zero CO2 emissions simulation starting at {branch_warming} degree C GWL."
        )
        universe_experiment = UniverseExperiment(
            drs_name=drs_name,
            description=description,
            activity=ramp_up.activity,
            **ESM,
            min_ensemble_size=1,
            tier=1,
            branch_information=(
                f"Branch from `{ramp_up.drs_name}` when you reach a global-warming level (GWL) of {branch_warming} degree C."
            ),
            parent_activity=ramp_up.activity,
            parent_experiment=ramp_up.drs_name.lower(),
            # parent_mip_era=,
            start_timestamp=None,
            end_timestamp=None,
        )
        universe_d[drs_name] = universe_experiment

        cmip7_experiment = CMIP7Experiment(
            tier=1,
            parent_mip_era="cmip7",
            min_number_yrs_per_sim=300.0,
            min_ensemble_size=1,
        )

        holder = holder.add(universe_experiment, cmip7_experiment)

    for drs_name, branch_from, min_number_yrs_per_sim in (
        ("tip-esm-E-ee50e", "tip-esm-E-ee", 100.0),
        ("tip-esm-E-ei50e", "tip-esm-E-ei", 200.0),
    ):
        description = (
            f"Ramp-down simulation with CO2 emissions that are the negative of those used in the ramp-up, "
            f"starting 50 years into `{branch_from}`."
        )
        universe_experiment = UniverseExperiment(
            drs_name=drs_name,
            description=description,
            activity=ramp_up.activity,
            **ESM,
            min_ensemble_size=1,
            tier=1,
            branch_information=(
                f"Branch from `{branch_from}` 50 years after `{branch_from}`'s start."
            ),
            parent_activity=universe_d[branch_from].activity,
            parent_experiment=universe_d[branch_from].drs_name.lower(),
            # parent_mip_era=,
            start_timestamp=None,
            end_timestamp=None,
        )
        universe_d[drs_name] = universe_experiment

        cmip7_experiment = CMIP7Experiment(
            tier=1,
            parent_mip_era="cmip7",
            min_number_yrs_per_sim=min_number_yrs_per_sim,
            min_ensemble_size=1,
        )

        holder = holder.add(universe_experiment, cmip7_experiment)

    for drs_name, branch_from, branch_warming, min_number_yrs_per_sim in (
        ("tip-esm-E-ei50ee", "tip-esm-E-ei50e", 2.0, 300.0),
    ):
        description = (
            "Zero CO2 emissions simulation, branching from a simulation with declining global-mean temperature, "
            f"starting at {branch_warming} degree C GWL."
        )
        universe_experiment = UniverseExperiment(
            drs_name=drs_name,
            description=description,
            activity=ramp_up.activity,
            **ESM,
            min_ensemble_size=1,
            tier=1,
            branch_information=(
                f"Branch from `{universe_d[branch_from].drs_name}` when you reach a global-warming level (GWL) of {branch_warming} degree C."
            ),
            parent_activity=universe_d[branch_from].activity,
            parent_experiment=universe_d[branch_from].drs_name.lower(),
            # parent_mip_era=,
            start_timestamp=None,
            end_timestamp=None,
        )
        universe_d[drs_name] = universe_experiment

        cmip7_experiment = CMIP7Experiment(
            tier=1,
            parent_mip_era="cmip7",
            min_number_yrs_per_sim=min_number_yrs_per_sim,
            min_ensemble_size=1,
        )

        holder = holder.add(universe_experiment, cmip7_experiment)

    return holder


def add_cfmip(holder: Holder) -> Holder:
    for drs_name, description in (
        (
            "piSST-pxK",
            (
                "`piSST-pxK` is an AGCM experiment "
                "using monthly time-varying sea-ice and atmospheric constituents "
                "from 30 years of each model's own `piControl` run. "
                "The 30 years of the `piControl` run should be chosen to be parallel to years 111-140 of the `abrupt-4xCO2` run. "
                "SSTs are also taken from `piControl` in the same way as sea-ice, "
                "but are uniformly increased by x K in ice-free regions, "
                "where x is the global, climatological annual-mean ice-free SST change between years 111-140 of `abrupt-4xCO2` "
                "and the parallel section of `piControl`. "
                "Note that x should be both spatially and temporally constant. "
                "In `piSST-pxK`, sea ice and SSTs in grid boxes containing sea ice should remain the same as in `piControl`. "
                "To set up the experiment, it is recommended to start from a `piClim-control` configuration, "
                "then alter the SST and sea-ice boundary conditions (including making them time-varying rather than climatological). "
                "`piSST-pxK` is part of a set of AGCM timeslice experiments "
                "(also including `a4SSTice` and `a4SSTice-4xCO2`) "
                "designed to examine regional climate responses to CO2 forcing. "
                "`piSST-pxK` minus `piControl` provides the response to a uniform SST increase. "
                "The CMIP5/CMIP6 versions of these experiments are described in "
                "[Chadwick et al. (2017)](https://doi.org/10.1007/s00382-016-3488-6) "
                "and [Webb et al. (2017)](https://doi.org/10.5194/gmd-10-359-2017) "
                "but there have been significant changes made to the experimental protocol for CMIP7, "
                "see [Ceppi et al. (2026)](https://doi.org/10.5194/gmd-19-8693-2026)."
            ),
        ),
        (
            "a4SSTice",
            (
                "`a4SSTice` uses monthly time-varying SST and sea-ice from years 111-140 of each model's own `abrupt-4xCO2` run, "
                "while keeping atmospheric constituents to pre-industrial levels. "
                "To set up the experiment, it is recommended to start from a `piSST-pxK` configuration, then to change the SSTs and sea-ice. "
                "`a4SSTice` is part of a set of AGCM timeslice experiments "
                "(also including `piSST-pxK` and `a4SSTice-4xCO2`) "
                "designed to examine regional climate responses to CO2 forcing. "
                "`a4SSTice` minus `piSST-pxK` provides the response to the (zero-mean) pattern of SST change combined with the change in sea-ice. "
                "The CMIP5/CMIP6 versions of these experiments are described in "
                "[Chadwick et al. (2017)](https://doi.org/10.1007/s00382-016-3488-6) "
                "and [Webb et al. (2017)](https://doi.org/10.5194/gmd-10-359-2017) "
                "but there have been significant changes made to the experimental protocol for CMIP7, "
                "see [Ceppi et al. (2026)](https://doi.org/10.5194/gmd-19-8693-2026)."
            ),
        ),
        (
            "a4SSTice-4xCO2",
            (
                "`a4SSTice-4xCO2` uses monthly time-varying SST, sea-ice and atmospheric constituents "
                "from years 111-140 of each model's own `abrupt-4xCO2` run. "
                "To set up the experiment, it is recommended to start from an `a4SSTice` configuration, then to change the CO2 concentrations. "
                "`a4SSTice-4xCO2` is part of a set of AGCM timeslice experiments "
                "(also including `piSST-pxK` and `a4SSTice`) "
                "designed to examine regional climate responses to CO2 forcing. "
                "`a4SSTice-4xCO2` can be compared with years 111-140 of `abrupt-4xCO2` "
                "to determine whether an atmosphere-only framework can adequately replicate regional climates from a coupled GCM. "
                "`a4SSTice-4xCO2` minus `a4SSTice` isolates the direct CO2 effect, including the plant physiological response. "
                "The CMIP5/CMIP6 versions of these experiments are described in "
                "[Chadwick et al. (2017)](https://doi.org/10.1007/s00382-016-3488-6) "
                "and [Webb et al. (2017)](https://doi.org/10.5194/gmd-10-359-2017) "
                "but there have been significant changes made to the experimental protocol for CMIP7, "
                "see [Ceppi et al. (2026)](https://doi.org/10.5194/gmd-19-8693-2026)."
            ),
        ),
    ):
        universe_experiment = UniverseExperiment(
            drs_name=drs_name,
            description=description,
            activity="cfmip",
            **AGCM,
            min_ensemble_size=1,
            tier=1,
            branch_information=None,
            parent_activity=None,
            parent_experiment=None,
            parent_mip_era=None,
            start_timestamp=None,
            end_timestamp=None,
            min_number_yrs_per_sim=30.0,
        )
        cmip7_experiment = CMIP7Experiment(
            tier=1,
            # description=,
            # branch_information=,
            # parent_activity="cmip",
            # parent_experiment="picontrol",
            # parent_mip_era="cmip7",
            # start_timestamp=None,
            # end_timestamp=None,
            min_number_yrs_per_sim=30.0,
            min_ensemble_size=1,
        )

        holder = holder.add(universe_experiment, cmip7_experiment)

    return holder


def add_wiemip(holder: Holder) -> Holder:
    # WIEMIP is land-only and driven by prescribed carbon dioxide concentrations,
    # so there are no emissions-driven equivalents.
    # Names are prefixed with `wiemip-` because the differences from the experiments
    # they are based on are subtle (e.g., constant 2023 land use), see
    # https://github.com/WCRP-CMIP/CMIP7-CVs/issues/1021
    land_only = dict(
        required_model_components=["land"],
        additional_allowed_model_components=[],
    )
    # The spin-ups aren't registered, so there is no parent to point to
    no_parent = dict(
        parent_activity=None,
        parent_experiment=None,
        parent_mip_era=None,
    )

    # Idealised experiments: each simulation, with all processes on (baseline)
    # and then with one process turned off at a time (factorials)
    for simulation, simulation_description, tier in (
        (
            "ctrl",
            (
                "Land-only control simulation for the WIEMIP 1pctCO2 experiments, used to diagnose drift. "
                "Atmospheric carbon dioxide is held at 280 ppm "
                "and the model is driven by a stable (recycled, pre-industrial) climate, derived from CRUJRA"
            ),
            1,
        ),
        (
            "bgc",
            (
                "Land-only, biogeochemically coupled version of `1pctCO2` (compare `1pctCO2-bgc`). "
                "Atmospheric carbon dioxide increases by 1% per year from 280 ppm "
                "while the model is driven by a stable (recycled, pre-industrial) climate derived from CRUJRA"
            ),
            1,
        ),
        (
            "rad",
            (
                "Land-only, radiatively coupled version of `1pctCO2` (compare `1pctCO2-rad`). "
                "Atmospheric carbon dioxide seen by the land is held at 280 ppm "
                "while the model is driven by the climate response to carbon dioxide increasing by 1% per year."
            ),
            2,
        ),
        (
            "cou",
            (
                "Land-only, fully coupled version of `1pctCO2`. "
                "Atmospheric carbon dioxide increases by 1% per year from 280 ppm "
                "and the model is driven by the corresponding climate response."
            ),
            1,
        ),
    ):
        baseline = f"wiemip-1pctCO2-{simulation}"
        setup = (
            "Land use, nitrogen deposition and all other forcings are held at 1850 values, "
            "with wood harvest disabled."
        )
        if simulation in ("rad", "cou"):
            setup = (
                f"{setup} Climate drivers are generated by the PRIME workflow "
                "(Mathison et al., 2025, https://doi.org/10.5194/gmd-18-1785-2025)."
            )

        for suffix, process_off in (
            ("", None),
            ("-nofire", "fire"),
            ("-nonitrogen", "the interactive nitrogen cycle"),
            ("-nopermafrost", "permafrost"),
            ("-nodynveg", "dynamic vegetation"),
            ("-nowetlands", "wetlands"),
        ):
            if process_off is None:
                description = f"{simulation_description} {setup}"
                branch_information = (
                    "Branch from the end of a land-only spin-up "
                    "with 280 ppm carbon dioxide, stable climate and 1850 land use"
                )
            else:
                description = (
                    f"Same as `{baseline}`, except with {process_off} turned off in the land model. "
                    "Used to quantify the impact of the process on the land carbon feedback factors."
                )
                branch_information = (
                    f"Branch from the end of a land-only spin-up with {process_off} turned off "
                    f"(or the spin-up used for `{baseline}`, "
                    "if the model is already in steady state with the process turned off)"
                )

            holder = holder.add(
                UniverseExperiment(
                    drs_name=f"{baseline}{suffix}",
                    description=description,
                    activity="wiemip",
                    **land_only,
                    branch_information=branch_information,
                    **no_parent,
                    start_timestamp=None,
                    end_timestamp=None,
                    min_ensemble_size=1,
                    tier=tier,
                ),
                CMIP7Experiment(min_number_yrs_per_sim=150.0, tier=tier),
            )

    # Historical experiments
    hist_start = "1850-01-01"
    hist_end = "2023-12-31"
    for drs_name, description in (
        (
            "wiemip-hist",
            (
                "Land-only historical simulation with land use and nitrogen fertilisation held at 2023 values "
                "(unlike `land-hist`, in which land use varies). Driven by CRUJRA-based climate. "
                "Atmospheric carbon dioxide, nitrogen deposition, population and ozone vary through time."
            ),
        ),
        (
            "wiemip-hist-ctrl",
            (
                "Control simulation for `wiemip-hist`, used to diagnose drift. "
                "Land use and nitrogen fertilisation are held at 2023 values, "
                "all other forcings (including atmospheric carbon dioxide) are held at 1850 values "
                "and the climate is recycled from the first 20 years of the `wiemip-hist` climate forcing."
            ),
        ),
    ):
        holder = holder.add(
            UniverseExperiment(
                drs_name=drs_name,
                description=description,
                activity="wiemip",
                **land_only,
                branch_information=(
                    "Branch from the end of a land-only spin-up "
                    "with 1850 carbon dioxide, recycled 1850-1869 climate forcing and 2023 land use"
                ),
                **no_parent,
                start_timestamp=hist_start,
                end_timestamp=hist_end,
                min_ensemble_size=1,
                tier=1,
            ),
            CMIP7Experiment(
                start_timestamp=hist_start,
                end_timestamp=hist_end,
                min_number_yrs_per_sim=float(year(hist_end) - year(hist_start) + 1),
                tier=1,
            ),
        )

    # Future experiments
    future_start = "2024-01-01"
    future_end = "2300-12-31"
    ctap = (
        "Constant-temperature-after-peak (CTAP) counterfactual to `{base}`: "
        "emissions are adjusted so that global-mean temperature is held at its peak, rather than declining."
    )
    for acronym, scenario_info, tier in (
        ("vl", "Based on the `scen7-vl` scenario.", 2),
        ("vl-ctap", ctap.format(base="wiemip-vl"), 2),
        (
            "vl-cf-polmip",
            (
                "Based on the PolMIP `vl-cf` scenario. "
                "The emissions in `vl-cf` depart from history before 2024, "
                "but this simulation still starts from `wiemip-hist` in 2024."
            ),
            2,
        ),
        (
            "vl-1p5-ctap",
            (
                "Constant-temperature-after-peak (CTAP) variant of `wiemip-vl-cf-polmip`: "
                "emissions are adjusted so that global-mean temperature is held at approximately 1.5C after its peak."
            ),
            2,
        ),
        ("l", "Based on the `scen7-l` scenario.", 1),
        ("ml", "Based on the `scen7-ml` scenario.", 2),
        ("ml-ctap", ctap.format(base="wiemip-ml"), 2),
        ("m", "Based on the `scen7-m` scenario.", 1),
        ("hl", "Based on the `scen7-hl` scenario.", 1),
        ("hl-ctap", ctap.format(base="wiemip-hl"), 1),
    ):
        holder = holder.add(
            UniverseExperiment(
                drs_name=f"wiemip-{acronym}",
                description=(
                    f"Land-only future simulation. {scenario_info} "
                    "Driven by climate generated with the PRIME workflow (https://doi.org/10.5194/gmd-18-1785-2025) "
                    "and by carbon dioxide concentrations from the FaIR simple climate model, "
                    "which differ from the official CMIP7 concentrations. "
                    "Land use and nitrogen fertilisation are held at 2023 values "
                    "and all other forcings are held at their last available historical value."
                ),
                activity="wiemip",
                **land_only,
                branch_information=f"Branch from `wiemip-hist` at {future_start}.",
                parent_activity="wiemip",
                parent_experiment="wiemip-hist",
                parent_mip_era="cmip7",
                start_timestamp=future_start,
                end_timestamp=future_end,
                min_number_yrs_per_sim=float(year(future_end) - year(future_start) + 1),
                min_ensemble_size=1,
                tier=tier,
            ),
            CMIP7Experiment(
                start_timestamp=future_start,
                end_timestamp=future_end,
                min_number_yrs_per_sim=float(year(future_end) - year(future_start) + 1),
                parent_mip_era="cmip7",
                tier=tier,
            ),
        )

    return holder


def get_citation_for_doi(
    doi: str, style: str = "apa", offline: bool = False
) -> str | None:
    if offline:
        return "Offline"

    print(f"Trying to get citation for {doi=}")
    url = f"https://doi.org/{doi}"
    headers = {"Accept": f"text/x-bibliography; style={style}"}

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as response:
        res = response.read().decode("utf-8").strip()

    return res


CITATION_FIXES: dict[str, str] = {
    # The DOI service returns a space followed by a no-break space here
    "(ScenarioMIP-CMIP7) \N{NO-BREAK SPACE}.": "(ScenarioMIP-CMIP7).",
}
"""Hard-coded fixes applied to citations (substring to replace: replacement)"""


def fix_citation(citation: str) -> str:
    """Apply `CITATION_FIXES` to a citation"""
    for old, new in CITATION_FIXES.items():
        citation = citation.replace(old, new)

    return citation


def get_reference(url: str, activity: str, number: int, offline_doi: bool) -> Reference:
    try:
        citation = fix_citation(get_citation_for_doi(url, offline=offline_doi))
        doi = url

    except urllib.error.HTTPError as exc:
        print(f"Could not get DOI for {url}. {exc.code=} {exc.reason=}")
        doi = "N/A"
        citation = f"See {url}"

    return Reference(
        id=f"{activity}_cmip7_ref_{number:03d}", citation=citation, doi=doi
    )


def as_json(obj: Any) -> dict[str, Any]:
    """Get the fields of a dataclass to write, i.e. those that aren't `NOT_WRITTEN`"""
    return {k: v for k, v in dataclasses.asdict(obj).items() if v is not NOT_WRITTEN}


def sort_keys(
    content: dict[str, Any],
    header_keys: tuple[str, ...] = (
        "@context",
        "id",
        "type",
        "description",
        "drs_name",
        "start_timestamp",
        "end_timestamp",
        "min_number_yrs_per_sim",
    ),
) -> dict[str, Any]:
    res = {k: content[k] for k in header_keys if k in content}
    res.update({k: content[k] for k in sorted(content) if k not in header_keys})

    return res


def write_file(out_file: Path, content: dict[str, Any]) -> None:
    # Convert text to ASCII, encoding non-ASCII characters as LaTeX
    # (e.g. citations retrieved from DOIs often contain non-ASCII characters)
    content = to_ascii_latex_recursive(content)
    with open(out_file, "w") as fh:
        json.dump(
            sort_keys({"@context": "000_context.jsonld", **content}), fh, indent=4
        )
        fh.write("\n")

    print(f"Wrote {out_file}")


def write_files(
    holder: Holder, universe_root: Path, project_root: Path, offline_doi: bool
) -> None:
    """Write the experiments, activities and references"""
    for id, experiment in holder.experiments.items():
        write_file(
            universe_root / "experiment" / f"{id}.json",
            {"id": id, "type": "experiment", **as_json(experiment.universe)},
        )
        write_file(
            project_root / "experiment" / f"{id}.json",
            {"id": id, "type": "experiment", **as_json(experiment.cmip7)},
        )

    for activity in holder.activities.values():
        references = [
            get_reference(url, activity.id, i, offline_doi=offline_doi)
            for i, url in enumerate(activity.references)
        ]
        for reference in references:
            write_file(
                universe_root / "reference" / f"{reference.id}.json",
                {"type": "reference", "drs_name": reference.id, **as_json(reference)},
            )

        write_file(
            project_root / "activity" / f"{activity.id}.json",
            {
                **as_json(activity),
                "type": "activity",
                "experiments": sorted(
                    id
                    for id, experiment in holder.experiments.items()
                    if experiment.universe.activity == activity.id
                ),
                # Written as the ids of the reference entries, rather than DOIs
                "references": sorted(v.id for v in references),
            },
        )


def main():
    OFFLINE_DOI = True
    OFFLINE_DOI = False

    holder = Holder(activities=ACTIVITIES)
    # Order matters: later steps look up experiments added by earlier steps
    for add_experiments in (
        add_deck_and_friends,
        add_flat10,
        add_damip,
        add_lmip,
        add_pmip,
        add_piclim,
        add_scenariomip,
        add_polmip,
        add_firemip,
        add_aerchemmip,
        add_aerchemmip_historical,
        add_aerchemmip_pdclim,
        add_aerchemmip_scenarios,
        add_geomip,
        add_tipmip,
        add_cfmip,
        add_wiemip,
    ):
        holder = add_experiments(holder)

    write_files(
        holder,
        universe_root=UNIVERSE_ROOT,
        project_root=PROJECT_ROOT,
        offline_doi=OFFLINE_DOI,
    )


if __name__ == "__main__":
    main()
