"""
backend/app/services/predictive_insights.py
---------------------------------------------
PredictiveInsightsService — Phase 4E & Phase 6: Advanced Predictive Environmental Intelligence.

Orchestrates existing Phase 4A–4D services:
- EnvironmentalReadingRepository (latest historical observation snapshot)
- AnomalyInsightsService (persisted anomaly patterns, dominant drivers, frequency trend)
- ForecastingService (weighted linear regression with uncertainty bounds for PM2.5 & Temperature)
- AnalyticsService (historical statistical baselines)

Synthesizes multiple intelligence streams into a unified environmental condition,
composite Environmental Risk Score (0-100), primary risk assessment, outlook narrative,
and actionable recommendation.
Zero external OpenWeather API calls; zero duplicated statistical or forecasting logic.
"""

import math
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple
from sqlalchemy.orm import Session

from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.services.anomaly_insights import AnomalyInsightsService
from app.services.forecasting import ForecastingService
from app.services.analytics import AnalyticsService
from app.schemas.anomalies import StoredAnomalyRecord
from app.schemas.dashboard import LatestReadingSnapshot
from app.schemas.predictive_insights import (
    AnomalyIntelligenceSummary,
    EnvironmentalRiskScore,
    PredictiveForecastSummary,
    PredictiveInsightsResponse,
)


class PredictiveInsightsService:
    """
    Synthesizes historical anomaly patterns, latest readings, and short-term
    forecasts into a holistic predictive environmental intelligence report with
    a 0-100 composite Environmental Risk Score representing current environmental health risk.
    """

    def __init__(self, db: Session):
        self.db = db
        self._reading_repo = EnvironmentalReadingRepository(db)
        self._anomaly_insights_service = AnomalyInsightsService(db)
        self._forecasting_service = ForecastingService(db)
        self._analytics_service = AnalyticsService(db)

    def get_predictive_insights(self, location_name: str) -> PredictiveInsightsResponse:
        """
        Generates consolidated predictive intelligence for a monitored location.

        Reads strictly from PostgreSQL and delegates to existing services.
        Returns a graceful empty-state response if no readings exist.
        """
        generated_at = datetime.now(timezone.utc)

        # ── 1. Fetch latest reading snapshot ────────────────────────────────
        latest = self._reading_repo.get_latest_reading(location_name)

        if not latest:
            return PredictiveInsightsResponse(
                location=location_name,
                has_data=False,
                generated_at=generated_at,
                overall_condition="stable",
                primary_risk=None,
                risk_severity="low",
                risk_score=None,
                outlook=f"No historical environmental data available for location '{location_name}'.",
                recommendation="Collect initial environmental readings to activate predictive intelligence.",
                latest_reading=None,
                forecast_summary={},
                anomaly_summary=None,
                message=f"Insufficient historical data for '{location_name}'.",
            )

        latest_snapshot = LatestReadingSnapshot(
            reading_id=latest.id,
            timestamp=latest.timestamp,
            pm25=round(float(latest.pm25), 2) if latest.pm25 is not None else None,
            pm10=round(float(latest.pm10), 2) if latest.pm10 is not None else None,
            aqi=latest.aqi,
            temperature=round(float(latest.temperature), 2) if latest.temperature is not None else None,
            humidity=round(float(latest.humidity), 2) if latest.humidity is not None else None,
            wind_speed=round(float(latest.wind_speed), 2) if latest.wind_speed is not None else None,
        )

        # ── 2. Query Anomaly Intelligence ───────────────────────────────────
        anomaly_insights = self._anomaly_insights_service.get_location_insights(
            location_name=location_name, limit=50
        )

        anomaly_summary: Optional[AnomalyIntelligenceSummary] = None
        if anomaly_insights.has_anomalies:
            peak_sev = (
                anomaly_insights.most_severe_anomaly.severity
                if anomaly_insights.most_severe_anomaly
                else None
            )
            anomaly_summary = AnomalyIntelligenceSummary(
                total_anomalies=anomaly_insights.total_anomalies,
                dominant_metric=anomaly_insights.most_frequently_anomalous_metric,
                anomaly_trend=anomaly_insights.trend,
                peak_severity=peak_sev,
            )

        # ── 3. Query Short-Term Forecasts with Uncertainty Bounds ───────────
        forecast_summaries: Dict[str, PredictiveForecastSummary] = {}

        # PM2.5 Forecast
        pm25_forecast = self._forecasting_service.get_forecast(
            location_name=location_name, metric="pm25", horizon=6
        )
        if pm25_forecast.has_data and pm25_forecast.forecast:
            cur_val = latest_snapshot.pm25
            last_pt = pm25_forecast.forecast[-1]
            end_val = last_pt.predicted_value
            delta = round(end_val - (cur_val if cur_val is not None else pm25_forecast.forecast[0].predicted_value), 2)
            if delta > 2.0:
                pm25_trend = "increasing"
            elif delta < -2.0:
                pm25_trend = "decreasing"
            else:
                pm25_trend = "stable"

            forecast_summaries["pm25"] = PredictiveForecastSummary(
                metric="pm25",
                unit=pm25_forecast.unit,
                current_value=cur_val,
                predicted_end_value=round(end_val, 2),
                delta=delta,
                trend=pm25_trend,
                confidence_score=last_pt.confidence_score,
                lower_bound=last_pt.lower_bound,
                upper_bound=last_pt.upper_bound,
            )

        # Temperature Forecast
        temp_forecast = self._forecasting_service.get_forecast(
            location_name=location_name, metric="temperature", horizon=6
        )
        if temp_forecast.has_data and temp_forecast.forecast:
            cur_temp = latest_snapshot.temperature
            last_temp_pt = temp_forecast.forecast[-1]
            end_temp = last_temp_pt.predicted_value
            delta_temp = round(end_temp - (cur_temp if cur_temp is not None else temp_forecast.forecast[0].predicted_value), 2)
            if delta_temp > 1.5:
                temp_trend = "increasing"
            elif delta_temp < -1.5:
                temp_trend = "decreasing"
            else:
                temp_trend = "stable"

            forecast_summaries["temperature"] = PredictiveForecastSummary(
                metric="temperature",
                unit=temp_forecast.unit,
                current_value=cur_temp,
                predicted_end_value=round(end_temp, 2),
                delta=delta_temp,
                trend=temp_trend,
                confidence_score=last_temp_pt.confidence_score,
                lower_bound=last_temp_pt.lower_bound,
                upper_bound=last_temp_pt.upper_bound,
            )

        # ── 4. Synthesize Overall Condition ('improving', 'worsening', 'stable')
        overall_condition = self._determine_overall_condition(
            latest_snapshot=latest_snapshot,
            anomaly_insights=anomaly_insights,
            forecast_summaries=forecast_summaries,
        )

        # ── 5. Identify Primary Risk & Severity ──────────────────────────────
        primary_risk, risk_severity = self._identify_primary_risk(
            latest_snapshot=latest_snapshot,
            anomaly_insights=anomaly_insights,
            forecast_summaries=forecast_summaries,
        )

        # ── 6. Calculate 0-100 Composite Environmental Risk Score ─────────────
        risk_score = self._calculate_environmental_risk_score(
            latest_snapshot=latest_snapshot,
            anomaly_insights=anomaly_insights,
            forecast_summaries=forecast_summaries,
            risk_severity=risk_severity,
        )

        # ── 7. Generate Human-Readable Outlook & Recommendation ───────────────
        outlook = self._generate_outlook(
            location_name=location_name,
            overall_condition=overall_condition,
            forecast_summaries=forecast_summaries,
            anomaly_summary=anomaly_summary,
            primary_risk=primary_risk,
            risk_score=risk_score,
        )

        recommendation = self._generate_recommendation(
            risk_severity=risk_severity,
            primary_risk=primary_risk,
            overall_condition=overall_condition,
            risk_score=risk_score,
        )

        return PredictiveInsightsResponse(
            location=location_name,
            has_data=True,
            generated_at=generated_at,
            overall_condition=overall_condition,
            primary_risk=primary_risk,
            risk_severity=risk_severity,
            risk_score=risk_score,
            outlook=outlook,
            recommendation=recommendation,
            latest_reading=latest_snapshot,
            forecast_summary=forecast_summaries,
            anomaly_summary=anomaly_summary,
        )

    def _evaluate_anomaly_health_risk(
        self,
        anomaly: Optional[StoredAnomalyRecord],
        ref_time: datetime,
    ) -> Tuple[float, bool]:
        """
        Evaluates whether an anomaly represents a health-relevant environmental risk
        and calculates a recency-weighted hazard factor (0.0 to 1.0).

        Key semantic distinction:
        - An anomaly indicates an unusual observation; it does not necessarily indicate a health risk.
        - High PM2.5 / PM10 / AQI / toxic gases (positive z-score or elevated concentration) -> health risk.
        - High/extreme temperature (>= 38°C or <= 2°C) -> health risk.
        - Unusually LOW PM2.5/PM10 (negative z-score with low concentration) -> clean air, NOT a health risk.
        - Old anomalies have exponentially decaying weight (half-life: 12 hours) so stale historical events
          do not dominate current health risk.
        """
        if not anomaly:
            return (0.0, False)

        metric = (anomaly.metric or "").lower()
        observed = float(anomaly.observed_value)
        z_score = float(anomaly.z_score)

        is_health_hazard = False

        # 1. Particulate & pollutant metrics
        if metric in ("pm25", "pm10", "aqi", "no2", "so2", "co", "o3"):
            # Positive spike OR elevated absolute level represents actual pollution hazard
            if z_score > 0.5:
                is_health_hazard = True
            elif metric == "pm25" and observed >= 35.0:
                is_health_hazard = True
            elif metric == "pm10" and observed >= 75.0:
                is_health_hazard = True
            elif metric == "aqi" and observed >= 3:
                is_health_hazard = True
            # Unusually clean air (z < 0 and low concentration) is an anomaly, but NOT a health risk!
        # 2. Meteorological metrics
        elif metric == "temperature":
            if observed >= 38.0 or observed <= 2.0 or (abs(z_score) >= 3.0 and (observed >= 34.0 or observed <= 6.0)):
                is_health_hazard = True
        elif metric == "humidity":
            if observed >= 95.0 or observed <= 15.0:
                is_health_hazard = True

        if not is_health_hazard:
            return (0.0, False)

        # 3. Recency weighting: exponential decay with half-life of 12 hours (43,200 seconds)
        anom_ts = anomaly.timestamp
        if anom_ts.tzinfo is None:
            anom_ts = anom_ts.replace(tzinfo=timezone.utc)
        if ref_time.tzinfo is None:
            ref_time = ref_time.replace(tzinfo=timezone.utc)

        age_seconds = max(0.0, (ref_time - anom_ts).total_seconds())
        recency_weight = math.exp(-0.693147 * age_seconds / 43200.0) if age_seconds > 0 else 1.0
        recency_weight = max(0.05, min(1.0, recency_weight))

        return (recency_weight, True)

    def _determine_overall_condition(
        self,
        latest_snapshot: LatestReadingSnapshot,
        anomaly_insights,
        forecast_summaries: Dict[str, PredictiveForecastSummary],
    ) -> str:
        """
        Determines overall trajectory: 'improving', 'worsening', or 'stable'.
        Balances pollution forecasting trajectory and active health-relevant anomaly trends.
        """
        worsening_signals = 0
        improving_signals = 0

        # Forecast PM2.5 trajectory
        if "pm25" in forecast_summaries:
            p_trend = forecast_summaries["pm25"].trend
            if p_trend == "increasing":
                worsening_signals += 2
            elif p_trend == "decreasing":
                improving_signals += 2

        # Health-relevant anomaly frequency trajectory
        if anomaly_insights.has_anomalies and anomaly_insights.most_severe_anomaly:
            ref_time = latest_snapshot.timestamp
            _, is_hazard = self._evaluate_anomaly_health_risk(anomaly_insights.most_severe_anomaly, ref_time)
            if is_hazard:
                if anomaly_insights.trend == "increasing":
                    worsening_signals += 1
                elif anomaly_insights.trend == "decreasing":
                    improving_signals += 1

        # Current AQI level
        if latest_snapshot.aqi is not None and latest_snapshot.aqi >= 4:
            worsening_signals += 1

        if worsening_signals > improving_signals:
            return "worsening"
        elif improving_signals > worsening_signals:
            return "improving"
        return "stable"

    def _identify_primary_risk(
        self,
        latest_snapshot: LatestReadingSnapshot,
        anomaly_insights,
        forecast_summaries: Dict[str, PredictiveForecastSummary],
    ) -> Tuple[Optional[str], str]:
        """
        Identifies the primary environmental risk and its severity level:
        'critical', 'high', 'moderate', or 'low'.
        
        Evaluates current observation, projected forecast trajectory, and recent
        health-relevant anomaly deviations.
        """
        ref_time = latest_snapshot.timestamp
        if ref_time.tzinfo is None:
            ref_time = ref_time.replace(tzinfo=timezone.utc)

        # Check if most severe anomaly represents a recent health hazard
        most_sev = anomaly_insights.most_severe_anomaly if anomaly_insights.has_anomalies else None
        recency_weight, is_sev_hazard = self._evaluate_anomaly_health_risk(most_sev, ref_time)
        is_active_sev_hazard = is_sev_hazard and recency_weight >= 0.25

        cur_pm25 = latest_snapshot.pm25 or 0.0
        pred_pm25 = (
            forecast_summaries["pm25"].predicted_end_value
            if "pm25" in forecast_summaries and forecast_summaries["pm25"].predicted_end_value is not None
            else cur_pm25
        )

        # 1. Critical tier
        if is_active_sev_hazard and most_sev and most_sev.severity == "critical":
            metric_name = most_sev.metric.upper()
            return (f"Critical {metric_name} Anomaly Event", "critical")

        if cur_pm25 >= 120.0 or pred_pm25 >= 120.0:
            return ("Severe PM2.5 Pollution Spike", "critical")

        # 2. High tier
        if cur_pm25 >= 60.0 or pred_pm25 >= 60.0:
            return ("Elevated PM2.5 Fine Particulate Pollution", "high")

        if is_active_sev_hazard and most_sev and most_sev.severity == "high":
            metric_name = most_sev.metric.upper()
            return (f"High {metric_name} Atmospheric Deviation", "high")

        cur_temp = latest_snapshot.temperature or 0.0
        if cur_temp >= 38.0:
            return ("Extreme Heat Risk", "high")
        elif cur_temp <= 2.0 and latest_snapshot.temperature is not None:
            return ("Extreme Cold Risk", "high")

        # 3. Moderate tier
        if cur_pm25 >= 35.0 or pred_pm25 >= 35.0:
            return ("Moderate PM2.5 Particulate Concentration", "moderate")

        if latest_snapshot.aqi is not None and latest_snapshot.aqi >= 3:
            return ("Moderate AQI Degradation", "moderate")

        if is_active_sev_hazard and most_sev and most_sev.severity == "medium":
            metric_name = most_sev.metric.upper()
            return (f"Moderate {metric_name} Fluctuation", "moderate")

        # 4. Low tier
        return ("Low Atmospheric Risk", "low")

    def _calculate_environmental_risk_score(
        self,
        latest_snapshot: LatestReadingSnapshot,
        anomaly_insights,
        forecast_summaries: Dict[str, PredictiveForecastSummary],
        risk_severity: str,
    ) -> EnvironmentalRiskScore:
        """
        Calculates a simple, explainable composite Environmental Risk Score (0-100).
        
        Weighting breakdown:
        - Air Quality & Particulates : 0 - 40 points
        - Health-Relevant Anomalies   : 0 - 35 points (recency-weighted)
        - Forecast Trajectory         : 0 - 25 points
        """
        drivers = []

        # ── 1. Air Quality & Particulates Factor (0 - 40 pts) ───────────────
        aq_points = 0.0
        aqi = latest_snapshot.aqi or 1
        # Base points by AQI category
        aqi_point_map = {1: 4.0, 2: 10.0, 3: 20.0, 4: 30.0, 5: 40.0}
        aq_points += aqi_point_map.get(aqi, 10.0)

        cur_pm25 = latest_snapshot.pm25 or 0.0
        if cur_pm25 >= 120.0:
            aq_points = max(aq_points, 40.0)
            drivers.append(f"Severe PM2.5 ({cur_pm25} \u00b5g/m\u00b3)")
        elif cur_pm25 >= 60.0:
            aq_points = max(aq_points, 28.0 + (cur_pm25 - 60.0) * 0.2)
            drivers.append(f"Elevated PM2.5 ({cur_pm25} \u00b5g/m\u00b3)")
        elif cur_pm25 >= 35.0:
            aq_points = max(aq_points, 16.0 + (cur_pm25 - 35.0) * 0.4)

        cur_pm10 = latest_snapshot.pm10 or 0.0
        if cur_pm10 >= 150.0:
            aq_points = min(40.0, aq_points + 8.0)
            drivers.append(f"High PM10 ({cur_pm10} \u00b5g/m\u00b3)")

        aq_factor = min(40.0, round(aq_points, 1))

        # ── 2. Health-Relevant Anomaly Factor (0 - 35 pts) ───────────────────
        anomaly_points = 0.0
        if anomaly_insights.has_anomalies:
            ref_time = latest_snapshot.timestamp
            if ref_time.tzinfo is None:
                ref_time = ref_time.replace(tzinfo=timezone.utc)

            most_sev = anomaly_insights.most_severe_anomaly
            recency_weight, is_hazard = self._evaluate_anomaly_health_risk(most_sev, ref_time)

            if is_hazard:
                peak_sev = most_sev.severity.lower() if most_sev else "low"
                sev_weights = {"critical": 22.0, "high": 15.0, "medium": 8.0, "low": 3.0}
                base_sev_pts = sev_weights.get(peak_sev, 3.0)
                # Recency-weighted severity contribution
                anomaly_points += base_sev_pts * recency_weight

                # Trend and count contribution scaled by recency
                trend = anomaly_insights.trend
                if trend == "increasing":
                    anomaly_points += 8.0 * recency_weight
                elif trend == "stable":
                    anomaly_points += 4.0 * recency_weight
                else:
                    anomaly_points += 1.0 * recency_weight

                anomaly_points += min(5.0, anomaly_insights.total_anomalies * 1.0) * recency_weight
                drivers.append(f"{peak_sev.title()} anomaly ({int(recency_weight * 100)}% recent weight)")

        anomaly_factor = min(35.0, round(anomaly_points, 1))

        # ── 3. Forecast Trajectory Factor (0 - 25 pts) ───────────────────────
        traj_points = 0.0
        if "pm25" in forecast_summaries:
            p_summary = forecast_summaries["pm25"]
            if p_summary.trend == "increasing":
                delta = p_summary.delta or 0.0
                pts = 10.0 + min(12.0, delta * 1.5)
                traj_points += pts
                drivers.append(f"PM2.5 rising by {delta:+.1f} \u00b5g/m\u00b3")
            elif p_summary.trend == "stable":
                traj_points += 3.0
            # Decreasing trend gets 0 points (beneficial trajectory)

        cur_temp = latest_snapshot.temperature or 25.0
        if cur_temp >= 38.0 or cur_temp <= 2.0:
            traj_points += 5.0
            drivers.append(f"Temperature extreme ({cur_temp}\u00b0C)")

        traj_factor = min(25.0, round(traj_points, 1))

        # ── Composite Total & Category ──────────────────────────────────────
        total_raw = aq_factor + anomaly_factor + traj_factor

        # Guarantee consistency with risk_severity minimum thresholds
        if risk_severity == "critical":
            total_raw = max(76.0, total_raw)
        elif risk_severity == "high":
            total_raw = max(51.0, total_raw)
        elif risk_severity == "moderate":
            total_raw = max(26.0, total_raw)

        score = int(min(100, max(0, round(total_raw))))

        if score >= 76:
            category = "critical"
        elif score >= 51:
            category = "high"
        elif score >= 26:
            category = "moderate"
        else:
            category = "low"

        summary_desc = (
            f"Score {score}/100 ({category.title()} Risk). Key factors: "
            + (", ".join(drivers) if drivers else "Stable baselines across all environmental metrics")
            + "."
        )

        return EnvironmentalRiskScore(
            score=score,
            category=category,
            air_quality_factor=aq_factor,
            anomaly_factor=anomaly_factor,
            trajectory_factor=traj_factor,
            summary=summary_desc,
        )

    def _generate_outlook(
        self,
        location_name: str,
        overall_condition: str,
        forecast_summaries: Dict[str, PredictiveForecastSummary],
        anomaly_summary: Optional[AnomalyIntelligenceSummary],
        primary_risk: Optional[str],
        risk_score: Optional[EnvironmentalRiskScore] = None,
    ) -> str:
        """Generates a concise 1-2 sentence human-readable environmental outlook."""
        parts = [f"Atmospheric outlook for {location_name} is {overall_condition}."]

        if risk_score:
            parts[0] = f"Atmospheric outlook for {location_name} is {overall_condition} with an Environmental Risk Score of {risk_score.score}/100 ({risk_score.category.title()})."

        if "pm25" in forecast_summaries:
            p = forecast_summaries["pm25"]
            if p.current_value is not None and p.predicted_end_value is not None:
                conf_text = f" (confidence: {int(p.confidence_score * 100)}%)" if p.confidence_score else ""
                parts.append(
                    f"PM2.5 is projected to move from {p.current_value} {p.unit} to {p.predicted_end_value} {p.unit} "
                    f"({p.trend} trend{conf_text})."
                )

        if anomaly_summary and anomaly_summary.total_anomalies > 0:
            parts.append(
                f"Historical anomaly frequency is {anomaly_summary.anomaly_trend} "
                f"with {anomaly_summary.total_anomalies} recent event(s)."
            )

        return " ".join(parts)

    def _generate_recommendation(
        self,
        risk_severity: str,
        primary_risk: Optional[str],
        overall_condition: str,
        risk_score: Optional[EnvironmentalRiskScore] = None,
    ) -> str:
        """Generates clear, actionable health and operational recommendations."""
        if risk_severity == "critical":
            return (
                "Health Warning: High environmental hazard detected. Vulnerable individuals and the general public "
                "should avoid outdoor activities, keep windows closed, and use indoor air purification."
            )
        elif risk_severity == "high":
            return (
                "Health Advisory: Elevated atmospheric risk. Sensitive groups (children, elderly, respiratory conditions) "
                "should limit outdoor exertion and consider protective masks."
            )
        elif risk_severity == "moderate":
            return (
                "Moderate Caution: Air quality is within acceptable limits for most, but unusually sensitive individuals "
                "should monitor symptoms during prolonged outdoor activities."
            )
        else:
            return (
                "Optimal Conditions: Atmospheric and air quality parameters remain favorable. "
                "Standard outdoor activities can proceed safely."
            )
