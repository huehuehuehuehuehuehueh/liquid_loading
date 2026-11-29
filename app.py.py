
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from liquid_loading_model import calculate_liquid_loading


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Gas Well Liquid Loading Predictor",
    page_icon="🛢️",
    layout="wide"
)

st.title("🛢️ Natural Gas Well Liquid Loading Predictor")

st.subheader(
    "Comparative Prediction Using Turner and Coleman Correlations"
)

st.write(
    "A Python-based tool for evaluating potential liquid loading "
    "under changing natural gas production conditions."
)

st.info(
    "Use illustrative assumptions for initial testing. "
    "Replace them with field measurements when available."
)


# ==================================================
# 2. COMMON WELL INPUTS
# ==================================================

st.sidebar.header("Well and Fluid Properties")

gas_sg = st.sidebar.number_input(
    "Gas specific gravity",
    min_value=0.01,
    value=0.65,
    step=0.01
)

temperature = st.sidebar.number_input(
    "Flowing temperature (°F)",
    min_value=-458.0,
    value=100.0
)

z_factor = st.sidebar.number_input(
    "Gas compressibility factor",
    min_value=0.01,
    value=0.90,
    step=0.01
)

liquid_density = st.sidebar.number_input(
    "Liquid density (lbm/ft³)",
    min_value=0.01,
    value=45.0
)

surface_tension = st.sidebar.number_input(
    "Surface tension (dynes/cm)",
    min_value=0.01,
    value=60.0
)

tubing_diameter = st.sidebar.number_input(
    "Tubing internal diameter (inches)",
    min_value=0.1,
    value=2.441
)

st.sidebar.subheader("Standard Gas Conditions")

standard_pressure = st.sidebar.number_input(
    "Standard pressure (psia)",
    min_value=0.1,
    value=14.7
)

standard_temperature = st.sidebar.number_input(
    "Standard temperature (°F)",
    min_value=-458.0,
    value=60.0
)

standard_z = st.sidebar.number_input(
    "Standard Z-factor",
    min_value=0.01,
    value=1.0
)


# ==================================================
# 3. COMMON CALCULATION FUNCTION
# ==================================================

def calculate_row(rate, pressure, temp, z):

    return calculate_liquid_loading(
        gas_rate=float(rate),
        flowing_pressure=float(pressure),
        flowing_temperature_f=float(temp),
        gas_specific_gravity=gas_sg,
        z_factor=float(z),
        liquid_density=liquid_density,
        surface_tension=surface_tension,
        tubing_diameter=tubing_diameter,
        standard_pressure=standard_pressure,
        standard_temperature_f=standard_temperature,
        standard_z=standard_z
    )


def add_predictions(data):

    records = []

    for _, row in data.iterrows():

        result = calculate_row(
            row["Gas Rate (MMSCF/day)"],
            row["Flowing Pressure (psia)"],
            row["Temperature (°F)"],
            row["Z-factor"]
        )

        records.append(result)

    calculated = pd.DataFrame(records, index=data.index)

    return pd.concat(
        [data.reset_index(drop=True),
         calculated.reset_index(drop=True)],
        axis=1
    )


def first_crossing(data, actual_col, critical_col):

    crossed = data[
        data[actual_col] < data[critical_col]
    ]

    if crossed.empty:
        return None

    return crossed.iloc[0]["Time (days)"]


def display_analysis(data):

    # Sort observations in chronological order
    data = data.sort_values("Time (days)").reset_index(drop=True)

    # Calculate results
    results = add_predictions(data)

    st.success("Analysis completed successfully!")

    # ----------------------------------------------
    # RESULTS SUMMARY
    # ----------------------------------------------

    st.header("1. Calculated Parameters")

    latest = results.iloc[-1]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Latest Gas Density",
        f"{latest['gas_density']:.4f} lbm/ft³"
    )

    col2.metric(
        "Latest Actual Velocity",
        f"{latest['actual_velocity']:.3f} ft/s"
    )

    col3.metric(
        "Latest Gas Rate",
        f"{latest['Gas Rate (MMSCF/day)']:.3f} MMSCF/day"
    )

    # ----------------------------------------------
    # VELOCITY GRAPH
    # ----------------------------------------------

    st.header("2. Actual vs Critical Gas Velocity")

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.plot(
        results["Time (days)"],
        results["actual_velocity"],
        marker="o",
        label="Actual gas velocity"
    )

    ax.plot(
        results["Time (days)"],
        results["turner_velocity"],
        linestyle="--",
        label="Turner critical velocity"
    )

    ax.plot(
        results["Time (days)"],
        results["coleman_velocity"],
        linestyle="--",
        label="Coleman critical velocity"
    )

    ax.set_xlabel("Time (days)")
    ax.set_ylabel("Velocity (ft/s)")
    ax.set_title("Liquid Loading Screening During Production")

    ax.legend()
    ax.grid(alpha=0.3)

    st.pyplot(fig)
    plt.close(fig)

    # ----------------------------------------------
    # GAS RATE GRAPH
    # ----------------------------------------------

    st.header("3. Gas Production Trend")

    fig, ax = plt.subplots(figsize=(10, 4))

    ax.plot(
        results["Time (days)"],
        results["Gas Rate (MMSCF/day)"],
        marker="o"
    )

    ax.set_xlabel("Time (days)")
    ax.set_ylabel("Gas production (MMSCF/day)")
    ax.set_title("Gas Production Profile")

    ax.grid(alpha=0.3)

    st.pyplot(fig)
    plt.close(fig)

    # ----------------------------------------------
    # PRESSURE GRAPH
    # ----------------------------------------------

    st.header("4. Flowing Pressure Trend")

    fig, ax = plt.subplots(figsize=(10, 4))

    ax.plot(
        results["Time (days)"],
        results["Flowing Pressure (psia)"],
        marker="o"
    )

    ax.set_xlabel("Time (days)")
    ax.set_ylabel("Flowing pressure (psia)")
    ax.set_title("Flowing Pressure Profile")

    ax.grid(alpha=0.3)

    st.pyplot(fig)
    plt.close(fig)

    # ----------------------------------------------
    # THRESHOLD CROSSINGS
    # ----------------------------------------------

    st.header("5. Predicted Threshold Crossings")

    turner_day = first_crossing(
        results,
        "actual_velocity",
        "turner_velocity"
    )

    coleman_day = first_crossing(
        results,
        "actual_velocity",
        "coleman_velocity"
    )

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Turner")

        if turner_day is None:
            st.success("No threshold crossing observed.")
        else:
            st.warning(
                f"Potential loading first indicated near "
                f"day {turner_day:.1f}."
            )

    with col2:

        st.subheader("Coleman")

        if coleman_day is None:
            st.success("No threshold crossing observed.")
        else:
            st.warning(
                f"Potential loading first indicated near "
                f"day {coleman_day:.1f}."
            )

    # ----------------------------------------------
    # DETAILED RESULTS
    # ----------------------------------------------

    st.header("6. Complete Simulation Results")

    st.dataframe(
        results.round(4),
        use_container_width=True,
        hide_index=True
    )

    # ----------------------------------------------
    # DOWNLOAD
    # ----------------------------------------------

    st.header("7. Export Results")

    csv = results.to_csv(index=False)

    st.download_button(
        "Download Analysis Results",
        data=csv,
        file_name="liquid_loading_analysis.csv",
        mime="text/csv"
    )

    return results


# ==================================================
# 4. SELECT ANALYSIS MODE
# ==================================================

mode = st.radio(
    "Select Analysis Mode",
    [
        "Single Well Assessment",
        "Decline Curve Simulation",
        "Historical Field Data Upload",
        "Research-Based Field Validation"
    ],
    horizontal=True
)


# ==================================================
# 5. SINGLE WELL ASSESSMENT
# ==================================================

if mode == "Single Well Assessment":

    st.header("Single Well Operating Conditions")

    col1, col2 = st.columns(2)

    with col1:

        rate = st.number_input(
            "Gas production rate (MMSCF/day)",
            min_value=0.001,
            value=2.0
        )

        pressure = st.number_input(
            "Flowing pressure (psia)",
            min_value=1.0,
            value=1000.0
        )

    with col2:

        st.write("The other properties are entered in the sidebar.")

    if st.button("PREDICT LIQUID LOADING", type="primary"):

        try:

            result = calculate_row(
                rate,
                pressure,
                temperature,
                z_factor
            )

            st.success("Calculation completed!")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Gas Density",
                f"{result['gas_density']:.4f} lbm/ft³"
            )

            col2.metric(
                "Actual Velocity",
                f"{result['actual_velocity']:.3f} ft/s"
            )

            col3.metric(
                "Turner Critical Velocity",
                f"{result['turner_velocity']:.3f} ft/s"
            )

            st.metric(
                "Coleman Critical Velocity",
                f"{result['coleman_velocity']:.3f} ft/s"
            )

            if (
                result["actual_velocity"] < result["turner_velocity"]
                and result["actual_velocity"] < result["coleman_velocity"]
            ):

                st.warning(
                    "Both correlations indicate potential liquid loading."
                )

            elif (
                result["actual_velocity"] >= result["turner_velocity"]
                and result["actual_velocity"] >= result["coleman_velocity"]
            ):

                st.success(
                    "Actual velocity is above both critical thresholds."
                )

            else:

                st.warning(
                    "The two correlations provide different screening results."
                )

        except ValueError as error:

            st.error(str(error))


# ==================================================
# 6. DECLINE CURVE SIMULATION
# ==================================================

elif mode == "Decline Curve Simulation":

    st.header("Gas Production Decline Simulation")

    st.write(
        "Compare exponential and hyperbolic production decline "
        "under a separately specified flowing-pressure profile."
    )

    col1, col2 = st.columns(2)

    with col1:

        initial_rate = st.number_input(
            "Initial gas rate (MMSCF/day)",
            min_value=0.001,
            value=2.0
        )

        initial_pressure = st.number_input(
            "Initial flowing pressure (psia)",
            min_value=1.0,
            value=1000.0
        )

        duration = st.number_input(
            "Simulation duration (days)",
            min_value=30,
            max_value=3000,
            value=365
        )

        decline_rate = st.number_input(
            "Initial nominal gas decline rate (% per year)",
            min_value=0.1,
            max_value=99.0,
            value=30.0
        )

    with col2:

        decline_type = st.selectbox(
            "Production decline model",
            ["Exponential", "Hyperbolic"]
        )

        hyperbolic_b = st.number_input(
            "Hyperbolic b-factor",
            min_value=0.01,
            max_value=1.5,
            value=0.5,
            step=0.1,
            disabled=(decline_type == "Exponential")
        )

        final_pressure = st.number_input(
            "Final assumed flowing pressure (psia)",
            min_value=1.0,
            value=600.0
        )

        pressure_decline = st.number_input(
            "Assumed pressure decline rate (% per year)",
            min_value=0.1,
            max_value=99.0,
            value=20.0
        )

    st.caption(
        "Pressure is independently assumed to follow an exponential "
        "profile. It is not derived from the gas production decline equation."
    )

    if st.button("RUN DECLINE SIMULATION", type="primary"):

        if final_pressure > initial_pressure:

            st.error(
                "Final pressure must not exceed initial pressure "
                "for this depletion scenario."
            )

        else:

            time = np.linspace(0, duration, 50)

            # Convert annual nominal decline rate to per-year fraction
            D = decline_rate / 100
            Dp = pressure_decline / 100

            # Gas production decline
            if decline_type == "Exponential":

                gas_rates = initial_rate * np.exp(
                    -D * time / 365
                )

            else:

                gas_rates = initial_rate / (
                    1 + hyperbolic_b * D * time / 365
                ) ** (1 / hyperbolic_b)

            # Independently assumed exponential pressure profile
            if initial_pressure == final_pressure:

                pressures = np.full(
                    len(time),
                    initial_pressure
                )

            else:

                # Choose the pressure decline constant so the
                # final value matches the selected final pressure.
                Dp = (
                    -np.log(final_pressure / initial_pressure)
                    * 365 / duration
                )

                pressures = initial_pressure * np.exp(
                    -Dp * time / 365
                )

            data = pd.DataFrame({
                "Time (days)": time,
                "Gas Rate (MMSCF/day)": gas_rates,
                "Flowing Pressure (psia)": pressures,
                "Temperature (°F)": temperature,
                "Z-factor": z_factor
            })

            st.write(
                f"Production model: **{decline_type} decline**"
            )

            st.write(
                f"Pressure model: **Assumed exponential pressure profile**"
            )

            st.write(
                f"Gas production at end of simulation: "
                f"**{gas_rates[-1]:.3f} MMSCF/day**"
            )

            display_analysis(data)


# ==================================================
# 7. HISTORICAL FIELD DATA UPLOAD
# ==================================================

elif mode == "Historical Field Data Upload":

    st.header("Historical Production Data Analysis")

    st.write(
        "Upload a CSV containing historical gas production "
        "and, where available, measured flowing pressure."
    )

    st.markdown(
        """
        **Required CSV columns:**
        - `time_days`
        - `gas_rate_mmscfd`

        **Optional columns:**
        - `flowing_pressure_psia`
        - `temperature_f`
        - `z_factor`
        """
    )

    st.download_button(
        "Download CSV Template",
        data=pd.DataFrame({
            "time_days": [0, 30, 60, 90],
            "gas_rate_mmscfd": [2.0, 1.8, 1.5, 1.2],
            "flowing_pressure_psia": [1000, 950, 850, 750],
            "temperature_f": [100, 100, 100, 100],
            "z_factor": [0.90, 0.90, 0.90, 0.90]
        }).to_csv(index=False),
        file_name="field_data_template.csv",
        mime="text/csv"
    )

    uploaded_file = st.file_uploader(
        "Upload historical field data",
        type=["csv"]
    )

    if uploaded_file is not None:

        try:

            raw = pd.read_csv(uploaded_file)

            raw.columns = raw.columns.str.strip().str.lower()

            required_columns = [
                "time_days",
                "gas_rate_mmscfd"
            ]

            missing = [
                column for column in required_columns
                if column not in raw.columns
            ]

            if missing:

                st.error(
                    "Missing required columns: "
                    + ", ".join(missing)
                )

            else:

                # Convert optional columns to numeric values
                for column in [
                    "time_days",
                    "gas_rate_mmscfd",
                    "flowing_pressure_psia",
                    "temperature_f",
                    "z_factor"
                ]:

                    if column in raw.columns:

                        raw[column] = pd.to_numeric(
                            raw[column],
                            errors="coerce"
                        )

                if raw[required_columns].isna().any().any():

                    st.error(
                        "Required columns contain missing or "
                        "non-numeric values."
                    )

                elif (
                    raw["time_days"].lt(0).any()
                    or raw["gas_rate_mmscfd"].le(0).any()
                ):

                    st.error(
                        "Time must be non-negative and gas rate "
                        "must be positive."
                    )

                else:

                    raw = raw.sort_values(
                        "time_days"
                    ).reset_index(drop=True)

                    st.subheader("Uploaded Data Preview")

                    st.dataframe(
                        raw,
                        use_container_width=True,
                        hide_index=True
                    )

                    # Pressure handling
                    if "flowing_pressure_psia" in raw.columns:

                        if raw["flowing_pressure_psia"].notna().all():

                            st.success(
                                "Measured flowing pressure found. "
                                "Using uploaded pressure observations."
                            )

                            pressures = raw[
                                "flowing_pressure_psia"
                            ].to_numpy()

                        else:

                            st.warning(
                                "Some pressure measurements are missing. "
                                "Use the assumed profile for all observations "
                                "to avoid mixing measured and assumed values."
                            )

                            use_measured = st.checkbox(
                                "Use measured pressure only if every row "
                                "contains a valid measurement",
                                value=False
                            )

                            if use_measured:

                                pressures = raw[
                                    "flowing_pressure_psia"
                                ].to_numpy()

                            else:

                                pressures = None

                    else:

                        st.info(
                            "No pressure column found. "
                            "An assumed pressure profile will be required."
                        )

                        pressures = None

                    # If pressure is missing or incomplete
                    if pressures is None:

                        st.subheader(
                            "Assumed Pressure Profile"
                        )

                        start_p = st.number_input(
                            "Initial assumed flowing pressure (psia)",
                            min_value=1.0,
                            value=1000.0,
                            key="csv_initial_pressure"
                        )

                        end_p = st.number_input(
                            "Final assumed flowing pressure (psia)",
                            min_value=1.0,
                            value=600.0,
                            key="csv_final_pressure"
                        )

                        if end_p > start_p:

                            st.error(
                                "Final assumed pressure must not "
                                "exceed initial pressure."
                            )

                            pressures = None

                        else:

                            pressure_decline_pct = st.number_input(
                                "Assumed pressure decline (% per year)",
                                min_value=0.1,
                                max_value=99.0,
                                value=20.0,
                                key="csv_pressure_decline"
                            )

                            t = raw["time_days"].to_numpy()

                            elapsed = t[-1] - t[0]

                            if elapsed == 0:

                                pressures = np.full(
                                    len(t),
                                    start_p
                                )

                            elif start_p == end_p:

                                pressures = np.full(
                                    len(t),
                                    start_p
                                )

                            else:

                                # Fit exponential pressure profile
                                # to initial and final assumed values.
                                k = (
                                    np.log(start_p / end_p)
                                    / elapsed
                                )

                                pressures = start_p * np.exp(
                                    -k * (t - t[0])
                                )

                    # Continue only when pressure is available
                    if pressures is not None:

                        if (
                            not np.isfinite(pressures).all()
                            or (pressures <= 0).any()
                        ):

                            st.error(
                                "Pressure values must be positive "
                                "and numeric."
                            )

                        else:

                            raw["Flowing Pressure (psia)"] = pressures

                            # Temperature and Z-factor columns
                            if "temperature_f" in raw.columns:

                                if raw["temperature_f"].isna().any():

                                    st.error(
                                        "Temperature column has missing values."
                                    )

                                    raw = None

                                else:

                                    raw["Temperature (°F)"] = (
                                        raw["temperature_f"]
                                    )

                            else:

                                raw["Temperature (°F)"] = temperature

                            if raw is not None:

                                if "z_factor" in raw.columns:

                                    if raw["z_factor"].isna().any():

                                        st.error(
                                            "Z-factor column has missing values."
                                        )

                                        raw = None

                                    else:

                                        raw["Z-factor"] = raw["z_factor"]

                                else:

                                    raw["Z-factor"] = z_factor

                            if raw is not None:

                                # Check valid operating conditions
                                if (
                                    raw["Temperature (°F)"].le(-459.67).any()
                                    or raw["Z-factor"].le(0).any()
                                ):

                                    st.error(
                                        "Temperature or Z-factor values "
                                        "are outside valid limits."
                                    )

                                else:

                                    st.success(
                                        "Field data prepared for analysis."
                                    )

                                    analysis_data = raw[[
                                        "time_days",
                                        "gas_rate_mmscfd",
                                        "Flowing Pressure (psia)",
                                        "Temperature (°F)",
                                        "Z-factor"
                                    ]].copy()

                                    analysis_data.columns = [
                                        "Time (days)",
                                        "Gas Rate (MMSCF/day)",
                                        "Flowing Pressure (psia)",
                                        "Temperature (°F)",
                                        "Z-factor"
                                    ]

                                    display_analysis(
                                        analysis_data
                                    )

        except Exception as error:

            st.error(
                f"Unable to process uploaded data: {error}"
            )



# ==================================================
# 8. RESEARCH-BASED FIELD VALIDATION
# ==================================================

elif mode == "Research-Based Field Validation":

    st.header("Research-Based Field Validation")
    st.write(
        "Evaluate individual published gas-well observations against "
        "Turner and Coleman critical-velocity predictions. This mode is "
        "separate from historical time-series analysis: it does not require "
        "time_days and does not perform decline-curve fitting."
    )

    st.info(
        "Upload one row per published well observation. Preserve the "
        "paper's observed loading classification. Missing physical inputs "
        "must remain missing unless you explicitly provide a documented "
        "fallback assumption below."
    )

    validation_template = pd.DataFrame(columns=[
        "well_id",
        "gas_rate_mmscfd",
        "observed_status",
        "wellbore_pressure_mpa",
        "wellbore_temperature_c",
        "flowing_pressure_psia",
        "temperature_f",
        "z_factor",
        "gas_specific_gravity",
        "tubing_id_in",
        "liquid_density_lbm_ft3",
        "surface_tension_dynes_cm"
    ])

    st.download_button(
        "Download Research Validation CSV Template",
        data=validation_template.to_csv(index=False),
        file_name="research_field_validation_template.csv",
        mime="text/csv"
    )

    st.markdown(
        """
        **Required columns**
        - `well_id`
        - `gas_rate_mmscfd`
        - `observed_status`

        **Optional measured/source-reported columns**
        - `wellbore_pressure_mpa` or `flowing_pressure_psia`
        - `wellbore_temperature_c` or `temperature_f`
        - `z_factor`
        - `gas_specific_gravity`
        - `tubing_id_in`
        - `liquid_density_lbm_ft3`
        - `surface_tension_dynes_cm`

        Use one pressure/temperature pair from the same location. For
        Abhulimen et al. (2023), the paper labels these as wellbore pressure
        and wellbore temperature; do not relabel them as bottomhole readings
        unless the paper explicitly establishes that location.
        """
    )

    validation_file = st.file_uploader(
        "Upload research field observations",
        type=["csv"],
        key="research_validation_upload"
    )

    if validation_file is not None:

        try:
            field = pd.read_csv(validation_file)
            field.columns = field.columns.str.strip().str.lower()

            # Accept a few common aliases without changing the source file.
            aliases = {
                "well": "well_id",
                "well_no": "well_id",
                "well_number": "well_id",
                "gas_rate_mmscfd_conditional": "gas_rate_mmscfd",
                "gas_rate_mmscf_day": "gas_rate_mmscfd",
                "observed_loading_status": "observed_status",
                "loading_status": "observed_status",
                "wellbore_pressure_mpa": "wellbore_pressure_mpa",
                "wellbore_temperature_c": "wellbore_temperature_c",
                "temperature_c": "wellbore_temperature_c",
                "pressure_mpa": "wellbore_pressure_mpa",
                "pressure_psia": "flowing_pressure_psia",
                "tubing_internal_diameter_in": "tubing_id_in",
                "tubing_diameter_in": "tubing_id_in",
                "gas_sg": "gas_specific_gravity"
            }

            rename_map = {
                old: new for old, new in aliases.items()
                if old in field.columns and new not in field.columns
            }
            field = field.rename(columns=rename_map)

            required = ["well_id", "gas_rate_mmscfd", "observed_status"]
            missing = [c for c in required if c not in field.columns]

            if missing:
                st.error(
                    "Missing required validation columns: "
                    + ", ".join(missing)
                )
                st.caption(
                    "This validation mode uses well observations, not "
                    "the historical-upload columns time_days and "
                    "gas_rate_mmscfd alone."
                )
            else:
                numeric_columns = [
                    "gas_rate_mmscfd",
                    "wellbore_pressure_mpa",
                    "wellbore_temperature_c",
                    "flowing_pressure_psia",
                    "temperature_f",
                    "z_factor",
                    "gas_specific_gravity",
                    "tubing_id_in",
                    "liquid_density_lbm_ft3",
                    "surface_tension_dynes_cm"
                ]

                for col in numeric_columns:
                    if col in field.columns:
                        field[col] = pd.to_numeric(field[col], errors="coerce")

                st.subheader("Uploaded field observations")
                st.dataframe(field, use_container_width=True, hide_index=True)

                st.subheader("Pressure interpretation")
                pressure_basis = st.radio(
                    "Basis of pressure values reported in MPa",
                    ["Absolute pressure (MPa)", "Gauge pressure (MPa)"],
                    horizontal=True,
                    help=(
                        "Choose this only after checking the paper's "
                        "definition. Gauge pressure is converted to absolute "
                        "pressure by adding 0.101325 MPa."
                    )
                )

                st.subheader("Handling unavailable parameters")
                use_fallbacks = st.checkbox(
                    "Use explicitly entered common assumptions for missing "
                    "well properties",
                    value=False
                )

                if use_fallbacks:
                    st.warning(
                        "Fallback values are assumptions, not measurements "
                        "from the research paper. They will be identified "
                        "as assumed in the results."
                    )
                    fallback_pressure = st.number_input(
                        "Fallback flowing pressure (psia)",
                        min_value=1.0, value=1000.0,
                        key="validation_fallback_pressure"
                    )
                    fallback_temperature = st.number_input(
                        "Fallback flowing temperature (°F)",
                        min_value=-458.0, value=float(temperature),
                        key="validation_fallback_temperature"
                    )
                    fallback_z = st.number_input(
                        "Fallback Z-factor",
                        min_value=0.01, value=float(z_factor),
                        key="validation_fallback_z"
                    )
                    fallback_sg = st.number_input(
                        "Fallback gas specific gravity",
                        min_value=0.01, value=float(gas_sg),
                        key="validation_fallback_sg"
                    )
                    fallback_tubing = st.number_input(
                        "Fallback tubing internal diameter (in.)",
                        min_value=0.1, value=float(tubing_diameter),
                        key="validation_fallback_tubing"
                    )
                    fallback_liquid_density = st.number_input(
                        "Fallback liquid density (lbm/ft³)",
                        min_value=0.01, value=float(liquid_density),
                        key="validation_fallback_liquid_density"
                    )
                    fallback_surface_tension = st.number_input(
                        "Fallback surface tension (dynes/cm)",
                        min_value=0.01, value=float(surface_tension),
                        key="validation_fallback_surface_tension"
                    )
                else:
                    st.info(
                        "Only rows with all required calculation inputs "
                        "will be evaluated. Missing values will not be "
                        "silently replaced by sidebar defaults."
                    )

                status_choice = st.selectbox(
                    "How should transitional 'about to load' observations "
                    "be treated in binary scoring?",
                    [
                        "Count as at-risk (positive)",
                        "Exclude transitional observations from scoring"
                    ]
                )

                if st.button(
                    "RUN FIELD VALIDATION",
                    type="primary",
                    key="run_research_validation"
                ):

                    evaluated = []
                    skipped = []

                    for idx, row in field.iterrows():
                        well_id = str(row["well_id"])
                        status = str(row["observed_status"]).strip().lower()

                        # Read measured pressure; convert MPa to psia if needed.
                        pressure_value = np.nan
                        pressure_source = "missing"

                        if (
                            "flowing_pressure_psia" in field.columns
                            and pd.notna(row.get("flowing_pressure_psia"))
                        ):
                            pressure_value = float(row["flowing_pressure_psia"])
                            pressure_source = "source-reported psia"

                        elif (
                            "wellbore_pressure_mpa" in field.columns
                            and pd.notna(row.get("wellbore_pressure_mpa"))
                        ):
                            p_mpa = float(row["wellbore_pressure_mpa"])
                            if pressure_basis == "Gauge pressure (MPa)":
                                p_mpa += 0.101325
                            pressure_value = p_mpa * 145.0377377
                            pressure_source = (
                                "source-reported MPa converted to psia "
                                f"({pressure_basis.lower()})"
                            )

                        temp_value = np.nan
                        temp_source = "missing"

                        if (
                            "temperature_f" in field.columns
                            and pd.notna(row.get("temperature_f"))
                        ):
                            temp_value = float(row["temperature_f"])
                            temp_source = "source-reported °F"
                        elif (
                            "wellbore_temperature_c" in field.columns
                            and pd.notna(row.get("wellbore_temperature_c"))
                        ):
                            temp_value = (
                                float(row["wellbore_temperature_c"]) * 9.0 / 5.0
                                + 32.0
                            )
                            temp_source = "source-reported °C converted to °F"

                        def get_value(column, fallback=None):
                            if column in field.columns and pd.notna(row.get(column)):
                                return float(row[column]), "source-reported"
                            if use_fallbacks and fallback is not None:
                                return float(fallback), "assumed fallback"
                            return np.nan, "missing"

                        z_value, z_source = get_value("z_factor", fallback_z if use_fallbacks else None)
                        sg_value, sg_source = get_value(
                            "gas_specific_gravity",
                            fallback_sg if use_fallbacks else None
                        )
                        tubing_value, tubing_source = get_value(
                            "tubing_id_in",
                            fallback_tubing if use_fallbacks else None
                        )
                        liquid_value, liquid_source = get_value(
                            "liquid_density_lbm_ft3",
                            fallback_liquid_density if use_fallbacks else None
                        )
                        tension_value, tension_source = get_value(
                            "surface_tension_dynes_cm",
                            fallback_surface_tension if use_fallbacks else None
                        )

                        if use_fallbacks:
                            if not np.isfinite(pressure_value):
                                pressure_value = fallback_pressure
                                pressure_source = "assumed fallback"
                            if not np.isfinite(temp_value):
                                temp_value = fallback_temperature
                                temp_source = "assumed fallback"

                        needed = {
                            "gas_rate_mmscfd": row["gas_rate_mmscfd"],
                            "pressure_psia": pressure_value,
                            "temperature_f": temp_value,
                            "z_factor": z_value,
                            "gas_specific_gravity": sg_value,
                            "tubing_id_in": tubing_value,
                            "liquid_density_lbm_ft3": liquid_value,
                            "surface_tension_dynes_cm": tension_value
                        }

                        invalid = [
                            name for name, value in needed.items()
                            if pd.isna(value) or not np.isfinite(value)
                        ]

                        if invalid:
                            skipped.append({
                                "well_id": well_id,
                                "reason": "Missing: " + ", ".join(invalid)
                            })
                            continue

                        if (
                            needed["gas_rate_mmscfd"] <= 0
                            or pressure_value <= 0
                            or temp_value <= -459.67
                            or z_value <= 0
                            or sg_value <= 0
                            or tubing_value <= 0
                            or liquid_value <= 0
                            or tension_value <= 0
                        ):
                            skipped.append({
                                "well_id": well_id,
                                "reason": "One or more physical inputs are non-positive or invalid"
                            })
                            continue

                        # Calculate using each well's values, not the global
                        # sidebar values, by passing explicit parameters.
                        result = calculate_liquid_loading(
                            gas_rate=float(row["gas_rate_mmscfd"]),
                            flowing_pressure=float(pressure_value),
                            flowing_temperature_f=float(temp_value),
                            gas_specific_gravity=float(sg_value),
                            z_factor=float(z_value),
                            liquid_density=float(liquid_value),
                            surface_tension=float(tension_value),
                            tubing_diameter=float(tubing_value),
                            standard_pressure=standard_pressure,
                            standard_temperature_f=standard_temperature,
                            standard_z=standard_z
                        )

                        if "unloaded" in status:
                            actual_status = "unloaded"
                        elif any(
                            token in status for token in
                            ["loaded", "load-up", "load up", "near loading", "about to load"]
                        ):
                            actual_status = "at_risk"
                        else:
                            actual_status = "unknown"

                        evaluated.append({
                            "Well ID": well_id,
                            "Gas rate (MMSCFD)": float(row["gas_rate_mmscfd"]),
                            "Observed status": row["observed_status"],
                            "Observed binary class": actual_status,
                            "Pressure (psia)": pressure_value,
                            "Pressure source": pressure_source,
                            "Temperature (°F)": temp_value,
                            "Temperature source": temp_source,
                            "Z-factor": z_value,
                            "Z source": z_source,
                            "Gas SG": sg_value,
                            "Gas SG source": sg_source,
                            "Tubing ID (in.)": tubing_value,
                            "Tubing source": tubing_source,
                            "Liquid density (lbm/ft³)": liquid_value,
                            "Surface tension (dynes/cm)": tension_value,
                            "actual_velocity": result["actual_velocity"],
                            "turner_velocity": result["turner_velocity"],
                            "coleman_velocity": result["coleman_velocity"],
                            "Turner prediction": (
                                "at_risk"
                                if result["actual_velocity"] < result["turner_velocity"]
                                else "unloaded"
                            ),
                            "Coleman prediction": (
                                "at_risk"
                                if result["actual_velocity"] < result["coleman_velocity"]
                                else "unloaded"
                            )
                        })

                    if evaluated:
                        results_validation = pd.DataFrame(evaluated)

                        # Score only observations with an interpretable
                        # published status.
                        scored = results_validation[
                            results_validation["Observed binary class"] != "unknown"
                        ].copy()

                        if status_choice.startswith("Exclude"):
                            transitional = scored["Observed status"].astype(str).str.lower().str.contains(
                                "about to load|near loading|near load"
                            )
                            scored = scored[~transitional]

                        st.success(
                            f"Calculated predictions for {len(results_validation)} "
                            f"of {len(field)} uploaded well observations."
                        )

                        if skipped:
                            st.warning(
                                f"{len(skipped)} well(s) were not evaluated "
                                "because required physical inputs were missing "
                                "or invalid."
                            )
                            st.dataframe(
                                pd.DataFrame(skipped),
                                use_container_width=True,
                                hide_index=True
                            )

                        st.subheader("Velocity comparison")
                        st.dataframe(
                            results_validation[[
                                "Well ID", "Observed status",
                                "actual_velocity", "turner_velocity",
                                "coleman_velocity", "Turner prediction",
                                "Coleman prediction"
                            ]].round(4),
                            use_container_width=True,
                            hide_index=True
                        )

                        st.subheader("Field classification comparison")

                        def show_scores(prediction_col, label):
                            if scored.empty:
                                st.info(
                                    "No observations available for binary "
                                    "scoring after applying the selected status rule."
                                )
                                return

                            y_true = scored["Observed binary class"]
                            y_pred = scored[prediction_col]

                            tp = int(((y_true == "at_risk") & (y_pred == "at_risk")).sum())
                            tn = int(((y_true == "unloaded") & (y_pred == "unloaded")).sum())
                            fp = int(((y_true == "unloaded") & (y_pred == "at_risk")).sum())
                            fn = int(((y_true == "at_risk") & (y_pred == "unloaded")).sum())
                            accuracy = (tp + tn) / len(scored) * 100

                            st.markdown(f"**{label}**")
                            m1, m2, m3 = st.columns(3)
                            m1.metric("Accuracy", f"{accuracy:.1f}%")
                            m2.metric("True at-risk", tp)
                            m3.metric("Correct unloaded", tn)

                            confusion = pd.DataFrame(
                                [[tn, fp], [fn, tp]],
                                index=["Observed unloaded", "Observed at-risk"],
                                columns=["Predicted unloaded", "Predicted at-risk"]
                            )
                            st.dataframe(confusion, use_container_width=True)

                        score1, score2 = st.columns(2)
                        with score1:
                            show_scores("Turner prediction", "Turner correlation")
                        with score2:
                            show_scores("Coleman prediction", "Coleman correlation")

                        st.caption(
                            "This is a screening comparison, not proof of "
                            "causation. Accuracy depends on the selected "
                            "transitional-status rule and on the quality and "
                            "completeness of the input properties."
                        )

                        st.subheader("Download validation results")
                        st.download_button(
                            "Download field validation results",
                            data=results_validation.to_csv(index=False),
                            file_name="research_field_validation_results.csv",
                            mime="text/csv"
                        )

                    else:
                        st.error(
                            "No wells could be evaluated. Check the missing "
                            "parameter report and provide measured values or "
                            "explicitly documented assumptions."
                        )

        except Exception as error:
            st.error(f"Unable to process research field data: {error}")


# ==================================================
# 9. FOOTER
# ==================================================

st.divider()

st.caption(
    "Natural Gas Engineering Mini Project | "
    "Turner and Coleman Correlation-Based Screening"
)